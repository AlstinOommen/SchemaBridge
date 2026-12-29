# SchemaBridge

## Two exports disagree about what pay means

A payroll export has a monthly amount. Its destination expects annual pay. Even a correct column match would leave every amount wrong if the values were copied directly.

```csv
staff,monthly,office
A10,2500.50,West
```

Choose **Try monthly → annual pay**. Assign staff to employee, monthly to annual and office to branch. Select **Monthly × 12** on the amount and use **Validate & preview**. The first source row becomes

```csv
employee,branch,annual
A10,West,30006.00
```

The model proposes links. You choose the units. The downloaded CSV keeps source row order, follows target column order and excludes unassigned fields. No rows are joined across files.

![Reviewed payroll mapping with annual amounts and a downloadable CSV preview](docs/demo.png)

## Forty tables and one misleading identifier

![Exact schema matches with and without copied identifiers and a score cutoff](docs/results.png)

The model matched **40 of 40 schemas** in the initial synthetic test. Copying an identifier into a competing column cut that to **3 of 40**. A strong match score can still point to the wrong field.

## Run locally

Tested with Python 3.12 on Windows. From the repository directory in PowerShell, create an isolated environment on first use.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py --open
```

For later runs, double-click **Launch.cmd**. The app listens only on [localhost](http://127.0.0.1:8712/). The process fits the small models at startup. Stop with Ctrl+C. If the usual port is occupied, use the alternate address printed in the terminal. Opening index.html directly skips the Python service.

## Method

CSV → shape and overlap features → logistic regression → maximum-weight rectangular assignment with dummy columns → review.

Each pair gets header similarity, Jaccard similarity of distinct values and character shapes, and a difference in uniqueness ratios. The solver gives each source a fallback with the selected score. Empty columns cannot match. The displayed gap compares the two highest real candidate scores before assignment. A gap below ten percentage points is a review heuristic, not a calibrated uncertainty estimate.

## Evaluation

Training uses 60 original simulated schema pairs in three naming families. Evaluation uses 40 pairs from two additional naming families, 200 true links total. Generators share formats and target names.

<details>
<summary>Precision, recall and exact matches</summary>

| Policy | Precision | Recall | Entire schemas correct |
|---|---:|---:|---:|
| Names only | 30% | 30% | 0/40 |
| Learned, no threshold | 100% | 100% | 40/40 |
| Threshold .60 | 100% | 47.5% | 1/40 |
| Copied identifier distractor | 81.5% | 81.5% | 3/40 |
| Distractor and .60 threshold | 71.97% | 47.5% | 1/40 |

</details>

The distractor stress test was added after the initial perfect score. It copies the source identifier values in reverse order. Abstaining can still retain the wrong high-scoring match.

To reproduce the saved [results](results.json), run the following commands in the same directory. Keep the new file separate for comparison. Floating-point results and execution times may vary with the environment.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe -X utf8 app.py evaluate | Set-Content -Encoding utf8 rerun.json
```

POST /export calls project in [experiment.py](experiment.py). The server validates the chosen one-to-one links and uses decimal arithmetic for nonnegative monthly amounts with at most two decimal places. It rejects malformed amounts, duplicate destinations and common formula prefixes. It cannot verify that the pay period is correct. [test_workflow.py](test_workflow.py) exercises quoting, omission and rejections.

[app.py](app.py) serves the [interface](index.html). NumPy and SciPy support the numerical work. Scikit-learn supplies the estimators, Joblib is a pinned dependency and threadpoolctl limits CPU threads.

To rebuild the [figure](docs/plot.py) from the saved results, run `.\.venv\Scripts\python.exe -m pip install matplotlib==3.8.4` followed by `.\.venv\Scripts\python.exe docs/plot.py`.

## Where review still matters

The generator cannot represent the diversity of real exports. The only conversions are trimming and annualizing a monthly amount. Composite keys and many-to-one mappings need separate handling. No upload history or automated migration is implemented.
