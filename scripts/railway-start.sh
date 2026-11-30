#!/bin/sh
# Railway start script (Dockerfile.railway). Runs as root only to prepare files, then hands over to Harvey
# as the harvey user. Private configuration comes from Railway variables, base64-encoded so multi-line
# files survive the variables editor, and is written fresh on every start (the variables are the source of
# truth; edit them in Railway, not in the container):
#   HARVEY_LOCAL_YAML_B64            -> /app/harvey.local.yaml
#   HARVEY_PRODUCT_KNOWLEDGE_B64     -> /app/skills/product_knowledge.md
#   HARVEY_COMPETITIVE_INTEL_B64     -> /app/skills/competitive_intel.md
#   HARVEY_EMAIL_RULES_B64           -> /app/skills/email_rules.md
#   GMAIL_TOKEN_JSON_B64             -> /app/data/gmail_token.json (first start only; Harvey refreshes it)
set -eu
DATA=/app/data
mkdir -p "$DATA"
chown harvey:harvey "$DATA"
umask 077

put() {
  val="$(printenv "$1" 2>/dev/null || true)"
  [ -n "$val" ] || return 0
  if ! printf '%s' "$val" | base64 -d > "$2.tmp" 2>/dev/null; then
    rm -f "$2.tmp"
    echo "railway-start: $1 is not valid base64; $2 left unchanged" >&2
    return 0
  fi
  mv "$2.tmp" "$2"
  chown harvey:harvey "$2"
  echo "railway-start: wrote $2 from $1"
}

put HARVEY_LOCAL_YAML_B64 /app/harvey.local.yaml
put HARVEY_PRODUCT_KNOWLEDGE_B64 /app/skills/product_knowledge.md
put HARVEY_COMPETITIVE_INTEL_B64 /app/skills/competitive_intel.md
put HARVEY_EMAIL_RULES_B64 /app/skills/email_rules.md
[ -f "$DATA/gmail_token.json" ] || put GMAIL_TOKEN_JSON_B64 "$DATA/gmail_token.json"

[ "$#" -gt 0 ] || set -- run
exec /usr/local/bin/harvey "$@"
