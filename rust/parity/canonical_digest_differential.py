#!/usr/bin/env python3
"""Compare Python's canonical JSON SHA-256 fixtures with the Rust CLI."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
args = parser.parse_args()
root = args.root.resolve()
binary = root / "rust" / "target" / "debug" / "remetheon"
fixture = root / "rust" / "crates" / "remetheon" / "tests" / "canonical_digest_vectors.json"
if not binary.is_file():
    sys.exit(f"Rust CLI not built: {binary} (run cargo build --bin remetheon in rust/)")
try:
    vectors = json.loads(fixture.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as exc:
    sys.exit(f"Cannot load digest vectors {fixture}: {exc}")

for i, vector in enumerate(vectors):
    canonical = json.dumps(vector["value"], sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False)
    expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if expected != vector["sha256"]:
        raise SystemExit(f"Python fixture {i} hash mismatch: expected {vector['sha256']}, computed {expected}")
    proc = subprocess.run([str(binary), "digest", canonical], text=True,
                          capture_output=True, check=False)
    if proc.returncode or proc.stdout.strip() != expected:
        raise SystemExit(f"Rust digest mismatch for vector {i}: "
                         f"exit={proc.returncode}, stdout={proc.stdout.strip()!r}, "
                         f"stderr={proc.stderr.strip()!r}")
invalid_inputs = ["NaN", "Infinity", "-Infinity", '{"x":NaN}', "not-json"]
for raw in invalid_inputs:
    proc = subprocess.run([str(binary), "digest", raw], text=True,
                          capture_output=True, check=False)
    if proc.returncode == 0:
        raise SystemExit(f"Rust accepted invalid JSON digest input: {raw!r}")

print(f"Cross-language canonical digest vectors matched: {len(vectors)}; invalid inputs rejected: {len(invalid_inputs)}")
