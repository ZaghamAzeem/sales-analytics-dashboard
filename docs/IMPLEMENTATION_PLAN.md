# Sales Analytics Dashboard implementation plan

The original phases below follow the [requirements](REQUIREMENTS.md) and [architecture](ARCHITECTURE.md). See the [QA report](../TEST_REPORT.md) for verified results and outstanding checks.

| Phase | Planned work | Completion check |
|---|---|---|
| 1. Standalone setup | Create a Python 3.12 virtual environment, declare tested Streamlit, Pandas and Matplotlib versions and document installation and launch. | A fresh environment starts the upload screen without Codex or cloud credentials. |
| 2. Ingestion | Build CSV parsing and validation with record-specific feedback. Add valid and malformed fixtures. | R01–R02 pass, including replacement of a valid file with an invalid one. |
| 3. Analytics | Implement exact monetary arithmetic, filtering, unique receipt counts, grouped totals and ties as independently testable functions. | R03–R06 and R09 match hand-calculated results. |
| 4. Interface | Connect the uploader, filters, metrics and Matplotlib views. Handle invalid ranges, missing days and empty results. | R07–R09 pass and chart totals reconcile with the metrics. |
| 5. Download | Serialize matching lines and add the download control with a description of exported fields. | R10 passes for quoting, safe text handling and filtered totals. |
| 6. Release checks | Run automated tests and a browser walkthrough. Document limitations, startup settings and recovery after restart. | All [acceptance checks](ACCEPTANCE_CRITERIA.md) pass on a clean local installation. |

Use Python unittest for data and calculation tests, Streamlit AppTest for supported interactions and browser checks for file selection, chart readability and actual downloads. Record observed results and failures. Docker image creation and AWS deployment remain future milestones.

## Lecture 10 delivery checks

Use the [HTTPS guide](HTTPS_GUIDE.md) to issue a private training CA and
enable the Nginx override. Run the existing Docker CI checks before
`tests/https_stack.sh`. That stage exercises temporary trust, rotation
and the return to plain HTTP in the same isolated Compose project.
