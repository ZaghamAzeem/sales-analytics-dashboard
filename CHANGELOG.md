# Changelog

## 2.1.0 — Unreleased

This candidate includes the work previously listed under the unreleased
2.0 milestone. No separate 2.0 release was tagged.

### Docker and release automation

- Pin the Python base image digest and reuse BuildKit and pip caches.
- Document optional runtime configuration and test container health in CI.
- Require a protected version tag, approved commit and exact first tag
  to create a GHCR package. Require private visibility for existing packages
  and verify visibility and digest after publishing.

### Revenue targets and settings

- Compare filtered sales with a positive revenue target. The dashboard shows
  actual revenue, achievement percentage, remaining amount, excess, status
  and a progress bar. Achievement can exceed 100%.
- Manage the company name, display currency and optional target together in
  the sidebar. Resetting filters preserves these settings for the session.
  Currency selection changes labels only. Invalid targets leave the sales
  report available.
- Use `dashboard.processing.sales.analyze_revenue_target` independently of
  Streamlit. CSV exports retain the existing sales columns and source order.

### Testing and development

- Expanded the automated suite from 27 to 42 cases, including exact target
  comparisons, invalid inputs, empty selections and session settings.
- Added the repository-level `$dashboard-qa` skill for repeatable reviews and
  updated contributor guidance. Runtime and development dependencies are unchanged.

### Known issues

- Rounded achievement text and the progress bar can disagree with exact status.
  Extreme monetary values can lose precision.
- Long daily series can omit markers. Matplotlib emits NumPy date deprecation
  warnings. The initial Streamlit test can time out on a cold start.
- Settings are session-only. Authentication, full mobile coverage and concurrent
  load testing remain outside this release.
