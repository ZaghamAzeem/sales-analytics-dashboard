# Sales Analytics Dashboard 2.1.0 release readiness

**Hold the release.** The candidate is based on main commit
`6bfb1f51f657f40b2e495f5bda91f200b701666e` (PR #5).
The local v2.1.0 tag points to an older commit and must not be pushed.
After review, merge and successful main CI, obtain approval to replace
that local tag with one on the reviewed commit. No remote tags were listed.

## Changes in this PR

- CHANGELOG, README and local image examples identify 2.1.0 as the upcoming
  release. The 2.0 work was never separately tagged. Prior test records stand.
- The workflow now requires package metadata confirming a private container
  with the expected name. It checks before lookup, again immediately before
  push and after publication. First creation requires the
  exact environment-approved commit and tag plus corroborating absence from
  the package API and authenticated registry. The exception never accepts
  explicit non-private visibility. All later releases require private metadata.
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
  a first private publication using the
  [environment checklist](DOCKER_GUIDE.md#private-ghcr-releases). The owner
  reported no packages displayed. A 404 alone cannot prove absence. GitHub defaults new containers to private.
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

Local pytest passed 42 tests with 52 warnings. Pip check and actionlint
passed. `bash tests/check_release.sh` exercises SHA approval and 25 simulated
registry scenarios. These include matching and incorrect first tags, stale
approval on a later tag, missing and changing visibility, retry exhaustion,
denied access, conflicting versions, digest mismatch and failed pulls.
The tests execute the workflow shell with local stubs and no credentials.

No GitHub settings were changed. No hosted release, GHCR authentication,
package creation, actual visibility verification or live pull was tested.
Environment approval and protected tags still require owner configuration.
The setup cannot prevent concurrent changes by another authorized writer.
