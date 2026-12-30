#!/usr/bin/env bash
set -u

OUT_DIR="${1:?Usage: capture_native_crash.sh <out_dir>}"
mkdir -p "$OUT_DIR/crash_reports"

PY_BIN="$(command -v python)"
echo "Using Python: $PY_BIN"

snapshot_reports() {
  local out_file="$1"
  : > "$out_file"
  for d in "$HOME/Library/Logs/DiagnosticReports" "/Library/Logs/DiagnosticReports"; do
    if [ -d "$d" ]; then
      find "$d" -maxdepth 2 \( -name "*.ips" -o -name "*.crash" \) 2>/dev/null | sort >> "$out_file"
    fi
  done
}

harvest_new_reports() {
  local before="$1"
  local after="$2"
  local tag="$3"
  comm -13 "$before" "$after" | while IFS= read -r f; do
    [ -f "$f" ] || continue
    local base
    base="$(basename "$f")"
    cp -f "$f" "$OUT_DIR/crash_reports/${tag}__${base}" || true
    echo "Captured crash report: ${tag}__${base}"
  done
}

run_with_timeout() {
  local secs="$1"
  local logfile="$2"
  shift 2
  "$PY_BIN" - "$@" <<'PYEOF' > "$logfile" 2>&1
import subprocess, sys
secs = int(sys.argv[1])
cmd = sys.argv[2:]
try:
    p = subprocess.run(cmd, timeout=secs)
    sys.exit(p.returncode)
except subprocess.TimeoutExpired:
    print(f"\n[capture_native_crash] TIMEOUT after {secs}s", flush=True)
    sys.exit(124)
PYEOF
}

# 1. Normal crash + .ips harvest
snapshot_reports "$OUT_DIR/ips_before_1.txt"
"$PY_BIN" -X faulthandler -u -m unittest tests.test_glide_shell_integration -v > "$OUT_DIR/normal_crash.log" 2>&1
RC1=$?
echo "Capture 1 (normal) exit code: $RC1"
sleep 3
snapshot_reports "$OUT_DIR/ips_after_1.txt"
harvest_new_reports "$OUT_DIR/ips_before_1.txt" "$OUT_DIR/ips_after_1.txt" "normal"

# 2. NSZombieEnabled + MallocScribble
snapshot_reports "$OUT_DIR/ips_before_2.txt"
NSZombieEnabled=YES NSDebugEnabled=YES MallocScribble=1 OBJC_DEBUG_MISSING_POOLS=YES \
  run_with_timeout 60 "$OUT_DIR/nszombie_run.log" \
  "$PY_BIN" -X faulthandler -u -m unittest tests.test_glide_shell_integration -v
RC2=$?
echo "Capture 2 (NSZombie) exit code: $RC2"
sleep 3
snapshot_reports "$OUT_DIR/ips_after_2.txt"
harvest_new_reports "$OUT_DIR/ips_before_2.txt" "$OUT_DIR/ips_after_2.txt" "nszombie"

# 3. LLDB batch capture
if command -v lldb >/dev/null 2>&1; then
  run_with_timeout 60 "$OUT_DIR/lldb_backtrace.log" \
    lldb --batch \
    -o "run" \
    -o "thread list" \
    -o "bt all" \
    -o "frame info" \
    -o "register read" \
    -o "disassemble --pc --count 16" \
    -- "$PY_BIN" -X faulthandler -u -m unittest tests.test_glide_shell_integration -v
  RC3=$?
  echo "Capture 3 (lldb) exit code: $RC3"
else
  echo "lldb not found" > "$OUT_DIR/lldb_backtrace.log"
fi

# 4. Parse captured .ips files into readable summary
"$PY_BIN" - "$OUT_DIR" <<'PYEOF'
import json, pathlib, sys

out_dir = pathlib.Path(sys.argv[1])
summary_lines = []
for p in sorted((out_dir / "crash_reports").glob("*.ips")):
    summary_lines.append(f"=== {p.name} ===")
    raw = p.read_text(encoding="utf-8", errors="replace")
    lines = raw.splitlines()
    # macOS .ips v2 has header JSON on line 1, payload JSON on line 2+
    payload = None
    for candidate in ("\n".join(lines[1:]), raw):
        try:
            payload = json.loads(candidate)
            break
        except Exception:
            pass
    if not isinstance(payload, dict):
        summary_lines.append("Could not parse IPS JSON")
        continue
    summary_lines.append(f"exception: {payload.get('exception')}")
    summary_lines.append(f"termination: {payload.get('termination')}")
    summary_lines.append(f"asi: {payload.get('asi')}")
    ft = payload.get("faultingThread", 0)
    threads = payload.get("threads", [])
    images = payload.get("usedImages", [])
    if 0 <= ft < len(threads):
        th = threads[ft]
        summary_lines.append(f"faultingThread={ft} name={th.get('name')} queue={th.get('queue')}")
        for idx, fr in enumerate(th.get("frames", [])[:40]):
            img_idx = fr.get("imageIndex")
            img_name = images[img_idx].get("name") if isinstance(img_idx, int) and 0 <= img_idx < len(images) else f"img#{img_idx}"
            sym = fr.get("symbol", "<unknown>")
            off = fr.get("symbolLocation", fr.get("imageOffset", "?"))
            summary_lines.append(f"  #{idx:02d} {img_name}: {sym} + {off}")

out_file = out_dir / "parsed_crash_summary.txt"
out_file.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
print(out_file.read_text(encoding="utf-8"))
PYEOF
