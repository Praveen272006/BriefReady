# Round 3 – Improvement 2: Intelligent Contradiction and Conflict Resolution

## Implemented
- Expanded the AI response schema so each conflict includes its affected field, conflict type, severity, source evidence, explanation, potential impact, and a targeted client clarification question.
- Updated the analysis instructions to distinguish genuine contradictions from missing information and to require two exact source excerpts supporting opposite expectations.
- Added deterministic backend validation: a conflict is retained only when at least two distinct evidence excerpts are exact substrings of the original client request. Invalid or unsupported conflict claims are discarded.
- Updated the frontend conflict cards to display the potential impact and the suggested client question.
- Added unit tests for valid conflicts, unsupported evidence, and duplicate evidence.

## Local verification
- `python -m pytest -q tests/test_conflicts.py tests/test_evidence_verification.py` – 5 passed.
- Full backend test collection in the packaging environment could not run because the environment lacks the `google-genai` dependency and has an existing legacy import-path issue in `app/test_analyzer_regression.py`. Re-run in the project's configured Python environment after installing `requirements.txt`.
- Frontend build should be re-run on the developer machine with `npm ci` followed by `npm run build`; the packaged environment did not contain complete `node_modules` type packages.

## Notes
The application has not been deployed or pushed to GitHub by this package. Review locally, run tests/build, then commit and deploy.
