#!/usr/bin/env bash
# Local .NET deserialization lab under Mono. Demonstrates that BinaryFormatter
# invokes [OnDeserialized] before Deserialize returns. Local files only.
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v mcs >/dev/null || ! command -v mono >/dev/null; then
  echo "[!] mono and mcs are required: apt-get install -y mono-complete"
  exit 2
fi

echo "[*] compiling"
mcs -out:Make.exe Make.cs Payload.cs
mcs -out:Vuln.exe Vuln.cs Payload.cs

rm -f payload.bin marker.txt
echo "[*] serializing callback payload"
mono Make.exe payload.bin

printf '    header '
od -An -tx1 -N8 payload.bin | tr -d ' \n'
printf '\n'

echo "[*] deserializing"
mono Vuln.exe payload.bin
sleep 1
if [ -f marker.txt ]; then
  echo "[ok] marker: $(cat marker.txt)"
else
  echo "[fail] marker not created"
  exit 1
fi
