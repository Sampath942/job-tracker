#!/usr/bin/env bash
# End-to-end smoke test of the deployed interviews API (happy path only).
#
# Usage:
#   scripts/smoke-test.sh [API_KEY] [BASE_URL]
#
# The key can also come from the API_KEY environment variable; if neither is
# given the script asks for it without echoing it. Passing it as an argument
# leaves it in your shell history, so prefer the variable or the prompt.
# BASE_URL defaults to the Render deployment (use http://localhost:8000 locally).
#
# It calls every endpoint in order (create, get, list, duplicate check, update,
# bulk create, delete), then deletes what it created and checks that the number
# of interviews is back to what it was at the start.
#
# Only rows whose company is "Zz Smoke Test Co" are touched; rows left over
# from an earlier failed run are removed first.
#
# Limitation: company, role and focus-area names are shared lookup rows that
# the API never deletes. The ones used here have fixed names, so they are
# created once and reused on later runs.
#
# Needs only bash and curl (both ship with Git for Windows, macOS and Linux).

set -u

API_KEY="${1:-${API_KEY:-}}"
BASE_URL="${2:-https://job-tracker-l7bn.onrender.com}"
BASE_URL="${BASE_URL%/}"

if [ -z "$API_KEY" ]; then
  read -rsp "API key: " API_KEY
  echo
fi
if [ -z "$API_KEY" ]; then
  echo "No API key given." >&2
  exit 2
fi

MARKER="Zz Smoke Test Co"
API="/api/v1/interviews"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# curl on Windows is a native program and needs C:/... style paths.
if command -v cygpath >/dev/null 2>&1; then
  WORK_CURL="$(cygpath -m "$WORK")"
else
  WORK_CURL="$WORK"
fi

# The key goes in a private file so that it does not show up in the process list.
printf 'X-API-Key: %s\n' "$API_KEY" >"$WORK/headers"

if [ -t 1 ]; then
  GREEN=$'\033[32m'; RED=$'\033[31m'; CYAN=$'\033[36m'; YELLOW=$'\033[33m'; RESET=$'\033[0m'
else
  GREEN=""; RED=""; CYAN=""; YELLOW=""; RESET=""
fi

STATUS=""
RESP=""
IN_CLEANUP=0

step() { printf '\n%s%s%s\n' "$CYAN" "$1" "$RESET"; }
pass() { printf '  %sok%s  %s\n' "$GREEN" "$RESET" "$1"; }

# request METHOD PATH [BODY]  ->  sets STATUS and RESP
request() {
  local method=$1 path=$2 body=${3-}
  local args=(-s -m 100 -o "$WORK_CURL/body" -w '%{http_code}'
              -X "$method" -H "@$WORK_CURL/headers")
  if [ -n "$body" ]; then
    args+=(-H 'Content-Type: application/json' --data "$body")
  fi
  # -m 100: a sleeping free-tier Render service needs up to ~60s to wake up.
  STATUS=$(curl "${args[@]}" "$BASE_URL$path") || STATUS=000
  RESP=$({ tr -d '\r' <"$WORK/body"; } 2>/dev/null)
}

# call EXPECTED_STATUS METHOD PATH [BODY]  ->  request, and stop if the status differs
call() {
  local expect=$1 method=$2 path=$3 body=${4-}
  request "$method" "$path" "$body"
  if [ "$STATUS" = "000" ]; then
    die "$method $path: could not reach $BASE_URL"
  fi
  if [ "$STATUS" != "$expect" ]; then
    die "$method $path returned $STATUS, expected $expect. $RESP"
  fi
}

# check "message" COMMAND...  ->  passes when the command succeeds
check() {
  local message=$1
  shift
  if "$@"; then pass "$message"; else die "CHECK FAILED: $message"; fi
}

equals()   { [ "$1" = "$2" ]; }
differs()  { [ "$1" != "$2" ]; }
lowercase() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }
contains() { case $1 in *"$2"*) return 0 ;; esac; return 1; }

