# User Manual — AAN Manufacturing Explorer

**Version 1.0 | CSE 412 Group 44 AAN**

## 1. Starting the application
Open Terminal in the extracted Phase 3 project folder. Activate the Python environment and start the backend:

```
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 in your browser. Check that the status badge in the top-right shows `cse412_phase2 connected`.

**Screenshot A:** [INSERT a real screenshot showing the Overview page and connected status]

## 2. Overview
The Overview page shows totals for machines, segments, transducers and available runs. Read the data provenance labels before interpreting results.

## 3. Machine Explorer
Choose **Machine explorer** in the left navigation. Type `e1` in the search box and click the machine name. The detail panel displays loading, unloading, transport and setup values plus the configured processing steps.

**Screenshot B:** [INSERT a real screenshot showing e1 with processing steps 3 and 6]

## 4. Activity Analysis
Select **Activity analysis**, choose the simulation run and review busy, idle and down durations. The chart compares busy time across machines. Click **View events** to inspect one machine's event sequence. Use **Export CSV** to save the results.

**Screenshot C:** [INSERT a real screenshot showing the bar chart and machine activity table]

## 5. Transducer Metrics
Select **Transducer metrics**. Choose a run and optionally a transducer, then click **Show metrics**. The table lists event time, part type, metric type and value. The current Phase 2 seeded run is synthetic.

**Screenshot D:** [INSERT a real screenshot with transducer observations]

## 6. Ask the Database
Select **Ask the database**. Try `Show e1 processing time` or `Which machines were down longest?`. Click a suggested question or type your own. The app shows the answer and provides a dropdown with the underlying returned data. Without an external API key, built-in question routing is used.

**Screenshot E:** [INSERT a real screenshot showing a question and returned answer]

## 7. Database Schema
Select **Database schema**. Choose a table from the dropdown to inspect its fields and data types. The full primary/foreign key definitions are in `db/01_schema.sql`.

**Screenshot F:** [INSERT a real screenshot showing the machine_state_log table columns]

## 8. Troubleshooting
- **Database offline:** Ensure PostgreSQL is running, `cse412_phase2` exists and `.env` has the correct `DATABASE_URL`.
- **No simulation results:** Confirm `simulation_run` and `machine_state_log` contain data.
- **Port 8000 in use:** Stop the conflicting process or use `--port 8001`, then browse to that port.
- **Question not recognized:** Use one of the suggested question templates.
- **Do not re-run `db/01_schema.sql` on your populated database:** its first command drops the existing schema.

## 9. Segments
Select **Segments** to browse all segment records and their queue-step fields. Click a segment to inspect its configuration. Missing queue durations are unspecified, not measured zeroes.

**Screenshot G:** [INSERT a real screenshot showing a segment detail view]
