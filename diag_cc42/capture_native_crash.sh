#!/usr/bin/env bash
set -u

OUT_DIR="${1:?Usage: capture_native_crash.sh <out_dir>}"
mkdir -p "$OUT_DIR/crash_reports"

PY_BIN="$(command -v python)"
echo "Using Python: $PY_BIN"

export PYTHONPATH="src"
export PYTHONWARNINGS="error::ResourceWarning"
export CHESS_AND_CHAINS_REQUIRE_DISPLAY="1"
export PYTHONFAULTHANDLER="1"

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
  "$PY_BIN" - "$secs" "$@" <<'PYEOF' > "$logfile" 2>&1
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

# 1. NSZombieEnabled + MallocScribble (up to 3 attempts, stop on crash)
for attempt in 1 2 3; do
  snapshot_reports "$OUT_DIR/ips_before_nsz_${attempt}.txt"
  NSZombieEnabled=YES NSDebugEnabled=YES MallocScribble=1 OBJC_DEBUG_MISSING_POOLS=YES \
    run_with_timeout 200 "$OUT_DIR/nszombie_run_attempt${attempt}.log" \
    "$PY_BIN" scripts/ci_tests.py gui --group shell
  RC_NSZ=$?
  echo "NSZombie attempt ${attempt} exit code: $RC_NSZ"
  cp -f "$OUT_DIR/nszombie_run_attempt${attempt}.log" "$OUT_DIR/nszombie_run.log" || true
  if [ "$RC_NSZ" -ne 0 ] && [ "$RC_NSZ" -ne 124 ]; then
    sleep 3
    snapshot_reports "$OUT_DIR/ips_after_nsz_${attempt}.txt"
    harvest_new_reports "$OUT_DIR/ips_before_nsz_${attempt}.txt" "$OUT_DIR/ips_after_nsz_${attempt}.txt" "nszombie_a${attempt}"
    break
  fi
done

# 2. LLDB batch capture (up to 3 attempts, stop on crash)
if command -v lldb >/dev/null 2>&1; then
  for attempt in 1 2 3; do
    run_with_timeout 200 "$OUT_DIR/lldb_backtrace_attempt${attempt}.log" \
      lldb --batch \
      -o "run" \
      -o "thread list" \
      -o "bt all" \
      -o "frame info" \
      -o "register read" \
      -o "disassemble --pc --count 16" \
      -- "$PY_BIN" scripts/ci_tests.py gui --group shell
    RC_LLDB=$?
    echo "LLDB attempt ${attempt} exit code: $RC_LLDB"
    cp -f "$OUT_DIR/lldb_backtrace_attempt${attempt}.log" "$OUT_DIR/lldb_backtrace.log" || true
    if grep -qE "EXC_BAD_ACCESS|SIGSEGV|stop reason = signal|Segmentation fault" "$OUT_DIR/lldb_backtrace.log" 2>/dev/null; then
      echo "LLDB captured crash on attempt ${attempt}"
      break
    fi
  done
else
  echo "lldb not found" > "$OUT_DIR/lldb_backtrace.log"
fi

# 3. Parse all captured .ips files from native_crash and ab_matrix/cold_first
"$PY_BIN" - "$OUT_DIR" <<'PYEOF'
import json, pathlib, sys

out_dir = pathlib.Path(sys.argv[1])
diag_root = out_dir.parent
ips_files = sorted(diag_root.rglob("*.ips"))
summary_lines = [f"Found {len(ips_files)} .ips files"]
for p in ips_files:
    summary_lines.append(f"\n=== {p.relative_to(diag_root)} ===")
    raw = p.read_text(encoding="utf-8", errors="replace")
    lines = raw.splitlines()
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