# Helpers that read the last response (FastAPI sends compact JSON).
jint() { printf '%s' "$RESP" | grep -oE "\"$1\":[0-9]+" | head -n 1 | cut -d: -f2; }
jraw() { printf '%s' "$RESP" | grep -oE "\"$1\":(\"[^\"]*\"|\[[^]]*\]|null|[0-9]+)" | head -n 1; }
jlist_count() { jraw "$1" | cut -d: -f2- | grep -o '"[^"]*"' | wc -l | tr -d ' '; }
occurrences() { printf '%s' "$RESP" | grep -o "$1" | wc -l | tr -d ' '; }

# Writes the ids of the smoke-test interviews, one per line, to the file $1.
list_smoke_ids() {
  local out=$1 offset=0 total=1
  : >"$out"
  while [ "$offset" -lt "$total" ]; do
    call 200 GET "$API/?limit=100&offset=$offset"
    total=$(jint total)
    printf '%s' "$RESP" \
      | grep -oiE "\{\"id\":[0-9]+,\"company_name\":\"$MARKER\"" \
      | grep -oE '[0-9]+' >>"$out"
    offset=$((offset + 100))
  done
}

total_interviews() {
  call 200 GET "$API/?limit=1"
  jint total
}

# Deletes every smoke-test interview; sets REMOVED to how many there were.
remove_smoke_interviews() {
  local id
  REMOVED=0
  list_smoke_ids "$WORK/ids"
  while read -r id; do
    [ -n "$id" ] || continue
    call 204 DELETE "$API/$id"
    REMOVED=$((REMOVED + 1))
  done <"$WORK/ids"
}

die() {
  printf '\n%s%s%s\n' "$RED" "$1" "$RESET" >&2
  if [ "$IN_CLEANUP" = 0 ]; then
    IN_CLEANUP=1
    printf '%sCleaning up any test interviews that were created...%s\n' "$YELLOW" "$RESET" >&2
    remove_smoke_interviews
  fi
  printf '\n%sSMOKE TEST FAILED%s\n' "$RED" "$RESET" >&2
  exit 1
}

# --------------------------------------------------------------------------

step "0. Preflight"
# A sleeping or redeploying Render service answers 502/503 (or nothing) for a
# while, so retry /health for up to ~2 minutes before giving up.
HEALTH_ATTEMPTS=24
for attempt in $(seq 1 "$HEALTH_ATTEMPTS"); do
  request GET /health
  if [ "$STATUS" = "200" ]; then break; fi
  echo "  waiting for the service (attempt $attempt/$HEALTH_ATTEMPTS, got $STATUS)..."
  sleep 5
done
call 200 GET /health
check "GET /health is ok" contains "$RESP" '"status":"ok"'
remove_smoke_interviews
if [ "$REMOVED" -gt 0 ]; then
  printf '  %sremoved %s leftover test interview(s) from an earlier run%s\n' "$YELLOW" "$REMOVED" "$RESET"
fi
BASELINE=$(total_interviews)
echo "  baseline: $BASELINE interview(s) in the database"

step "1. POST $API/ (create)"
CREATE_BODY=$(cat <<EOF
{"company_name":"$MARKER","role":"Smoke Test Engineer","role_type":2,"status":1,
"focus_areas":["Smoke Alpha","Smoke Beta"],"job_link":"https://example.com/smoke-test/job",
"date_of_interview":"2026-01-15",
"question_answers":[{"question":"Smoke question one?","answer":"Smoke answer one"}],
"feedback":"initial feedback"}
EOF
)
call 201 POST "$API/" "$CREATE_BODY"
ID=$(jint id)
check "created interview $ID" test -n "$ID"

step "2. GET $API/{id}"
call 200 GET "$API/$ID"
ORIGINAL_STATUS=$(jraw status)
ORIGINAL_ROLE_TYPES=$(jraw role_types)
check "company name round-trips" contains "$(lowercase "$RESP")" "\"company_name\":\"$(lowercase "$MARKER")\""
# The API stores company, role and focus-area names in lowercase.
check "role round-trips" contains "$(lowercase "$RESP")" '"role":"smoke test engineer"'
check "one role type" equals "$(jlist_count role_types)" 1
check "two focus areas" equals "$(jlist_count focus_areas)" 2
check "one question/answer pair" equals "$(occurrences '"question":')" 1
check "feedback round-trips" contains "$RESP" '"feedback":"initial feedback"'
check "job link round-trips" contains "$RESP" '"job_link":"https://example.com/smoke-test/job"'
check "date round-trips" contains "$RESP" '"date_of_interview":"2026-01-15"'

