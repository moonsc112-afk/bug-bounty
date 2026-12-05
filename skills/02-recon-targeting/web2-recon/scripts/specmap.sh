#!/usr/bin/env bash
# specmap.sh - map a host's API spec surface in one shot.
# Probes common Swagger/OpenAPI locations, then dumps routes, schemas and
# risky fields into a report ready for hunt-spa-api / hunt-api-misconfig.
#
# usage:
#   specmap.sh <host>                 e.g. app.target.com
#   specmap.sh <https://url/spec>     direct spec URL (json or yaml)
# options:
#   -o DIR     output directory (default E:/audit/_tools/specmap/<host>)
#   -q         quiet (only the summary line)
#   --list     print the probe path list and exit
#
# Read-only, GET only. Only run against in-scope assets.
set -u

VER="1.1.0"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CONC=10

PATHS=(
  /swagger /swagger/ /swagger/index.html /swagger-ui /swagger-ui/ /swagger-ui.html
  /swagger/swagger.json /swagger/v1/swagger.json /swagger/v2/swagger.json /swagger/v3/swagger.json
  /swagger/docs/v1 /swagger-resources /swagger-resources/configuration/ui
  /api/swagger /api/swagger.json /api/swagger/v1/swagger.json
  /api/openapi /api/openapi.json /api/v1/swagger.json /api/v2/swagger.json
  /api-docs /api-docs/ /api-docs/swagger.json /api/v1/docs /api/v2/docs
  /openapi /openapi.json /openapi.yaml /openapi.yml /openapi/v1.json /openapi/v3.json
  /.well-known/openapi.json
  /v2/api-docs /v3/api-docs /v3/api-docs.yaml /v3/api-docs/swagger-config
  /docs /docs/ /redoc /redoc/ /redoc.html /rapidoc /elements
  /graphql /graphiql /playground /voyager /graphql/console
  /actuator /actuator/mappings /actuator/openapi
  /nswag /nswag/index.html /swagger-initializer.js
  /internal/swagger /admin/swagger /management/swagger
  /api/docs /api/v1/openapi.json /api/v2/openapi.json
)

TARGET=""; OUTDIR=""; QUIET=0; LIST=0; TMO=10
while [ $# -gt 0 ]; do
  case "$1" in
    -o) OUTDIR="$2"; shift 2 ;;
    -q) QUIET=1; shift ;;
    --list) LIST=1; shift ;;
    *) TARGET="$1"; shift ;;
  esac
done

if [ "$LIST" = "1" ]; then printf '%s\n' "${PATHS[@]}"; exit 0; fi
if [ -z "$TARGET" ]; then
  echo "usage: specmap.sh <host|spec-url> [-o DIR] [-q] [--list]" >&2
  exit 64
fi

# ---- normalize target -------------------------------------------------------
DIRECT=0; SPEC_URL=""
case "$TARGET" in
  http*://*) URL="$TARGET" ;;
  *) URL="https://$TARGET" ;;
esac
case "$URL" in
  *.json|*.json\?*|*.yaml|*.yml|*.yaml\?*|*.yml\?*) DIRECT=1; SPEC_URL="$URL" ;;
esac
BASE="${URL%/}"
HOST=$(printf '%s' "$URL" | sed -E 's#^https?://##; s#[/?].*$##')
SAFE=$(printf '%s' "$HOST" | tr -c 'A-Za-z0-9._-' '_')
[ -z "$OUTDIR" ] && OUTDIR="E:/audit/_tools/specmap/$SAFE"

mkdir -p "$OUTDIR/raw" "$OUTDIR/work" || exit 1
TMP="$OUTDIR/work"
rm -f "$TMP"/b_* "$TMP/results.txt" 2>/dev/null

say() { [ "$QUIET" = "1" ] || echo "$@"; }

say "[*] specmap $VER target=$HOST direct_spec=$DIRECT out=$OUTDIR"

# ---- probe ----------------------------------------------------------------
probe() {
  local url="$1" idx="$2" body="$TMP/b_$2"
  local meta
  meta=$(curl -ksL --connect-timeout 5 --max-time "$TMO" -A "$UA" \
        -o "$body" -w '%{http_code}|%{content_type}|%{size_download}|%{url_effective}' \
        "$url" 2>/dev/null) || meta="000||0|$url"
  printf '%s|%s|%s\n' "$meta" "$2" "$url" >> "$TMP/results.txt"
}

