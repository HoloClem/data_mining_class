# Prompts log – Session 6: Functions

Student: Yixiao ZHANG (20252017)
Deliverables: `pipeline_s6.py`, `notebook_s6.ipynb`, `prompts_log.md`

Goal of the session: turn the long Session 3–5 notebook into five reusable functions with a fixed interface (`load_data`, `clean_trips`, `clean_outliers_iqr`, `run_pca`, `train_eval_model`), test them, have two AI models review them, and run the same pipeline on Lyon, Paris and Marseille.

> Note on AI use: besides the two reviewer models (GPT and Gemini), I used Claude as a tutor during the lab, to explain errors and to help me split my Session 3 cleaning script into functions. Every result below was run and checked in my own notebook.

---

## 1. Code along – `drop_low_battery`

| Item | Result |
|---|---|
| Lyon, `min_pct=20` | removed 416 rows, 7000 => 6584 (matches the slide) |
| Paris, `min_pct=30` | removed 1737 rows, 10000 => 8263 |
| Changing `min_pct` | the number of removed rows changes; `len(lyon)` stays 7000 because the function works on a copy (rule 4, hands off) |

**Finding – error in the slide:** the example on slide 4 uses `mask = df["battery_start_pct"] == min_pct`. This keeps only trips with exactly 20 % battery. The correct condition is `>= min_pct`. With `>=`, Lyon gives the expected 416 rows removed.

---

## 2. Your turn 1 and 2 – `load_data` and `clean_trips`

### How I split my Session 3 script

My Session 3 script (335 lines) ran at the top level: hard-coded file path, a global `audit` list, and a `log_step` function that read the global `df`. Only one step actually removed rows.

| Session 3 part | Decision | Reason |
|---|---|---|
| §1 read CSV, print initial info | moved to `load_data` | reading is a separate job (rule 1) |
| `audit` list and `log_step` | removed, replaced by one print per step | global variable, and `log_step` read the outside `df` (rule 2) |
| §2 invalid duration | kept in `clean_trips`, 1440 became `max_minutes=1440` | the only step that removes rows |
| §3 vehicle type standardisation | kept, plus a bug fix (see below) | changes the data |
| §4 outside-station flag | kept | adds a column, removes nothing |
| §5 IQR outliers | moved to `clean_outliers_iqr` | separate function in the contract |
| §6 report-only checks | removed | audit diagnostics, not cleaning |
| §7 summary | reduced to one line `n_start => n_end` | rule 5 |
| §8 export CSV | removed | a function returns its result (rule 3) |

### Required columns

`REQUIRED_COLUMNS` lists exactly the columns the five functions read, found by searching the code for `df["..."]`:

| Function | Columns read |
|---|---|
| `clean_trips` | duration_minutes, vehicle_type, end_station_id |
| `clean_outliers_iqr` | duration_minutes |
| `run_pca` | duration_minutes, distance_km, battery_start_pct |
| `train_eval_model` | price_eur, duration_minutes, distance_km, vehicle_type |

Result: `["duration_minutes", "vehicle_type", "end_station_id", "distance_km", "battery_start_pct", "price_eur"]`. A first version also listed trip_id, start_time and applied_rate_per_min; I removed them because no function uses them, so their absence should not stop the pipeline.

### Tests

| Test | Result |
|---|---|
| `assert len(clean_trips(load_data("../data/trips_lyon.csv"))) == 6795` | passed (205 rows removed for invalid duration) |
| `load_data` on a copy of Lyon without `price_eur` | stopped with `ValueError: ../data/trips_lyon_missing_col.csv is missing required columns: ['price_eur']` |

### Bug found while splitting: TROTTINETTE

`VEHICLE_MAPPING` had no entry for `TROTTINETTE` (French for scooter). Those rows became `NaN` silently; the script only printed a count of "unknown" labels. Fix: added `"trottinette": "scooter"`. Size of the problem: 1,118 rows in Lyon after cleaning, and 1,199 rows in the raw Marseille file (the largest label there).

### Failures and time spent

| # | Failure | Cause | Fix | Time |
|---|---|---|---|---|
| 1 | `NameError: name 'df' is not defined` | function body not indented under `def` | indent the body | 3 min |
| 2 | `SyntaxError` on `call it` | slide heading typed into a code cell | removed / made a comment | 0.1 min |
| 3 | `"(" was not closed` | missing comma in `print(len(lyon), "→" len(clean))` | added the comma | 2 min |
| 4 | Paris showed 7000 rows instead of 10000 | read the Lyon file twice (copied line, path not changed) | fixed the path; check `trip_id` prefix | 5 min |
| 5 | file not recognised as Python | file saved as `pipeline_s6.[y` | renamed to `.py` | 0.1 min |
| 6 | `FileNotFoundError: ../data/trips_lyon.csv` | old top-level code ran from the repo root, where `../data` is outside the project | moved file reading into `load_data`, call it from the notebook | 1 min |
| 7 | `SyntaxError` in `assert len(df) = 6795` | `=` (assign) instead of `==` (compare); the slide font draws `==` as one long sign | `==` | 1 min |
| 8 | `SyntaxError` in `def load_data("../data/trips_lyon.csv")` | wrote a value where a parameter name goes; path also without quotes | `def load_data(path)`, pass the path when calling; no redefinition in the notebook | 2 min |
| 9 | `ImportError: cannot import name 'load_data'` | pasting the three new functions replaced the whole file | restored the complete file, restarted the kernel | 3 min |

