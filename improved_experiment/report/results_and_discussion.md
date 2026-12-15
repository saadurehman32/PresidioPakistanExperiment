# IEEE-style Results and Discussion

## Final experimental results

The final test contained 27 synthetic cases: 18 sensitive cases and 9 negative cases. The improved policy produced 18 true positives, 9 true negatives, 0 false positives, and 0 false negatives. Overall precision, recall, and F1 were 100.0%, and the false-positive rate was 0.0%.

| Subset | TP | FP | TN | FN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Overall | 18 | 0 | 9 | 0 | 100.0% | 100.0% | 100.0% | 0.0% |
| PAK CNIC | 1 | 0 | 9 | 0 | 100.0% | 100.0% | 100.0% | 0.0% |
| Pakistan IBAN | 5 | 0 | 9 | 0 | 100.0% | 100.0% | 100.0% | 0.0% |
| Phone | 3 | 0 | 9 | 0 | 100.0% | 100.0% | 100.0% | 0.0% |
| Pattern secret | 6 | 0 | 9 | 0 | 100.0% | 100.0% | 100.0% | 0.0% |
| Corporate confidential context | 3 | 0 | 9 | 0 | 100.0% | 100.0% | 100.0% | 0.0% |

Per-language recall was 100.0% for English, Roman Urdu, Urdu, and mixed text in this final synthetic set.

## Original versus improved pilot

The original baseline reported 36.0% recall on 50 prompts; the extended pilot reported 98.0% recall. Those figures were exact-span measurements with 176-177 false detections in the all-subset comparison, one target per generated prompt, and no TN or FPR reporting. They were also dominated by format-shaped synthetic values and ticket-reference negative controls.

The improved final protocol uses manually labeled binary ground truth, realistic negatives, valid and invalid IBAN logic, separate context and pattern channels, split isolation, TN/FPR reporting, and per-language/category results. It should be treated as a corrected small pilot, not direct evidence of real-world recall.

## Detected failure cases

The final improved run has no false positives or false negatives. This is stronger than the prior result but should not be interpreted as zero generalization error.

## Threats to validity

The dataset contains 80 generated cases and only 27 final-test cases, so confidence intervals would be misleading. Template repetition, synthetic wording, unknown real-world number distributions, and limited Urdu natural-language coverage remain threats. The corporate heuristic is deliberately a pilot baseline, not a general confidential-information classifier. Invalid IBAN cases should include more malformed and near-valid examples. The phone detector recognizes formats but does not perform carrier or assignment verification.

## Claims requiring correction

- “The detector achieved approximately 98% recall” should be corrected to describe the exact experimental configuration and synthetic dataset.
- “This demonstrates production leakage protection” is unsupported.
- “Roman Urdu detection is complete” is unsupported; the separate language subset is limited.
- “IBAN detection was validated” is incorrect where the original values were format-shaped but lacked MOD-97 validation.
- “Corporate confidential information is detected” is too broad; only synthetic pattern/keyword contexts were evaluated.
- “The synthetic result represents Pakistani real-world traffic” is unsupported.