if [ "$DIRECT" = "1" ]; then
  probe "$SPEC_URL" "direct"
else
  i=0
  for p in "${PATHS[@]}"; do
    i=$((i+1))
    probe "$BASE$p" "$i" &
    while [ "$(jobs -rp | wc -l)" -ge "$CONC" ]; do sleep 0.05; done
  done
  wait
fi

# ---- classify -------------------------------------------------------------
python3 - "$TMP" "$OUTDIR" "$HOST" "$BASE" <<'PY'
import json, os, re, sys

tmp, out, host, base = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
results = os.path.join(tmp, "results.txt")

def looks_spec(path):
    try:
        head = open(path, "rb").read(131072)
    except Exception:
        return None, b""
    low = head.lower().lstrip()
    if low[:1] == b"{" and (b'"openapi"' in low or b'"swagger"' in low):
        return "json", head
    if low.startswith(b"openapi:") or low.startswith(b"swagger:"):
        return "yaml", head
    return None, head

rows = []
if os.path.exists(results):
    for line in open(results, encoding="utf-8", errors="ignore"):
        parts = line.rstrip("\n").split("|")
        # meta|idx|url ; meta itself is code|ctype|size|eff
        if len(parts) < 6:
            continue
        code, ctype, size, eff = parts[0], parts[1], parts[2], parts[3]
        idx, url = parts[4], "|".join(parts[5:])
        rows.append((code, ctype, size, eff, url, idx))

specs, ui = [], []

# index -> file
files = {}
for f in os.listdir(tmp):
    m = re.match(r"b_(.+)$", f)
    if m:
        files[m.group(1)] = os.path.join(tmp, f)

for code, ctype, size, eff, url, idx in rows:
    f = files.get(str(idx))
    if not f or not os.path.exists(f):
        continue
    kind, head = looks_spec(f)
    if kind:
        specs.append((code, url, eff, kind, f, size))
    elif code == "200" and b"swagger-ui" in open(f, "rb").read(20000).lower():
        ui.append((url, eff, f))

# direct mode has idx "direct"; avoid double insert
f = files.get("direct")
if f and not any(s[1] == sys.argv[4] for s in specs):
    kind, head = looks_spec(f)
    if kind:
        specs.insert(0, ("200", sys.argv[4], sys.argv[4], kind, f, str(os.path.getsize(f))))

report = []
report.append("# specmap: %s\n" % host)
report.append("Base: `%s`\n" % base)
report.append("## Hasil probe\n")
report.append("| code | url | final | type |")
report.append("|---|---|---|---|")
for code, ctype, size, eff, url, idx in rows:
    if code not in ("404", "000"):
        report.append("| %s | `%s` | `%s` | %s |" % (code, url, eff, (ctype or "")[:40]))
if not specs and not [r for r in rows if r[0] not in ("404", "000")]:
    report.append("| - | tidak ada respons non-404 | - | - |")

if ui:
    report.append("\n## Swagger UI terdeteksi (spec belum tentu di path itu)\n")
    for url, eff, f in ui:
        vals = re.findall(r'(?:url|configUrl)\s*[:=]\s*["\']([^"\']+)["\']', open(f, "r", encoding="utf-8", errors="ignore").read(60000))
        report.append("- UI: `%s`" % url)
        for v in vals[:3]:
            report.append("  - spec ref: `%s`" % v)

def methods_of(item):
    return [m.upper() for m in ("get", "post", "put", "patch", "delete", "head", "options", "trace") if m in item]

