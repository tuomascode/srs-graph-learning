#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SRC_DIR/.." && pwd)"

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
RESET='\033[0m'

py_exit=0
js_exit=0

echo ""
echo -e "${BOLD}${CYAN}══════════════════════════════════════════${RESET}"
echo -e "${BOLD}${CYAN}  CI — Tests + Coverage                   ${RESET}"
echo -e "${BOLD}${CYAN}══════════════════════════════════════════${RESET}"

# ── Python (graph-app) ─────────────────────────────────────────────────────
echo ""
echo -e "${BOLD}▶ graph-app (Python / pytest-cov)${RESET}"
echo -e "${CYAN}──────────────────────────────────────────${RESET}"

py_output=$(cd "$REPO_ROOT" && uv run pytest --cov=graph_app --cov-report=term-missing 2>&1) || py_exit=$?
echo "$py_output"

py_passed=$(echo "$py_output" | grep -oP '\d+ passed' | head -1 || true)
py_failed=$(echo "$py_output" | grep -oP '\d+ failed' | head -1 || true)
py_coverage=$(echo "$py_output" | grep 'TOTAL' | awk '{print $NF}' || true)

# Callback layer has its own floor so a drop there can't hide behind the
# well-covered data layer in the package total (tech-debt Phase 4, step 6).
CALLBACKS_MIN_COVERAGE=90
cb_output=$(cd "$REPO_ROOT" && uv run coverage report --include='*/graph_app/callbacks/*' --fail-under="$CALLBACKS_MIN_COVERAGE" 2>&1) || py_exit=$(( py_exit | 2 ))
cb_coverage=$(echo "$cb_output" | grep 'TOTAL' | awk '{print $NF}' || true)
if echo "$cb_output" | grep -q 'fail-under'; then
  echo -e "${RED}graph-app callbacks coverage ${cb_coverage:-?} is below ${CALLBACKS_MIN_COVERAGE}%${RESET}"
fi

# ── JavaScript (flash-card-app / Vitest) ───────────────────────────────────
echo ""
echo -e "${BOLD}▶ flash-card-app (JS/React / Vitest + v8)${RESET}"
echo -e "${CYAN}──────────────────────────────────────────${RESET}"

js_output=$(cd "$SRC_DIR/flash-card-app" && npm run coverage 2>&1) || js_exit=$?
echo "$js_output"

js_passed=$(echo "$js_output" | grep -oP '(?<=Tests\s{2})\d+ passed' | head -1 || true)
js_failed=$(echo "$js_output" | grep -oP '(?<=Tests\s{2})\d+ failed' | head -1 || true)
js_coverage=$(echo "$js_output" | grep 'All files' | awk -F'|' '{gsub(/ /,"",$2); print $2"%"}' || true)

# ── Summary ────────────────────────────────────────────────────────────────
echo ""
echo -e "${BOLD}${CYAN}══════════════════════════════════════════${RESET}"
echo -e "${BOLD}  Summary${RESET}"
echo -e "${CYAN}══════════════════════════════════════════${RESET}"

if [[ $py_exit -eq 0 ]]; then
  py_label="${GREEN}PASS${RESET}"
else
  py_label="${RED}FAIL${RESET}"
fi

if [[ $js_exit -eq 0 ]]; then
  js_label="${GREEN}PASS${RESET}"
else
  js_label="${RED}FAIL${RESET}"
fi

echo ""
printf "  %-30s %s\n" "graph-app (Python)" "$(echo -e "$py_label")  tests: ${py_passed:-?}${py_failed:+, ${RED}${py_failed}${RESET}}  coverage: ${py_coverage:-n/a} (callbacks ${cb_coverage:-n/a}, min ${CALLBACKS_MIN_COVERAGE}%)"
printf "  %-30s %s\n" "flash-card-app (JS/React)" "$(echo -e "$js_label")  tests: ${js_passed:-?}${js_failed:+, ${RED}${js_failed}${RESET}}  coverage: ${js_coverage:-n/a}"
echo ""

overall_exit=$(( py_exit | js_exit ))
if [[ $overall_exit -eq 0 ]]; then
  echo -e "  ${BOLD}${GREEN}All suites passed.${RESET}"
else
  echo -e "  ${BOLD}${RED}One or more suites failed.${RESET}"
fi
echo ""

exit $overall_exit
