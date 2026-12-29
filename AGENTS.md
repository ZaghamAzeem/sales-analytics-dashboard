# Sales Analytics Dashboard development guide

## Architecture

- Keep `app.py` as the entry point. Put Streamlit widgets, session handling and charts in `dashboard/ui/`.
- Keep CSV checks in `dashboard/validation/` and business logic, calculations and exports in `dashboard/processing/`. Both packages must work without Streamlit.
- Avoid unnecessary dependencies. Pin new runtime dependencies in `requirements.txt`.

## Coding

- Write readable, maintainable Python 3.12. Use meaningful function and variable names.
- Keep functions focused. Add comments to explain non-obvious logic or decisions.

## Testing

- Preserve existing functionality. Run relevant tests after every code change.
- Add focused tests under `tests/`. For UI changes, use Streamlit AppTest and verify startup and the affected screen.
- Run the full suite with `python -m pytest -q` and check dependencies with `python -m pip check`.
- Report failures and untested paths. Never claim that unexecuted tests passed.

## Security

- Never hardcode API keys or passwords. Never expose confidential information in code, logs, commits or reports.
- Keep uploaded records in session memory only. Never log sales rows or commit customer files.
- Use fictional data for development and testing. Keep sample data aligned with the acceptance criteria.

## Deployment

- The app must run locally without Codex, AWS credentials or external services.
- Follow `README.md` for setup. From the repository root, run `python -m streamlit run app.py`.
- Obtain explicit approval before deploying externally.

## Git

- Use feature branches for significant changes.
- Review `git status` and `git diff --staged` before committing. Check for unintended files and secrets.
- Request and receive approval before pushing.

## Documentation

- Before changing behavior, read `docs/REQUIREMENTS.md` and `docs/ACCEPTANCE_CRITERIA.md`. Follow `docs/ARCHITECTURE.md` and the approved scope.
- Update `README.md` and relevant documentation whenever functionality or setup changes.

## Containerization and regression checks

- Keep the runtime on the tested Python slim version with pinned runtime requirements, headless Matplotlib, non-root execution and a Streamlit health check. Bind to 0.0.0.0:8501 inside Docker. Publish only on host loopback for local testing.
- Update the exact paths in .dockerignore and Dockerfile together. Review their contents. Include only fictional sample data. Keep credentials, personal data, local environments and test fixtures out of images and layers. Use BuildKit secret mounts for build-only trust material.
- Run the full host suite and dependency checks above. For Docker changes, run `docker build --check .` and `docker build -t sales-dashboard:2.1.0 .`. Document cache use and any trusted CA override.
- Test a separate container with an unused loopback port. Check startup logs, health, UID, pip consistency and the runtime file inventory. Verify sample totals, targets above and below revenue, filters and CSV export. Confirm clean shutdown and remove only the test container.
- Use the dashboard-qa skill for release reviews. Record evidence, failures and untested paths in DOCKER_TEST_REPORT.md. Keep README.md and DOCKER_GUIDE.md aligned. Obtain explicit approval before publishing images or merging.
