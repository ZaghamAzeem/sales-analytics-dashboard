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
for invalid in '' other; do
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
curl() {
  case "$*" in
    *package.json*)
      local visibility=private
      case "$scenario" in
        public) visibility=public ;;
        missing) echo 404; return ;;
        denied) echo 403; return ;;
        malformed) echo '{}' > package.json; echo 200; return ;;
        changed) if [[ -f manifest.json ]]; then visibility=public; fi ;;
      esac
      printf '{"name":"demo","package_type":"container","visibility":"%s"}' "$visibility" > package.json
      echo 200 ;;
    *manifest.json*)
      if [[ "$scenario" == conflict ]]; then
        echo '{"config":{"digest":"other"}}' > manifest.json; echo 200
      elif [[ -f pushed || "$scenario" == existing ]]; then
        printf %s "$manifest" > manifest.json; echo 200
      elif [[ "$scenario" == unknown ]]; then
        echo '{"errors":[{"code":"NAME_UNKNOWN"}]}' > manifest.json; echo 404
      else
        echo '{"errors":[{"code":"MANIFEST_UNKNOWN"}]}' > manifest.json; echo 404
      fi ;;
    *) echo '{"token":"dummy"}' ;;
  esac
}
docker() {
  case "$1" in
    push) touch pushed; echo "2.1.0: digest: sha256:$hash size: 100" ;;
    pull) [[ "$scenario" != pull_failure ]] ;;
    image) if [[ "$2" == inspect ]]; then echo abc; fi ;;
    *) return 1 ;;
  esac
}
export -f curl docker
for scenario in missing denied malformed public changed unknown conflict existing new pull_failure; do
  export scenario
  mkdir "$scenario"
  cd "$scenario"
  result=failed
  if bash -euo pipefail -c "$registry" >log 2>&1; then result=passed; fi
  case "$scenario" in
    new) [[ "$result" == passed && -f pushed ]] ;;
    existing) [[ "$result" == passed && ! -f pushed ]] ;;
    pull_failure) [[ "$result" == failed && -f pushed ]] ;;
    *) [[ "$result" == failed && ! -f pushed ]] ;;
  esac
  if [[ "$result" == passed ]]; then
    grep -Fq "ghcr.io/example/demo@sha256:$hash" summary
  fi
  echo "$scenario OK"
  cd ..
done
