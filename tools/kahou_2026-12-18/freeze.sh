#!/bin/bash
cd "$(dirname "$0")"; { date -u +%Y-%m-%dT%H:%M:%S+00:00; sha256sum defs.py out/plan_fixed.txt ../kairi_2026-12-10/defs.py; } > out/${1:-freeze}.txt; cat out/${1:-freeze}.txt