---

## 3. Your turn 3 – Review round

### Reviewer framing (added to system prompt v4)

My v4 prompt said "if there is no cleaning or modelling task, do not start working". A review is neither, so the new section starts by replacing the other rules for this task.

```markdown
## Code review (Session 6)

When I send Python functions and ask for a review, this section replaces all the cleaning and modelling rules above. Do not clean data or build models.

### Role
1. You are a code reviewer, not the author. You comment on my code; you do not rewrite it.

### Scope
2. You may suggest changes to: names of local variables, docstrings, type hints, readability, speed.
3. You must not suggest changes that alter the results: the rows kept, the values in each column, the column names and their order, the index. If a suggestion could change any result, label it "CHANGES RESULT" and say what would change.
4. The function names and parameters are a fixed interface and must not change: load_data(path), clean_trips(df, max_minutes).
5. Check each function against these five rules and say which ones pass or fail: (a) one job; (b) everything it needs arrives as a parameter; (c) it returns its result, printing is only a message; (d) it works on a copy and never edits its input; (e) it reports what it removed.

### Output
6. A numbered list of suggestions. For each: function and line, the suggestion, the reason, the category (name / docstring / type hint / speed / rule a-e / bug), and "changes result: yes / no".
7. No rewritten file and no full function. A snippet of at most 3 lines per suggestion is allowed.
8. Do not claim a speed gain you have not measured. If you did not run the code, say so.
```

### Message sent to both models

```
Please review the two functions below, following the "Code review (Session 6)" section of your instructions.
Context: they read and clean bike-sharing trip CSVs for Lyon, Paris and Marseille. They are called from a notebook as
clean_trips(load_data(path)). Test: on Lyon this must return exactly 6795 rows.
[pipeline_s6.py: load_data and clean_trips]
```

### Rule check by the two models

| Rule | GPT | Gemini | My view |
|---|---|---|---|
| (a) one job – `clean_trips` | Pass | **Fail** (three operations) | Pass: the contract defines "clean the trips" as one job; the three steps are 15 lines |
| (b) inputs as parameters | Fail (module constants) | Fail (module constants) | **Disagree**: `REQUIRED_COLUMNS` and `VEHICLE_MAPPING` are constants in the same module, not notebook variables; making them parameters would break the fixed interface |
| (c), (d), (e) | Pass | Pass | Pass |

Both models followed the framing: no rewritten file, every suggestion labelled "changes result", both said they had not run the code.

### Suggestions and decisions

| # | Model | Suggestion | Changes result | Decision | Reason |
|---|---|---|---|---|---|
| 1 | GPT6.2-sol | `load_data` docstring: mention the `REQUIRED_COLUMNS` check | no | accept | makes the dependency visible |
| 2 | GPT6.2-sol | `clean_trips` docstring: upper bound is exclusive, missing/non-numeric removed | no | accept | documents an edge case (exactly 1440 is removed) |
| 3 | GPT6.2-sol | duration message: add "missing or non-numeric" | no | accept | the count already included them; the message was misleading |
| 4 | GPT6.2-sol | rename `unknown` to `missing_or_unmapped_count` | no | accept | the count mixes missing and unmapped labels – exactly how TROTTINETTE stayed hidden |
| 5 | GPT6.2-sol | add `assert len(...) == 6795` in the notebook | no | refuse | already in my notebook; the line reference pointed to `clean_trips` by mistake |
| 6 | Gemini4-hydrogen | docstring: `REQUIRED_COLUMNS` dependency | no | accept | merged with #1 |
| 7 | Gemini4-hydrogen | type hint `path: str \| Path` | no | accept | `read_csv` accepts `Path` objects |
| 8 | Gemini4-hydrogen | `read_csv(path, usecols=REQUIRED_COLUMNS)` | **yes** | refuse | drops the other columns and reorders them |
| 9 | Gemini4-hydrogen | docstring: valid range, `outside_station` column, NA labels | no | accept | merged with #2 |
| 10 | Gemini4-hydrogen | remove the second `.copy()` after `.loc[...]` | no | refuse | same result on pandas 3, but `SettingWithCopyWarning` on pandas 2; the pipeline must run in any environment |
| 11 | Gemini4-hydrogen | `.between(0, max_minutes, inclusive="neither")`, rename to `is_valid_duration` | no | accept | checked: identical mask on Lyon, NaN still invalid |
| 12 | Gemini | `vehicle_type.fillna("unknown")` | **yes** | refuse (docstring part accepted) | changes the data; "unknown" belongs to modelling (v4 rule 8) |
| 13 | Gemini4-hydrogen | drop the redundant `.fillna(False)` in `outside_station`, rename `end_station_str` | no | accept | checked: same values, same `boolean` dtype |
| 14 | Gemini4-hydrogen | split `clean_trips` into three private helpers | no | refuse | adds complexity for 15 lines; one job (see rule a) |
| 15 | own | print the raw labels that are not in `VEHICLE_MAPPING` | no | added | would have caught TROTTINETTE; tested by removing it from the mapping: prints `unmapped labels: ['trottinette']` |

