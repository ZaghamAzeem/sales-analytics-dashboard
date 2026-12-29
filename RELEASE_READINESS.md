# Sales Analytics Dashboard 2.1.0 release readiness

**Hold the release.** This review covers the proposed changes on top of
main commit `26bb46116645258e15d6e69b652ed3d228b11a3f` (PR #4).
[Docker CI #5](https://github.com/ZaghamAzeem/sales-analytics-dashboard/actions/runs/52558526760)
passed for that base. The existing local annotated v2.1.0 points there and
would run the older workflow. Do not push it. No remote Git tags were
listed. After merge and successful main CI, recheck versions and obtain
approval to replace the unpublished local tag on the reviewed commit.

## Changes in this PR

- CHANGELOG, README and local image examples identify 2.1.0 as the upcoming
  release. The 2.0 work was never separately tagged. Prior test records stand.
- The workflow now requires package metadata confirming a private container
  with the expected name. It checks before lookup, again immediately before
  push and after publication. Only a missing manifest in an existing package
  permits a new version. There is no visibility mutation or automatic bootstrap.
- Because this repository is public, the downloadable image archive has
  been removed. The publishing job now needs contents read as well as
  packages write to check out the verified commit. It builds, tests and pushes
  one image on one runner. Host regression tests remain in the read-only job.
  Checkout does not persist credentials. Registry login follows container tests.
  Source, ordinary CI caches, logs and release metadata remain accessible
  to repository readers. A private package does not make the source private.

## Live checks and administrator actions

- GitHub reported a public personal repository. The active protect-main
  ruleset requires PRs and blocks deletion and force pushes. It requires
  zero approvals, allows stale reviews, allows unresolved threads and has
  an always-bypass role (ID 5). The effective rules and branch summary show
  no mandatory status checks. The classic protection detail API returned 403.
- Require the GitHub Actions Docker CI job `test` on the latest changes,
  one independent approval, dismissal of stale reviews and resolved threads.
  Limit bypass to emergencies. With one maintainer, require CI and a recorded
  review checklist until an independent reviewer is available.
- No active release tag ruleset was listed and the environments list was empty.
  Restrict v* creation to release maintainers and prohibit updates and deletions.
  Require independent review on ghcr-production, prevent self-review and
  restrict deployment refs to release tags. Configure GHCR_APPROVED_SHA only
  in that environment as described in the [guide](DOCKER_GUIDE.md#private-ghcr-releases).
  The tag carries its own workflow, so protect who can create it.
- Package metadata returned 404 and package enumeration returned 403.
  **Actual visibility, access and version availability remain unknown.**
  An owner must verify package settings, restrict writers and check that
  2.1.0 is unused before release. If absent, obtain separate approval for
  a first private publication. GitHub defaults new containers to private.
  Separate visibility checks cannot prevent an administrator changing
  visibility concurrently. No settings, package or tag were changed here.

## Plan limits and alternatives

Public repositories support these branch and tag rules and environment
reviewers on GitHub Free. No upgrade is indicated. For private repositories
branch rules generally require Pro or Team or higher. Private environment
reviewers require Enterprise on GitHub.com. Where unavailable, limit write
access, record independent review on the PR, check CI and require an owner
to authorize the exact SHA. This procedural fallback cannot replace enforced
rules. The current workflow deliberately blocks unprotected tags.

[GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)
· [Environment restrictions](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
· [GHCR visibility](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)

## Evidence and limits

Local pytest passed 42 tests with 52 warnings. Pip check, actionlint and
Dockerfile checks passed. Run `bash tests/check_release.sh` for commit
approval tests and ten mocked registry scenarios. These cover missing,
denied, malformed, public and changing visibility, unknown repository,
conflicting and matching versions, a new version and failed retrieval.
The mocks use no live credentials. Real tag triggering, environment review,
registry authentication, push, digest retrieval and private access enforcement
were not exercised. Check the PR's Docker CI result separately.

The updated container step passed locally using the existing dashboard image
and a local-only tag. It verified ID, health, HTTP, UID 10001, dependencies
and cleanup. Mocked successful runs also verified the literal digest reference
in the job summary.
