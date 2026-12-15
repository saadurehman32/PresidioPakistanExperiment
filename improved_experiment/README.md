# Revised Presidio Pakistan PII experiment

## Status: independent evaluation pending

The previously reported 100% results are invalid as evidence of generalization.
They were produced by a hand-written detector on prompts written to match its
rules, and the original evaluator did not call Presidio. The files
`results/final_metrics.csv`, `results/final_predictions.csv`, and related
`final_*` outputs are retained for audit only; do not cite them as results.

The current 80-case dataset is an in-house synthetic challenge set, not an
independent test set. The revised evaluator compares Presidio's default
recognizers with Presidio plus three Pakistan-specific PII recognizers and
scores all cases rather than selecting a favorable split. This exploratory
comparison does not replace the required independently authored challenge set.

## Run the exploratory comparison

From the repository root in PowerShell:

```powershell
& ".\env\Scripts\python.exe" ".\improved_experiment\src\detect_and_evaluate.py" --mode challenge
```

Outputs are written to `improved_experiment/results/v2/` so prior results are
preserved. The script reads `data/frozen_config.json`; it never creates or
rewrites the configuration. The output metadata records the configuration and
dataset SHA-256 hashes and installed Presidio version.

## Detector comparison

- **Presidio default:** unmodified `AnalyzerEngine` recognizers. For this
  comparison, only its `PHONE_NUMBER` output is in scope.
- **Extended:** a separate Presidio `AnalyzerEngine` with the defaults plus
  contextual CNIC, checksum-validated Pakistan IBAN, and Pakistan phone
  recognizers.
- CNIC pattern recognition requires nearby CNIC/identity wording. A 13-digit
  string by itself is not enough.
- IBAN recognition requires Pakistani length and format plus MOD-97 checksum.
- Phone recognition is formatting only; it does not verify assignment or
  ownership. Parenthesized `(0092)` is supported.
- Metrics are one-vs-rest per target label. A wrong extra target label is an
  FP for that label. Wilson 95% intervals are included for precision, recall,
  and false-positive rate.
- The Presidio API requires a numeric recognizer score. Custom rules use a
  fixed interface value so emitted matches pass the binary threshold; it is
  not calibrated confidence and is neither exported nor used in the metrics.
- Urdu text is still passed through Presidio's English analyzer configuration;
  the custom recognizers use text patterns, not an Urdu NLP model. No claim of
  general Urdu-language PII coverage is made.

## Independent challenge set required for paper results

Before collecting the external prompts, commit this frozen configuration and
the revised detector. Ask an author who has not seen the detector rules to
author cases. The CSV schema is
`data/independent_challenge_template.csv`. The independent evaluator checks:

- At least 30 positive CNIC, IBAN, and phone cases each, plus at least 40
  non-PII cases.
- Synthetic data, unique IDs and text, independently authored prompts,
  reviewed annotations, and native-speaker review for every Urdu case.
- Labels and formats conform to the column names in the template.

Run the independent set only after it is complete and the configuration commit
is in place:

```powershell
& ".\env\Scripts\python.exe" ".\improved_experiment\src\detect_and_evaluate.py" `
  --mode independent `
  --dataset ".\improved_experiment\data\independent_challenge.csv"
```

The external-author and review columns are attestations, not independently
verifiable proof. Do not report the independent evaluation until the dataset
has been obtained, reviewed, and actually evaluated.

## Confidentiality scope

This revised comparison covers only Pakistani personal identifier detection.
The earlier keyword-based corporate confidentiality result is withdrawn. Known
secret-format matching and context-dependent corporate confidentiality need
separate, independently authored datasets and evaluation protocols. A regex
result must not be described as detection of arbitrary confidential business
content.
