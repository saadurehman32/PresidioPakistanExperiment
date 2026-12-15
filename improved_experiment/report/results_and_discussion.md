# Results and Discussion — Exploratory Challenge-Set Only

## Status

The previously reported 100% performance on 27 final-test cases is withdrawn.
The detector used hand-written rules that mirrored the templates, did not call
Presidio, and did not report all 80 in-house cases. The old CSVs remain in
`improved_experiment/results/` to preserve the audit trail; they must not be
cited as the improved experiment's valid findings.

## Revised Presidio comparison on all 80 in-house cases

The revised evaluator was run on all 80 existing cases. The set contains 7
CNIC, 12 IBAN, and 12 phone positives; 49 other cases act as non-target
controls for this PII-only analysis. It is still an in-house synthetic
challenge set, not an independent test.

| Model / entity | TP | FP | TN | FN | Precision | Recall (Wilson 95% CI) | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Presidio default / CNIC | 0 | 0 | 73 | 7 | 0.0% | 0.0% (0.0–35.4%) | 0.0% | 0.0% |
| Presidio default / IBAN | 0 | 0 | 68 | 12 | 0.0% | 0.0% (0.0–24.2%) | 0.0% | 0.0% |
| Presidio default / phone | 12 | 0 | 68 | 0 | 100.0% | 100.0% (75.8–100.0%) | 100.0% | 0.0% |
| Extended / CNIC | 6 | 0 | 73 | 1 | 100.0% | 85.7% (48.7–97.4%) | 92.3% | 0.0% |
| Extended / IBAN | 12 | 0 | 68 | 0 | 100.0% | 100.0% (75.8–100.0%) | 100.0% | 0.0% |
| Extended / phone | 12 | 0 | 68 | 0 | 100.0% | 100.0% (75.8–100.0%) | 100.0% | 0.0% |

Across the three one-vs-rest labels, the extended system had TP=30, FP=0,
TN=209, and FN=1 (micro precision 100.0%, recall 96.8%, F1 98.4%, FPR 0.0%).
The one miss was `CNIC-002`: a 13-digit value appeared without nearby CNIC or
identity wording, so the contextual recognizer correctly declined to infer
its type under the frozen rule. It illustrates the ambiguity between CNICs and
ordinary 13-digit references.

These are measurements from the revised code, but they are not publishable
primary results: the prompt author also wrote the recognizers, the set is
small, and zero observed false positives does not establish a low population
false-positive rate.

## Prior custom detector diagnostic

The researcher separately reported the prior custom-rule all-case counts as
51 correctly flagged positives, 4 missed positives, 4 false alarms, and 21
correctly ignored negatives: 51/55 = 92.7% recall and 4/25 = 16.0% FPR.
Those are supplied counts, not recomputed by the revised Presidio evaluator.
They remain exploratory because the prompts and rules were authored together.

## Revised experiment

The revised evaluator compares Presidio's default recognizers with Presidio
plus Pakistan-specific recognizers, evaluates every row in the in-house
challenge set, counts wrong extra labels as false positives, and reports
Wilson intervals. Its current challenge-set metrics are exploratory and do
not constitute the independent primary result. Machine-readable outputs are
under `improved_experiment/results/v2/`.

No independent prompt set has been supplied or scored. Consequently, there
are no publishable revised precision, recall, F1, or false-positive-rate
claims at this stage. The independent set must be authored by a collaborator
unfamiliar with the frozen rules, include the documented sample minimums, and
receive manual annotation and native-speaker review for Urdu before it is run.

## Error cases worth investigating

- A 13-digit order reference can be indistinguishable from a CNIC by digits
  alone. The extended recognizer therefore requires nearby CNIC/identity
  context; this may reduce false positives but can miss unlabelled identifiers.
- The prior secret regex missed an Urdu password form, demonstrating that
  English-only credential patterns do not establish Urdu secret coverage.
- The prior phone recognizer missed `(0092) 300 ...`; the revised phone
  recognizer includes parenthesized country-code syntax, which still requires
  independent testing.
- One known mixed-script phrase was corrected to `غیر عوامی`, but no native
  speaker has reviewed the full Urdu corpus. No Urdu language-performance
  claim should be made from it.

## Scope and limitations

The revised comparison concerns format/context detection of Pakistani
identifiers. It does not verify CNIC issuance, phone assignment, account
ownership, or the real-world prevalence of any identifier. Corporate
confidentiality remains a separate research problem: a regex or keyword list
does not reliably classify arbitrary confidential meeting notes or business
strategy. No corporate-context performance claim is made here.
