#!/usr/bin/env bash
# No Docker credentials. A bare 401 challenge alone also occurs for public images.
set -euo pipefail
path=${IMAGE#ghcr.io/}
headers=()
require_denial() {
  local ref status
  for ref in 2.1.0 "$DIGEST"; do
    status=$(curl -q -sS --max-time 20 -o /dev/null -w '%{http_code}' \
      "${headers[@]}" "https://ghcr.io/v2/$path/manifests/$ref")
    [[ "$status" == 401 || "$status" == 403 ]] || {
      echo "Anonymous denial not confirmed (HTTP $status)" >&2
      exit 1
    }
  done
}
require_denial
response=$(curl -q -sS --max-time 20 -w '%{http_code}' \
  "https://ghcr.io/token?service=ghcr.io&scope=repository:$path:pull")
case "${response: -3}" in
  401|403) exit 0 ;;
  200)
    token=$(jq -er '.token // .access_token | strings | select(length > 0)' <<<"${response::-3}")
    headers=(-H "Authorization: Bearer $token")
    require_denial ;;
  *) echo "Unexpected anonymous token response" >&2; exit 1 ;;
esac