Overlap: both models asked to document the module constants and the duration bounds. Contradiction: rule (a), GPT Pass vs Gemini Fail.

### Equivalence and timing tests

Before applying the suggestions I saved the result (`before_review.pkl`) and a copy of the file. After applying them I restarted the kernel and ran:

```python
after = clean_trips(load_data(path))
assert after.shape == before.shape
assert after.equals(before)
```

| Test | Result |
|---|---|
| Equivalence | **passed**: shape (6795, 13), `after.equals(before) = True` |
| Timing, Lyon, median of 5 runs | before 0.0254 s, after 0.0189 s |

No measurable slowdown. The difference is within run-to-run noise at this scale (before ran in a long session, after right after a restart), so I do not claim a speed gain. No accepted suggestion broke a test.

---

## 4. Your turn 4 – Remaining functions and three cities

| Function | Main choices |
|---|---|
| `clean_outliers_iqr(df, column="duration_minutes", k=1.5)` | default column added because the slide's loop calls `clean_outliers_iqr(df)` without a column while the contract has no default for it; `duration_minutes` is the only column that gives the expected counts (distance_km gives 6650 and price_eur 6637 on Lyon) |
| `run_pca(df, columns, n_components)` | median imputation, then `StandardScaler`, then PCA (v4 rule 4); returns `explained_variance_ratio_` |
| `train_eval_model(df, target, features, model)` | 80/20 split with `random_state=42` before any learned step; imputation and one-hot encoding inside one sklearn `Pipeline` fitted on training rows only (v4 rule 19); missing vehicle_type becomes "unknown" (rule 8); `drop="first"` makes e-bike the base category (rule 9); the model is a parameter, so the same function runs LinearRegression and GradientBoosting |

### Three-city run

| City | after `clean_trips` | after `clean_outliers_iqr` | Expected | PCA explained variance | Linear test R² / MAE | GBR test R² / MAE |
|---|---|---|---|---|---|---|
| Lyon | 6,795 | 6,635 | ✅ | 0.6554 / 0.3333 / 0.0113 | 1.0000 / 0.0000 | 0.9999 / 0.0125 |
| Paris | 9,696 | 9,464 | ✅ | 0.6554 / 0.3333 / 0.0112 | 1.0000 / 0.0000 | 0.9999 / 0.0125 |
| Marseille | 6,792 | 6,617 | ✅ | 0.6557 / 0.3332 / 0.0111 | 1.0000 / 0.0000 | 0.9999 / 0.0131 |

The loop checks each city with `assert (n_clean, len(df)) == EXPECTED[city]`.

### Findings

1. **Linear regression R² = 1.0000, MAE = 0.0000 (v4 rule 6).** Not leakage: neither `price_eur` nor `applied_rate_per_min` is a feature. The price is computed by a fixed rule: the rate is 0.2 €/min for every vehicle type, and price = 0.2 × duration + a start fee of 1.0 or 1.2 €. A linear model with duration and vehicle dummies can reproduce this exactly.
2. **PCA is almost identical in the three cities.** Duration and distance are strongly correlated (r = 0.97, nearly one piece of information) and battery is independent of both, so PC1 ≈ 2/3, PC2 ≈ 1/3, PC3 ≈ 1 %. Two components are enough.
3. **Same pricing, same structure in every city**, so the pipeline runs unchanged on all three; no city-specific code was needed.

---

## 5. Debrief

| Question | Answer |
|---|---|
| Same result? | Yes. The equivalence test passed after the refactoring and the review (`after.equals(before)`), and all three cities match the expected row counts. |
| Refused advice | Gemini's `read_csv(usecols=REQUIRED_COLUMNS)`: it would drop the other columns and reorder them, which the reviewer framing forbids. |
| What a new city could break | A vehicle label missing from the mapping: TROTTINETTE (1,199 rows in Marseille) would have become NaN without an error. `clean_trips` now prints every unmapped raw label. A missing column is caught by `load_data`; a different unit (e.g. duration in seconds) would still pass silently and would only show in the IQR fences. |

> A pipeline is only as good as the checks inside it: the checks that caught problems today were the 6795 assert, the equivalence test, the per-city row counts and the unmapped-label print.
