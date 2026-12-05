#!/usr/bin/env bash
# tool_name_check.sh <tool> [tool ...]
# For each name: is it installed here, and does kali.org serve a tool page for
# that slug (HTTP status). A 404 is a packaging signal, not proof the tool is
# absent: check the distro package name first (httpx -> httpx-toolkit,
# exiftool -> libimage-exiftool-perl). Pair this with the tool's own --help
# before calling a flag wrong.
set -u
for t in "$@"; do
  if command -v "$t" >/dev/null 2>&1; then loc=local; else loc=-; fi
  code=$(curl -s -o /dev/null -m 12 -w '%{http_code}' "https://www.kali.org/tools/$t/")
  printf '%-22s %-6s %s\n' "$t" "$loc" "$code"
done