step "3. GET $API/ (list)"
call 200 GET "$API/?limit=100&offset=0"
check "total went from $BASELINE to $((BASELINE + 1))" equals "$(jint total)" "$((BASELINE + 1))"
check "limit and offset are echoed" contains "$RESP" '"limit":100,"offset":0'
list_smoke_ids "$WORK/ids"
check "new interview is in the list" grep -qx "$ID" "$WORK/ids"

step "4. POST $API/duplicates"
DUP_BODY=$(cat <<EOF
{"interviews":[
{"company_name":"$MARKER","role":"Smoke Test Engineer","date_of_interview":"2026-01-15","job_link":"https://example.com/smoke-test/job"},
{"company_name":"$MARKER","role":"Role That Does Not Exist"}]}
EOF
)
call 200 POST "$API/duplicates" "$DUP_BODY"
check "only the matching row is reported" equals "$(occurrences '"index":')" 1
check "the match is row 0" contains "$RESP" '"index":0'
check "match points at interview $ID" grep -qE "\"interview_ids\":\[([0-9]+,)*$ID(,[0-9]+)*\]" <<<"$RESP"

step "5. PATCH $API/{id}"
PATCH_BODY='{"role_type":3,"status":2,"feedback":"updated feedback","job_link":null,
"focus_areas":["Smoke Gamma"],
"question_answers":[{"question":"Smoke question two?","answer":"Smoke answer two"},{"question":"Smoke question three?"}]}'
call 200 PATCH "$API/$ID" "$PATCH_BODY"
check "status changed" differs "$(jraw status)" "$ORIGINAL_STATUS"
check "role type changed" differs "$(jraw role_types)" "$ORIGINAL_ROLE_TYPES"
check "feedback changed" contains "$RESP" '"feedback":"updated feedback"'
check "job link cleared with null" contains "$RESP" '"job_link":null'
check "focus areas replaced" equals "$(jlist_count focus_areas)" 1
check "question/answer pairs replaced" equals "$(occurrences '"question":')" 2
check "untouched fields are unchanged" contains "$(lowercase "$RESP")" '"role":"smoke test engineer"'
call 200 GET "$API/$ID"
check "update was persisted" contains "$RESP" '"feedback":"updated feedback"'

step "6. POST $API/bulk"
BULK_BODY='{"interviews":[
{"company_name":"Zz Smoke Test Co","role":"Smoke Bulk One","role_type":1,"status":3},
{"company_name":"Zz Smoke Test Co","role":"Smoke Bulk Two","role_type":4,"status":4,"focus_areas":["Smoke Alpha"]}]}'
call 201 POST "$API/bulk" "$BULK_BODY"
check "bulk created 2" equals "$(jint created)" 2
check "total is now $((BASELINE + 3))" equals "$(total_interviews)" "$((BASELINE + 3))"
list_smoke_ids "$WORK/ids"
check "found all 3 smoke-test interviews" equals "$(grep -c . "$WORK/ids")" 3

step "7. DELETE $API/{id} (restore the original state)"
list_smoke_ids "$WORK/ids"
cp "$WORK/ids" "$WORK/to_delete"
while read -r TARGET; do
  [ -n "$TARGET" ] || continue
  call 204 DELETE "$API/$TARGET"
  call 404 GET "$API/$TARGET"
  pass "deleted $TARGET and it now returns 404"
done <"$WORK/to_delete"
check "interview count is back to the baseline of $BASELINE" equals "$(total_interviews)" "$BASELINE"

printf '\n%sSMOKE TEST PASSED.%s Interviews are back to the original state.\n' "$GREEN" "$RESET"
echo "Note: the shared lookup rows (company '$MARKER', role names, 'Smoke ...' focus areas) stay, because the API cannot delete them."
