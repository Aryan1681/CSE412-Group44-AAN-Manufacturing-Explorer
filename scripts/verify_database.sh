#!/usr/bin/env bash
set -euo pipefail
psql -v ON_ERROR_STOP=1 -P pager=off -d cse412_phase2 <<'SQL'
SELECT current_database() AS database;
SELECT count(*) AS table_count FROM information_schema.tables WHERE table_schema='aan_phase2';
SELECT (SELECT count(*) FROM aan_phase2.machine) AS machines,
       (SELECT count(*) FROM aan_phase2.segment) AS segments,
       (SELECT count(*) FROM aan_phase2.transducer) AS transducers;
SELECT run_id,run_name,duration_minutes,data_origin FROM aan_phase2.simulation_run ORDER BY run_id;
SQL