if specs:
    specs.sort(key=lambda s: -int(s[5] or 0))
    code, url, eff, kind, f, size = specs[0]
    report.append("\n## Spec utama\n")
    report.append("- URL: `%s`" % url)
    report.append("- Final: `%s`" % eff)
    report.append("- Format: %s, %s bytes" % (kind, size))
    if len(specs) > 1:
        report.append("- Spec lain: " + ", ".join("`%s`" % s[1] for s in specs[1:4]))
    if kind == "json":
        try:
            d = json.load(open(f, encoding="utf-8", errors="ignore"))
        except Exception as e:
            report.append("\n- Gagal parse JSON: %s" % e)
        else:
            info = d.get("info", {})
            tit = info.get("title") or "-"
            v = info.get("version") or "-"
            oas = d.get("openapi") or d.get("swagger") or "-"
            srv = ""
            if d.get("servers"):
                srv = d["servers"][0].get("url", "")
            srv = srv or d.get("basePath", "") or ""
            report.append("- Title: %s, version %s, spec %s" % (tit, v, oas))
            if srv:
                report.append("- Server/base: `%s`" % srv)
            paths = d.get("paths", {}) or {}
            ops = [(p, m.upper()) for p, item in paths.items() if isinstance(item, dict) for m in methods_of(item)]
            report.append("- Path: %d, operasi: %d" % (len(paths), len(ops)))
            KW = [("admin", 6), ("internal", 5), ("debug", 4), ("legacy", 4),
                  ("secret", 4), ("token", 4), ("apikey", 4), ("api-key", 4),
                  ("permission", 3), ("role", 3), ("tenant", 3), ("owner", 3),
                  ("billing", 3), ("payment", 3), ("refund", 3), ("invoice", 3),
                  ("export", 2), ("webhook", 2), ("upload", 2), ("test", 2),
                  ("beta", 2), ("staging", 2), ("/v0/", 2), ("/v1/", 1), ("user", 1)]
            def score(path):
                low = path.lower()
                return sum(w for k, w in KW if k in low)
            risky = [(p, m) for p, m in ops if score(p) > 0]
            risky.sort(key=lambda x: (-score(x[0]), x[0], x[1]))
            if risky:
                report.append("\n### Route bernilai tinggi (skor kata kunci, maks 40)\n")
                report.append("| method | path |")
                report.append("|---|---|")
                for p, m in risky[:40]:
                    report.append("| %s | `%s` |" % (m, p))
            with open(os.path.join(out, "endpoints.txt"), "w", encoding="utf-8") as fh:
                for p, m in sorted(ops):
                    fh.write("%s %s\n" % (m, p))
            schemas = (d.get("components", {}) or {}).get("schemas") or d.get("definitions") or {}
            fld = re.compile(r"(is_?admin|admin|role|permission|tenant|owner|account_?id|password|secret|token|api_?key|verified|active|status|scope)", re.I)
            hits = []
            for name, sch in schemas.items():
                props = list((sch or {}).get("properties", {}).keys())
                hit = [p for p in props if fld.search(p)]
                if hit:
                    hits.append((name, hit))
            if hits:
                report.append("\n### Field sensitif di schema (kandidat mass assignment)\n")
                report.append("| schema | field |")
                report.append("|---|---|")
                for name, hit in hits[:30]:
                    report.append("| %s | %s |" % (name, ", ".join("`%s`" % h for h in hit[:8])))
                with open(os.path.join(out, "schemas.txt"), "w", encoding="utf-8") as fh:
                    for name, hit in hits:
                        fh.write("%s: %s\n" % (name, ", ".join(hit)))
            sec = (d.get("components", {}) or {}).get("securitySchemes") or d.get("securityDefinitions") or {}
            if sec:
                report.append("\n### Skema auth\n")
                for k, v in sec.items():
                    report.append("- `%s`: %s %s" % (k, v.get("type", ""), v.get("in", "") or v.get("scheme", "")))
    else:
        report.append("\n- Spec YAML disimpan mentah, belum diparse. Buka manual atau konversi ke JSON.")
        with open(os.path.join(out, "spec.yaml"), "wb") as fh:
            fh.write(open(f, "rb").read())

    # save raw spec
    ext = "json" if kind == "json" else "yaml"
    with open(os.path.join(out, "spec." + ext), "wb") as fh:
        fh.write(open(f, "rb").read())
else:
    report.append("\n## Tidak ada spec terbuka\n")
    nz = [r for r in rows if r[0] not in ("404", "000")]
    if nz:
        report.append("Path yang menjawab (bukan 404), cek manual, bisa jadi spec ter-gate atau UI:\n")
        for code, ctype, size, eff, url, idx in nz[:20]:
            report.append("- %s `%s` (%s)" % (code, url, (ctype or "")[:30]))
    else:
        report.append("Semua probe 404. Coba host lain, /api prefix lain, atau ambil spec dari bundle JS (hunt-spa-api).")

open(os.path.join(out, "report.md"), "w", encoding="utf-8").write("\n".join(report) + "\n")
print("SPEC_COUNT=%d" % len(specs))
print("SPEC_URL=%s" % (specs[0][1] if specs else ""))
print("REPORT=%s" % os.path.join(out, "report.md"))
PY

RC=$?
if [ "$RC" != "0" ]; then echo "[!] analisis gagal (rc=$RC)" >&2; exit $RC; fi
say "[+] selesai: $OUTDIR/report.md"
exit 0
