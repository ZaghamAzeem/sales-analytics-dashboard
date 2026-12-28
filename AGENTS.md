# Sales Analytics Dashboard development guide

## Local workflow

Work from the repository root using Python 3.12. Follow README.md to create and
activate .venv. Install dependencies with `python -m pip install -r requirements.txt`.
Start the app with `python -m streamlit run app.py`. Keep local execution independent
of Codex, AWS credentials and external services.

## Component boundaries

- Read docs/REQUIREMENTS.md and docs/ACCEPTANCE_CRITERIA.md before changing behavior.
  Follow docs/ARCHITECTURE.md and the scope of the requested implementation phase.
- Keep app.py as the entry point. Put Streamlit widgets, session handling and
  Matplotlib presentation in dashboard/ui/.
- Keep CSV structure and field checks in dashboard/validation/. Put data
  transformations, calculations and exports in dashboard/processing/.
  Both packages should work independently of Streamlit.
- Keep uploaded records in session memory. Never log sales rows or commit
  customer files, credentials or local configuration secrets.
- Use synthetic data in data/samples/ and tests/fixtures/. Keep the reference
  CSV aligned with the acceptance criteria.
- Pin new runtime dependencies in requirements.txt and document setup changes.

## Verification

Add focused unittest cases under tests/ for changed behavior. Use Streamlit AppTest
for the interface. Run `python -m unittest discover -s tests -v` and
`python -m pip check`. For interface changes, verify startup and check the affected
screen. Review Git status for accidental data files and report any untested paths.
