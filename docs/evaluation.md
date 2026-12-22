# Evaluation

The fixture manifest fixes development and held-out membership. `python manage.py evaluate_extraction --split heldout --output fixtures/heldout-report.json` uses the real extractor adapter. TP, FP, FN and exact match use the formulas in IMPLEMENTATION-PROMPT.md. Clean text is prelabelled and reported separately.

The current synthetic held-out gate passes locally, with 100% required-field micro precision/recall and 11 clean held-out fixtures. This is reproducibility evidence, not an accuracy claim.
