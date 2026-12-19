#!/usr/bin/env bash
# Prove every available port produces the same report as the Python reference on the shared vectors.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$HERE/../.."
VEC="$ROOT/spec/conformance-vectors.txt"
JSON="$ROOT/spec/conformance-vectors.json"
PORTS="$ROOT/ports"
fail=0

echo "== regenerating spec + vectors from the Python reference =="
python3 "$ROOT/tools/export_spec.py" || echo "  (export needs numpy/fpylll; using existing vectors)"

run () { echo "== $1 =="; shift; if "$@"; then :; else fail=1; fi; }

command -v node  >/dev/null && run "node"  bash -c "node '$PORTS/node/run.js' '$JSON'"               || echo "   (node not installed)"
command -v php   >/dev/null && run "php"   bash -c "php '$PORTS/php/sf_smartcanary.php' '$VEC'"         || echo "   (php not installed)"
command -v ruby  >/dev/null && run "ruby"  bash -c "ruby '$PORTS/ruby/sf_smartcanary.rb' '$VEC'"        || echo "   (ruby not installed)"
command -v go    >/dev/null && run "go"    bash -c "cd '$PORTS/go' && go run sf_smartcanary.go '$VEC'"  || echo "   (go not installed)"
command -v cc    >/dev/null && run "c"     bash -c "cc -O2 -w -o '$PORTS/c/lc' '$PORTS/c/sf_smartcanary.c' -lm && '$PORTS/c/lc' '$VEC'" || echo "   (cc not installed)"
command -v c++   >/dev/null && run "cpp"   bash -c "c++ -O2 -std=c++17 -o '$PORTS/cpp/lc' '$PORTS/cpp/sf_smartcanary.cpp' && '$PORTS/cpp/lc' '$VEC'" || echo "   (c++ not installed)"
command -v rustc >/dev/null && run "rust"  bash -c "rustc -O '$PORTS/rust/src/main.rs' -o '$PORTS/rust/lc' && '$PORTS/rust/lc' '$VEC'" || echo "   (rustc not installed)"
command -v javac >/dev/null && run "java"  bash -c "cd '$PORTS/java' && javac SmartCanary.java && java SmartCanary '$VEC'" || echo "   (java not installed)"

rm -f "$PORTS/c/lc" "$PORTS/cpp/lc" "$PORTS/rust/lc" "$PORTS/java/"*.class 2>/dev/null
echo
[ $fail -eq 0 ] && echo "ALL AVAILABLE PORTS CONFORMANT" || { echo "SOME PORTS MISMATCHED"; exit 1; }
