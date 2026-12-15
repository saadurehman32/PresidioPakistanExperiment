# Revised Methodology — Protocol Pending Independent Evaluation

## Status and scope

The earlier 100% synthetic result is invalidated as evidence of generalization.
Its evaluator did not call Presidio, its test prompts were authored alongside
the detection rules, and the reported test subset was too small. The prior
`final_*` CSVs are retained for audit only and are not results for publication.

The revised primary question is whether Presidio's default recognizers detect
Pakistani PII, and whether narrowly specified custom recognizers improve
coverage. This protocol compares Presidio defaults with a second Presidio
`AnalyzerEngine` containing the same defaults and contextual CNIC,
checksum-validated Pakistan IBAN, and Pakistan phone recognizers. The current
in-house 80-case set is exploratory only. Paper-level evaluation is pending
independently authored prompts.

## Dataset and annotation protocol

The in-house set contains synthetic cases and is used only as a development
challenge set. Every row is evaluated; legacy `split` values are ignored.
These cases are not independent because the detector author also authored the
prompts.

The primary challenge set must be authored by a collaborator who has not seen
the frozen detection configuration. The target minimums are 30 positive cases
for each of CNIC, Pakistan IBAN, and Pakistan phone, and at least 40 negative
cases. Negative cases should include ordinary 13-digit IDs, orders, invoices,
dates, product serials, numeric database keys, invalid IBANs, and near-format
phone strings. Labels must be assigned manually and reviewed. Urdu-script
cases require native-speaker review. All data must be synthetic.

The independent CSV schema is provided in
`improved_experiment/data/independent_challenge_template.csv`. The evaluator
checks minimum counts and annotation attestations. It does not verify author
identity or the truth of those attestations.

## Detection architecture and frozen configuration

The evaluator uses Presidio AnalyzerEngine in both arms. The baseline uses
default recognizers only. The extended arm adds:

1. A CNIC recognizer that accepts dashed, continuous, or spaced 13-digit
   formats only when an English or Urdu identity-context term occurs within
   the configured context window.
2. A Pakistan IBAN recognizer that requires a 24-character compact
   `PKkkBBBB` plus 16-digit account structure and a valid MOD-97 checksum.
3. A phone recognizer for Pakistani `+92`, `0092`, and local `03XX` formats,
   including a parenthesized country code.

The policy is deterministic. No confidence values are inferred from recall;
Presidio's API requires a numeric score on every recognizer result, so custom
matches receive a fixed interface value and the analyzer threshold is binary.
That value is not a calibrated probability and is not reported or used in
metrics. The static JSON configuration is read-only at runtime. Every run
records its hash, dataset hash, and Presidio version.

The current engine configuration is English. Custom regexes can inspect Urdu
characters, but this is not equivalent to Urdu language understanding.
Therefore Urdu performance is reported only for reviewed examples and must not
be generalized to arbitrary Urdu prompts.

## Scoring and statistical reporting

Predictions are evaluated one-vs-rest for `PAK_CNIC`, `PAK_IBAN`, and
`PHONE_NUMBER`. This makes a wrong extra target label a false positive for
that label even when another label is correct. TP, FP, TN, FN, precision,
recall, F1, and false-positive rate are computed per label and micro-averaged
across the three labels. Results are additionally stratified by language.
Wilson 95% confidence intervals are reported for precision, recall, and
false-positive rate. Small denominators must be shown and not interpreted as
stable estimates.

Corporate confidentiality is outside this PII comparison. Keyword matches
cannot establish that arbitrary internal prose is confidential. It requires a
separate annotation rubric, independently authored cases, and a distinct
evaluation.

## Reproducibility and ethics

Use the frozen environment dependency `presidio-analyzer==2.2.366`, the
committed static JSON configuration, and the documented command in the
experiment README. Do not edit recognizers or configuration after receiving
independent prompts. Preserve the dataset and run metadata hashes with all
reported results. The synthetic examples represent no real Pakistani user
traffic, credentials, financial accounts, or organizations.
