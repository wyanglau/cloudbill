---
description: Run the test suite with coverage and fix any failures
---

Run `.venv/bin/pytest --cov=app --cov-report=term-missing` (create the venv per CLAUDE.md
if missing). If anything fails, fix the implementation — not the tests — unless the test
itself is demonstrably wrong. Coverage target is >=80%; if below, add tests for the
uncovered lines shown in the report.
