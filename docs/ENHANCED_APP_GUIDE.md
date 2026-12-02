# Phase 3 upgraded dashboard - group review notes

This update builds on the same Phase 2 PostgreSQL schema and keeps the original application pages.

## New interface features

- Overview: a six-step manufacturing routing diagram based on the course handout. Click a station to inspect one *representative* machine instance. The path is illustrative and is not live wafer flow or a measured Sankey.
- Overview: a phase-distribution ring chart using the selected run's logged machine states. Values are summed machine-minutes, not the duration of a single machine.
- Activity analysis: machine utilization comparison, color-coded busy / idle / down bars, and a timestamp-based phase strip for each machine. Click the bar or Inspect to see its timeline.
- Transducer metrics: separate trend charts for throughput and turnaround, with filters for run, sensor and metric type. They deliberately have separate axes.
- Database schema: a selected entity relationship sketch and a table of every actual foreign key obtained from PostgreSQL information_schema.
- All new charts use SVG or HTML/CSS and run locally with no CDN or charting service.

## Database endpoints added

- `GET /api/insights?run_id=1` - per-machine summed activity durations, reference timing summary.
- `GET /api/analytics/phase-intervals/e1?run_id=1` - machine state intervals through the run horizon.
- `GET /api/metrics/trends?run_id=1&transducer_id=trl1` - sample metric observations in time order.
- `GET /api/schema/relationships` - foreign key definitions from PostgreSQL.

## Local verification steps

1. Stop the old uvicorn process with Control+C in the terminal where it is running.
2. Back up your existing application folder before replacing any files.
3. Extract the enhanced ZIP. It includes your existing database SQL files and all the revised app code.
4. From the new folder, activate your virtual environment or create a new one; install the requirements.
5. Copy `.env.example` to `.env` and confirm `DATABASE_URL` points to your existing cse412_phase2 database.
6. Start: `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`.
7. Open `http://127.0.0.1:8000`, refresh the page, and test the Overview, Activity, Metrics and Schema pages.
8. For a database smoke check, open `http://127.0.0.1:8000/api/insights?run_id=1` in a separate browser tab.
9. Check browser developer console and uvicorn terminal output if any page fails.
10. Generate the real database dump from the machine hosting the actual PostgreSQL instance.

## Before recording the demo

Confirm that the app shows 12 machines, 6 segments, and 6 transducers; that machine e1 returns step 3 = 55 and step 6 = 10 reference minutes; and that the chart totals match the SQL-backed API responses. Capture new screenshots for the user manual. This package does not include a verified database dump, screen recording, YouTube URL or GitHub URL.

## Accuracy and limitations

The course model's factory routing diagram is conceptual. It is not a Sankey measurement, and ribbon width has no quantitative meaning. The Phase 2 event histories and metric values are synthetic. High busy percentage alone does not establish a production bottleneck. The optional LLM feature is intent classification, not unrestricted text-to-SQL.
