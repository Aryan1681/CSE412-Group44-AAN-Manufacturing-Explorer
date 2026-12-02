#!/usr/bin/env bash
set -euo pipefail
# Run this on the Mac with the real Phase 2 PostgreSQL database.
mkdir -p db/dumps
pg_dump -Fc -d cse412_phase2 -n aan_phase2 -f db/dumps/cse412_group44_aan_phase3.dump
pg_restore --list db/dumps/cse412_group44_aan_phase3.dump | head -20
printf '\nSaved a real database dump at db/dumps/cse412_group44_aan_phase3.dump\n'
