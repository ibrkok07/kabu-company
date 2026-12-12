#!/bin/bash
# 計画の指紋を残す
cd "$(dirname "$0")"; { date -u +%Y-%m-%dT%H:%M:%S+00:00; sha256sum defs.py out/plan_fixed.txt select_added.py out/codes_added700.txt out/fetch_order.txt ../kairi_2026-12-10/defs.py parse_kabutan.py; } > out/freeze.txt; cat out/freeze.txt
