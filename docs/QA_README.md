# Day 19 integration QA
Extract at repository root. Start the existing FastAPI server, then run:

    python -m pytest tests/test_qa.py -v
    python -m src.qa.run_qa --budget 30000000 --allow-emergency

Read reports/qa/qa_summary.json, integration_results.csv and defect_tracker.csv.
Exit 1 means at least one check failed or errored. No database writes or model retraining.
Run while pipeline is idle. Fixed historical snapshot, 100 ATMs and seven-day scenario.
Timing is single-request elapsed time, not load testing. API counts are not full row reconciliation.
Manual checks still required: all dashboard pages, filters, downloads, feature leakage review,
model artifact reproducibility, and pipeline task audit. No production readiness claim.
