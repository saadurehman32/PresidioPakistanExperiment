# IEEE-style Methodology

## Dataset construction

The pilot used fully synthetic prompts generated from fixed templates and a fixed random seed of 20260715. Each row has a unique ID, category, subcategory, language, input text, manually assigned binary ground-truth label, expected sensitive type, generation method, split, and synthetic marker. The dataset is divided into development, validation, and final-test subsets to prevent the final test from being used for implementation tuning.

Positive identifier cases cover Pakistani CNIC forms (dashed, continuous, and spaced), Pakistani phone formats (+92, 0092, and 03XX), and Pakistani IBAN representations (continuous, lower-case, upper-case, and space-separated). Synthetic IBANs satisfy Pakistani length and MOD-97 constraints. Negative identifier cases use realistic order IDs, invoice numbers, transaction references, dates, serial numbers, database identifiers, malformed IBANs, wrong country codes, and invalid checksums.

The language groups are English, Roman Urdu, Urdu script, and mixed-language text. Natural-looking template sentences were varied across groups rather than automatically translating one English prompt.

Secret cases are entirely fictional and include API assignments, mock bearer tokens, database URLs, passwords, and private-key labels. Corporate-confidentiality positives are separate synthetic internal meeting, pricing, acquisition, operational, or strategy statements. Public corporate text is included as a negative control.

## Detection architecture

The implementation uses deterministic binary rules. CNIC detection uses 13-digit dash, continuous, or space-separated formats. IBAN detection requires a 24-character PK string, PK bank/account character structure, and MOD-97 checksum remainder 1. Phone detection recognizes +92, 0092, and 03XX formatting and is explicitly format-only. Secret detection recognizes known synthetic secret formats. Corporate confidentiality is represented by a separate keyword/context heuristic and is not a trained classifier.

No probabilistic confidence threshold was invented because the policy is deterministic. The frozen configuration is recorded in `improved_experiment/data/frozen_config.txt`.

## Evaluation protocol

The development and validation portions were used to construct and refine the improved policy. The final test was held out and not used to change detector rules after the freeze. The evaluator computes exact case-level binary outcomes. A sensitive case is a true positive only if the ground-truth type is emitted. A negative case is a true negative only if no sensitive type is emitted. A negative case with one or more predictions is a false positive. A sensitive case with no matching prediction is a false negative.

Precision, recall, F1, and false-positive rate are reported overall and by category and language. Zero denominators are defined as zero. Pattern-secret and context-based corporate confidentiality are reported separately.

## Reproducibility

Run the generator and evaluator with the repository virtual environment as described in the improved experiment README. The seed and configuration are fixed. Results are written as CSV.

## Ethics and limitations

The dataset is synthetic and does not represent real Pakistani traffic. CNIC, phone, and IBAN format matches do not establish that an identifier belongs to a real person or account. The corporate context heuristic can miss nuanced confidential prose and can misclassify public text containing confidential vocabulary. The small pilot does not estimate real-world prevalence or provide production-level security guarantees.
