# SchemaBridge

Match columns from two CSV exports with a learned score and a one-to-one assignment constraint. The tool suggests links for inspection and leaves the input untouched.

## Run locally

Tested with Python 3.12 on Windows. From the repository directory in PowerShell, create an isolated environment on first use.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py --open
```

Once dependencies are available, double-click **Launch.cmd** or run `python app.py` in the prepared environment. Visit [the local interface](http://127.0.0.1:8712/). The process fits the small models at startup. The baseline requires no keys or external services. Stop with Ctrl+C. If the usual port is occupied, use the alternate address printed in the terminal. Opening index.html directly skips the Python service.

Run the included CSV example, then increase the threshold to 100. Duplicate the target code values under another header to examine competing scores. Inputs are limited to 16 columns, 2–500 records each and a combined JSON request under 65 KB.

## Method

CSV → shape and overlap features → logistic regression → maximum-weight rectangular assignment with dummy columns → review.

Each pair gets header similarity, Jaccard similarity of distinct values and character shapes, and a difference in uniqueness ratios. The solver gives each source a fallback with the selected score. Empty columns cannot match. The displayed gap compares the two highest real candidate scores before assignment. A gap below ten percentage points is a review heuristic, not a calibrated uncertainty estimate.


## Evaluation

Training uses 60 original simulated schema pairs in three naming families. Evaluation uses 40 pairs from two additional naming families, 200 true links total. Generators share formats and target names.

| Policy | Precision | Recall | Entire schemas correct |
|---|---:|---:|---:|
| Names only | 30% | 30% | 0/40 |
| Learned, no threshold | 100% | 100% | 40/40 |
| Threshold .60 | 100% | 47.5% | 1/40 |
| Copied identifier distractor | 81.5% | 81.5% | 3/40 |
| Distractor and .60 threshold | 71.97% | 47.5% | 1/40 |

The distractor stress test was added after the initial perfect score. It copies the source identifier values in reverse order. Abstaining can still retain the wrong high-scoring match.

To reproduce the saved [results](results.json), run the following commands in the same directory. Keep the new file separate for comparison. Floating-point results and execution times may vary with the environment.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe -X utf8 app.py evaluate | Set-Content -Encoding utf8 rerun.json
```

[experiment.py](experiment.py) contains the training, inference and evaluation paths. [app.py](app.py) serves [index.html](index.html) and accepts local JSON requests to `/run`. The [tests](test_experiment.py) exercise the domain logic. NumPy handles numerical arrays, scikit-learn fits the estimators, SciPy provides numerical routines and threadpoolctl bounds numerical concurrency. Joblib is pinned for scikit-learn.

## Limitations and review

The generator cannot represent the diversity of real exports. Units, composite keys, transformations and many-to-one links require separate validation. No upload history or automated migration is implemented.

The development server binds to loopback. For a private remote demo use an isolated Python environment on a trusted host and forward port 8712 over an authenticated tunnel. Do not expose this single-process server directly to the internet. A public deployment would require a maintained serving layer, resource limits and a separate access review.

Developed with Codex. No public deployment or production validation is claimed.

