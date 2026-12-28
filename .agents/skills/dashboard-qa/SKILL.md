---
name: dashboard-qa
description: Run evidence-based QA for a Python dashboard and write a Markdown report. Use for dashboard regression testing, release readiness reviews, or checks of data validation, calculations, UI behavior, dependencies, security and performance.
---

# Dashboard QA

Use the project's framework, documented commands and acceptance criteria. Adapt examples to the dashboard. Respect any narrower scope requested by the user and disclose coverage gaps.

Use fictional fixtures and local, isolated services. Preserve existing edits and historical reports. Do not change application code, tests or dependency pins during the review. Never push or deploy. Stop any local services you started.

## Workflow

1. **Inspect the project.** Read applicable AGENTS.md files. Record the branch, revision, working tree changes and Python version where available. Locate entry points, configuration, dependencies, validation, calculations, UI, tests and fixtures.
2. **Review requirements.** Read the README, business rules, acceptance criteria, architecture and prior QA reports. Map each important requirement to a check and expected result. Flag ambiguous rules. Treat previous results as historical evidence only.
3. **Review code quality.** Trace input through processing to display and export. Check separation of responsibilities, naming, duplication, hardcoded settings, exception handling and state isolation. Cite file locations and explain user impact.
4. **Run existing tests.** Use the documented development environment and test runner, such as `python -m pytest -q` or `python -m unittest discover -s tests -v`. Record commands, exit codes, counts, skips, errors and warnings. Avoid counting overlapping suites twice. If setup or collection fails, report the blocker and continue independent checks.
5. **Check input validation.** Exercise valid, empty, malformed and boundary inputs. Include missing fields, invalid types, dates, encoding and size limits where applicable. Verify useful errors, rejection of invalid rows as specified, and recovery with corrected input.
6. **Verify calculations.** Compute expected results independently using small fictional examples. Compare totals, rounding, grouping, ties, date boundaries and empty selections with actual results. For sales, verify whether transactions count rows or distinct receipts. Reconcile filtered metrics with exported data.
7. **Exercise the UI.** Start locally on loopback using the documented command. Use framework tests such as Streamlit AppTest and a browser where available. Check startup, inputs, filters, reset, charts, empty states, settings and downloads. Check keyboard navigation and narrow screens. Record browser coverage separately from automated checks.
8. **Inspect dependencies.** Run `python -m pip check` or the project equivalent. Review runtime and test warnings, affected packages and versions. Distinguish incompatibilities from deprecations. Do not upgrade packages during QA.
9. **Check credential exposure.** Inspect tracked source, configuration and examples for embedded credentials and sensitive logging. Use redacted scanner output or filename-only searches. Never print, copy, transmit or try suspected secrets. Report only location, category and remediation.
10. **Identify limitations.** Revisit known issues. Check slow reruns, repeated computation and memory use on bounded synthetic inputs. Record workload and timings when measured. Label suspected risks separately from observed problems. List unsupported features and unverified environments.
11. **Write the report.** Use the requested destination or create QA_REPORT.md in the repository root. If occupied, use a unique timestamped filename unless replacement was requested. Write a report even when blocked. Verify the saved file, review Git status and return the path and key findings.

## Report format

Start with the project, date, revision, environment, scope, evidence sources and a short readiness assessment. Summarize automated counts separately from manual checks. Include commands and exit codes. Use all headings below, stating when evidence is unavailable.

### Passed tests
List only executed checks that met expectations. Include requirement, method, expected result and observed evidence. Group related passing cases where useful.

### Failed tests
Give severity, affected requirement, reproducible steps, expected and actual behavior, and sanitized evidence. Separate runner errors from assertion failures.

### Untested functionality
List skipped, blocked and unexecuted checks, why they remain open and how to verify them. Static inspection alone cannot establish a runtime pass.

### Security concerns
Describe exposure, impact and mitigation without sensitive values. State the limits of the inspection.

### Performance concerns
Separate measurements from hypotheses. Include dataset size, environment and comparison threshold when available.

### Remaining limitations
Summarize unresolved constraints, known issues and their effect on users.

### Recommended improvements
Prioritize actions by impact and urgency. Link each action to a finding and a concrete verification step.
