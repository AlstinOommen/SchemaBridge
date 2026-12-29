import csv
import re
from decimal import Decimal
from difflib import SequenceMatcher
from io import StringIO

import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.linear_model import LogisticRegression


def parse(raw: str):
    rows = list(csv.reader(StringIO(raw), strict=True))
    if len(rows) < 3 or not 1 <= len(rows[0]) <= 16 or len(rows) > 501:
        raise ValueError("Use 2–500 records and 1–16 columns")
    headers = rows[0]
    if (
        len(set(headers)) != len(headers)
        or any(not h.strip() or len(h) > 60 for h in headers)
        or any(len(r) != len(headers) for r in rows)
    ):
        raise ValueError("Provide unique headers and rectangular CSV")
    return {
        h: [v.strip().lower() for v in col if v.strip()]
        for h, col in zip(headers, zip(*rows[1:]))
    }


def profile(name, values, other, items):
    def shape(s):
        return "".join("d" if c.isdigit() else "a" if c.isalpha() else c for c in s)

    def overlap(a, b):
        return len(set(a) & set(b)) / max(1, len(set(a) | set(b)))

    return [
        SequenceMatcher(None, name.lower(), other.lower()).ratio(),
        overlap(values, items),
        overlap(list(map(shape, values)), list(map(shape, items))),
        abs(
            len(set(values)) / max(1, len(values))
            - len(set(items)) / max(1, len(items))
        ),
    ]


def fixture(seed: int, domain: int):
    rng = np.random.default_rng(seed)
    names = [
        "staff badge branch salary grade",
        "parcel tracking port weight zone",
        "book isbn shelf pages genre",
        "engine serial plant rpm class",
        "course module room hours level",
    ][domain].split()
    target = ["label", "code", "location", "amount", "category"]
    pool = [
        [f"item-{i}" for i in range(90)],
        [f"X{i:04}" for i in range(90)],
        list("ABCDE"),
        list(map(str, range(40, 120))),
        list("BCDEF"),
    ]
    a = {}
    b = {}
    truth = {}
    for k, (h, g) in enumerate(zip(names, target)):
        values = rng.choice(pool[k], 20).tolist()
        a[h] = values
        j = int(rng.integers(0, 21))
        b[g] = rng.permutation(values[j:] + rng.choice(pool[k], j).tolist()).tolist()
        truth[h] = g
    b["extra"] = rng.choice(list("CDEFG"), 20).tolist()
    return a, b, truth


def train():
    X = []
    y = []
    for i in range(60):
        a, b, t = fixture(i, i % 3)
        for h, v in a.items():
            for g, w in b.items():
                X.append(profile(h, v, g, w))
                y.append(t[h] == g)
    return LogisticRegression(C=2).fit(X, y)


model = train()


def match(a, b, threshold: float, lexical=False):
    if not 0 <= threshold <= 1:
        raise ValueError("Invalid threshold")
    x = np.array([profile(h, v, g, w) for h, v in a.items() for g, w in b.items()])
    scores = (x[:, 0] if lexical else model.predict_proba(x)[:, 1]).reshape(
        len(a), len(b)
    )
    for i, v in enumerate(a.values()):
        for j, w in enumerate(b.values()):
            if not v or not w:
                scores[i, j] = -1
    _, cols = linear_sum_assignment(
        np.c_[scores, np.full((len(a), len(a)), float(threshold))], maximize=True
    )
    return {h: list(b)[j] if j < len(b) else None for h, j in zip(a, cols)}, scores


def run(left: str, right: str, threshold: int = 60):
    a, b = parse(left), parse(right)
    links, scores = match(a, b, threshold / 100)
    return {
        "targets": list(b),
        "rows": [[h, links[h], *scores[i].round(3).tolist()] for i, h in enumerate(a)],
    }


def evaluate():
    report = {}
    for key, t, lex in [
        ("names", 0, True),
        ("learned", 0, False),
        ("review", 0.60, False),
        ("ambiguous", 0, False),
        ("ambiguous_review", 0.60, False),
    ]:
        count = ok = exact = 0
        examples = []
        for seed in range(100, 140):
            a, b, truth = fixture(seed, 3 + seed % 2)
            if key.startswith("ambiguous"):
                # A distractor copies the source code distribution exactly.
                b["extra"] = list(reversed(a[list(a)[1]]))
                if seed % 2:
                    b = dict(reversed(b.items()))
            links, _ = match(a, b, t, lex)
            count += sum(v is not None for v in links.values())
            ok += sum(v == truth[h] for h, v in links.items())
            exact += links == truth
            examples.append([seed, links, truth])
        report[key] = {
            "precision": ok / max(count, 1),
            "recall": ok / 200,
            "exact": exact / 40,
            "review": 200 - count,
            "raw": examples,
        }
    return report


def project(left: str, right: str, choices: list):
    """Project source rows into a reviewed subset of the target schema."""
    source = list(parse(left))
    targets = list(parse(right))
    if len(choices) != len(source):
        raise ValueError("Review each source column")
    mapping = {}
    for index, choice in enumerate(choices):
        if not isinstance(choice, list) or len(choice) != 2:
            raise ValueError("Expected target and transformation")
        target, op = choice
        if target is None:
            continue
        if (
            not isinstance(target, str)
            or target not in targets
            or op not in ("keep", "trim", "year")
        ):
            raise ValueError("Invalid target or transformation")
        if target in mapping:
            raise ValueError("A target can only be assigned once")
        mapping[target] = (index, op)
    if not mapping:
        raise ValueError("Assign at least one column")
    headers = [h for h in targets if h in mapping]
    rows = [headers]
    for line, row in enumerate(list(csv.reader(StringIO(left), strict=True))[1:], 2):
        converted = []
        for target in headers:
            j, op = mapping[target]
            value = row[j] if op == "keep" else row[j].strip()
            if op == "year":
                if not re.fullmatch(r"\d{1,12}(?:\.\d{1,2})?", value, re.ASCII):
                    raise ValueError(
                        f"Row {line} needs a nonnegative monthly amount with up to two decimals"
                    )
                value = format(Decimal(value) * 12, ".2f")
            converted.append(value)
        rows.append(converted)
    # Block spreadsheet formula prefixes rather than silently modifying source data.
    for row in rows:
        for cell in row:
            first = cell.lstrip(" \t\r\n\ufeff\v\f")
            if (
                "\x00" in cell
                or first.startswith(("=", "+", "@", "-"))
                and not re.fullmatch(r"-\d+(?:\.\d+)?", first, re.ASCII)
            ):
                raise ValueError(
                    "Remove formula-like values or headers before exporting"
                )
    buf = StringIO(newline="")
    csv.writer(buf).writerows(rows)
    return {
        "preview": rows[:6],
        "csv": buf.getvalue(),
        "rows": len(rows) - 1,
        "omitted": [h for h in targets if h not in mapping],
    }
