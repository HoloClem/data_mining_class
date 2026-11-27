# Session 5: Post-mortem of my Session 4 results

**Case:** UrbanMove Lyon, 6,795 cleaned trips. Target: `price_eur`.
**Models:** A = ChatGPT (GPT 6.1 Sol), B = Gemini (Gemini 4 Hydrogen).
**Sources:** `session4/model_results.md` (section 3, suspicions 3 and 7) and `prompts_log.md` (Run 2 and Run 3). Nothing was re-run for this post-mortem.

---

## Autopsy 1 (Model A, ChatGPT): four dummy columns plus an intercept (Run 2, framing v2)

**1. Evidence**
ChatGPT's linear regression printed: intercept 1.1; duration 0.2; distance −2.0e-17; Unknown +0.1, e-bike −0.1, mechanical_bike −0.1, scooter +0.1. Test R² 1.0 and test MAE 4.32e-15. My reference intercept was 1.0 and Gemini's was 1.2. All three models gave the same predictions, but their coefficients differed.

**2. Cause**
The cause was in the code, and my framing allowed it. ChatGPT made one-hot columns for all 4 categories (Unknown, e-bike, mechanical_bike, scooter) and also kept an intercept. This is the dummy trap: the 4 columns always sum to 1, so they repeat the intercept. The weights are not unique, and the solver split the fee in an arbitrary way (1.1 ± 0.1). My framing v2 did not name a base category. The perfect score did not warn me, because the predictions were still correct.

**3. Detection**
```python
print(X_train.filter(like="vehicle_type").shape[1], df["vehicle_type"].nunique(dropna=False))
```
If the number of dummy columns equals the number of categories while the model also has an intercept, the coefficients cannot be read as euros.

**4. Fix**
Drop one category and choose it on purpose. Use e-bike as the base: `pd.get_dummies(df["vehicle_type"], prefix="vehicle_type").drop(columns="vehicle_type_e-bike")`. The intercept then becomes the e-bike start fee, and each coefficient is the gap from it. With framing v3 both models gave intercept 1.0 and scooter / unknown +0.20 €, the same as the reference.

**5. Prompt change**
"Encode vehicle_type with e-bike as the base category (drop that column). Print the number of dummy columns and the intercept. Read each coefficient as the euro gap from e-bike."

---

## Autopsy 2 (Model B, Gemini): 1,146 mechanical bikes silently merged into e-bike (Run 3, framing v3)

**1. Evidence**
Gemini's gradient boosting importance for `vehicle_type_mechanical bike` was 0.000000. My value_counts check of its `df_model` printed: NaN 1146, unknown 1118, mechanical bike 0. Gemini still reported test R² 1.0 and did not mention a problem. In the same run ChatGPT stopped with `AssertionError: Unexpected vehicle categories: {'mechanical_bike'}`.

**2. Cause**
The cause was my framing. My context note (v2 and v3, line 17) writes "mechanical bike" with a space, but the data says `mechanical_bike`. Gemini hard-coded the categories from my note. The 1,146 real mechanical-bike trips matched none of them, became NaN, and ended up all-zero, which made them the base category, e-bike. The score did not change because both have the same 1.00 € start fee, so the perfect R² hid the error.

**3. Detection**
```python
print(df["vehicle_type"].value_counts(dropna=False))        # before encoding
print(df_model["vehicle_type"].value_counts(dropna=False))  # after encoding
assert len(df_model) == len(df) and df_model["vehicle_type"].isna().sum() == 0
```
The counts per category must be the same before and after. An importance of 0 alone does not prove it: in ChatGPT's corrected run mechanical_bike is also 0.000000, because it has the same fee as e-bike. The row count is the real test.

**4. Fix**
Take the category names from the data, not from the note: `categories = sorted(df["vehicle_type"].dropna().unique())`. Then add the assert above. Correct the note to `mechanical_bike`. After the fix, mechanical_bike has 1,146 rows and a 1.00 € start fee, as in the reference.

**5. Prompt change**
"Never hard-code category names: read them from the data. Print value_counts(dropna=False) for vehicle_type before and after encoding. If any count changes or a new NaN appears, stop and report it; do not go on to modelling."

---

## Compare

Both models went wrong in the same place: the encoding of `vehicle_type`, a step my framing did not specify (no base category in v2, a wrong category name in v3). In both cases the test score stayed at R² 1.0, so only a count or a coefficient check found the error.
