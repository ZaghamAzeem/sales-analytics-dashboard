#!/usr/bin/env bash
# Exercise the actual workflow Bash with local functions. No registry access.
set -euo pipefail
workflow=.github/workflows/publish-image.yml
step() {
  awk -v marker="$1" '
    index($0, marker) { found=1 }
    found && /^        run: \|/ { body=1; next }
    body && /^      - / { exit }
    body { print substr($0, 11) }
  ' "$workflow"
}
approval=$(step 'name: Require the approved release commit')
registry=$(step 'id: registry')
[[ -n "$approval" && -n "$registry" ]]
export REVISION=0123456789012345678901234567890123456789
APPROVED_SHA=$REVISION bash -euc "$approval"
for invalid in '' other 0123456789012345678901234567890123456788; do
  if APPROVED_SHA=$invalid bash -euc "$approval" 2>/dev/null; then exit 1; fi
done

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
export GITHUB_OUTPUT=outputs GITHUB_STEP_SUMMARY=summary GH_TOKEN=fake
export GITHUB_API_URL=https://example.invalid GITHUB_REPOSITORY_OWNER=example
export GITHUB_ACTOR=demo OWNER_TYPE=User IMAGE=ghcr.io/example/demo:2.1.0 TESTED_ID=abc
export manifest='{"config":{"digest":"abc"}}'
hash=$(printf %s "$manifest" | sha256sum | cut -d' ' -f1)
export hash
sleep() { echo retry >> retries; }
curl() {
  case "$*" in
    *package.json*)
      local visibility=private
      case "$scenario" in
        first*|missing|wrong_tag|later_missing)
          if [[ ! -f pushed || "$scenario" == first_timeout ||
                ( "$scenario" == first_delay && ! -f retries ) ]]; then
            echo '{"message":"Package not found."}' > package.json
            echo 404; return
          fi
          if [[ "$scenario" == first_public ]]; then visibility=public; fi ;;
        public|internal) visibility=$scenario ;;
        bad404) echo '{}' > package.json; echo 404; return ;;
        unauthorized) echo 401; return ;;
        server) echo 500; return ;;
        disappeared)
          if [[ -f manifest.json ]]; then
            echo '{"message":"Not Found"}' > package.json
            echo 404; return
          fi ;;
        denied) echo 403; return ;;
        malformed) echo '{}' > package.json; echo 200; return ;;
        changed) if [[ -f manifest.json ]]; then visibility=public; fi ;;
      esac
      printf '{"name":"demo","package_type":"container","visibility":"%s"}' "$visibility" > package.json
      echo 200 ;;
    *manifest.json*)
      if [[ "$scenario" == first_denied ]]; then
        echo 403
      elif [[ "$scenario" == conflict || "$scenario" == first_conflict ]]; then
        echo '{"config":{"digest":"other"}}' > manifest.json; echo 200
      elif [[ -f pushed || "$scenario" == existing ]]; then
        printf %s "$manifest" > manifest.json; echo 200
      elif [[ "$scenario" == unknown || "$scenario" == first_repo ]]; then
        echo '{"errors":[{"code":"NAME_UNKNOWN"}]}' > manifest.json; echo 404
      else
        echo '{"errors":[{"code":"MANIFEST_UNKNOWN"}]}' > manifest.json; echo 404
      fi ;;
    *) echo '{"token":"dummy"}' ;;
  esac
}
docker() {
  case "$1" in
    push) touch pushed; if [[ "$scenario" == digest_mismatch ]]; then hash=$(printf '%064d' 0); fi; echo "2.1.0: digest: sha256:$hash size: 100" ;;
    pull) [[ "$scenario" != pull_failure ]] ;;
    image) if [[ "$2" == inspect ]]; then echo abc; fi ;;
    *) return 1 ;;
  esac
}
export -f curl docker sleep
for scenario in missing wrong_tag later_missing denied unauthorized server bad404 malformed \
    public internal changed disappeared unknown conflict existing new pull_failure digest_mismatch \
    first first_repo first_denied first_conflict first_delay first_timeout first_public; do
  export scenario GITHUB_REF_NAME=v2.1.0 FIRST_TAG=
  case "$scenario" in
    first*|bad404|public|internal|denied|unauthorized|server|disappeared) FIRST_TAG=v2.1.0 ;;
    wrong_tag) FIRST_TAG=v2.0.0 ;;
    later_missing) FIRST_TAG=v2.1.0; GITHUB_REF_NAME=v2.1.1 ;;
  esac
  export IMAGE="ghcr.io/example/demo:${GITHUB_REF_NAME#v}"
  mkdir "$scenario"
  cd "$scenario"
  result=failed
  if bash -euo pipefail -c "$registry" >log 2>&1; then result=passed; fi
  case "$scenario" in
    new|first|first_repo|first_delay) [[ "$result" == passed && -f pushed ]] ;;
    existing) [[ "$result" == passed && ! -f pushed ]] ;;
    pull_failure|digest_mismatch|first_timeout|first_public) [[ "$result" == failed && -f pushed ]] ;;
    *) [[ "$result" == failed && ! -f pushed ]] ;;
  esac
  if [[ "$result" == passed ]]; then
    grep -Fq "ghcr.io/example/demo@sha256:$hash" summary
  fi
  if [[ "$scenario" == first_delay ]]; then [[ $(wc -l < retries) == 1 ]]; fi
  if [[ "$scenario" == first_timeout ]]; then [[ $(wc -l < retries) == 4 ]]; fi
  echo "$scenario OK"
  cd ..
done
