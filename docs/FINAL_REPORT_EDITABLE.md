# CSE 412 — Final Report (Phase 3)
## DEVS Manufacturing Pipeline Idle-Time & Bottleneck Agent
**Group 44 — AAN**  
**Members:** Aryan Raval, Aljon Malabanan, Nigel Tang

## 1. Application overview
For our final phase, we developed AAN Manufacturing Explorer, a browser-based interface built around the relational database we created in Phase 2. The application connects to the `cse412_phase2` PostgreSQL database and uses its `aan_phase2` schema. The goal is to make semiconductor simulation configuration and sample activity results easier to explore without manually writing every SQL query.

The source workbook contains definitions for 12 machines, six segments, and six transducers. The course handout supplies reference timing values. The available Phase 2 state histories and transducer readings are **synthetic demonstration records**, not actual simulator experiment outcomes. The application labels this distinction.

## 2. Interface and implemented functionality
The application includes an Overview with database record counts and run provenance; Machine Explorer with timing parameters and step-specific values; Activity Analysis with machine busy, idle and down durations, chart visualization, event history and CSV export; Transducer Metrics with run and transducer filtering; Ask the Database with built-in question routing to predefined parameterized SQL queries; and a Database Schema browser.

The optional external language-model classifier can route user questions to the same safe tools if an API key is configured. **Verified built-in rule-based routing only** (`OPENAI_API_KEY` left unset; local fallback routing tested across all allowed intents without external credentials). This phase does not implement unrestricted language-model-generated SQL or every optional tool proposed in Phase 1.

## 3. Connection to Phase 1 and Phase 2
Our Phase 1 proposal described a DEVS-based manufacturing analysis agent for machine configuration, idle/down time, throughput and bottleneck questions. Our Phase 2 report translated that design into 13 PostgreSQL tables with primary and foreign keys. Phase 3 uses those same tables directly. Machine details join `machine` and `machine_timing_param`; activity calculations use `simulation_run` and `machine_state_log`; metric views use `transducer_state_log` and `transducer`; and the schema browser reads PostgreSQL column metadata.

The activity query uses `LEAD()` to determine phase durations from consecutive state changes, using the run duration as the endpoint for the final recorded phase. Busy includes loading, processing, unloading, and transporting; idle and down phases are reported separately. High utilization alone does not establish an actual bottleneck.

## 4. Architecture and testing
**Frontend:** responsive HTML, CSS, JavaScript. **Backend:** Python FastAPI. **Database:** PostgreSQL 14 (`cse412_phase2`, `aan_phase2`). The backend uses parameterized SQL for inputs and only supports predefined read-oriented analysis tools. Logged questions are saved in `query_log` when database permissions permit. There is no destructive database-editing UI.

**Real local verification:** Verified the live FastAPI server against PostgreSQL (`cse412_phase2`, `aan_phase2` restored from `db/dumps/cse412_group44_aan_phase3.dump`), confirming `12` machines, `6` segments, `6` transducers, `1` synthetic 600-minute run, and `11` foreign keys. Verified all seven navigation views (`Overview`, `Machine explorer`, `Segments`, `Activity analysis`, `Transducer metrics`, `Ask the database`, and `Database schema`), `db/03_demo_queries.sql`, `/api/analytics/verify?run_id=1` (`320.0` busy min / `53.3%`, `250.0` idle min, `30.0` down min per machine; `all_valid = True` across all 12 machines), transducer filters (`48` total observations; `trl1` = `8` records: `4` Throughput = `2.7`, `4` Turnaround = `228`), CSV export, and 8 live `/api/ask` prompts (`query_log` persistence verified). Fixed Q&A edge cases (English article `"a"` false match, `Coo1`–`Coo6` case normalization, metric-type filtering, and 12-machine tie reporting) plus Turnaround sparkline gradient isolation and Run dropdown auto-refresh. Ran `python -m unittest discover -s tests -v` (**10/10 passing**) and `python -m compileall -q app`.

## 5. Video demonstration
**YouTube demo (approximately five minutes):** https://youtu.be/ogvVNQ3d7rc

The video demonstrates database connection, the machine explorer, machine activity calculations and charts, transducer metrics, sample question-answering, and the relational schema.

## 6. Submitted code and database
**GitHub repository:** https://github.com/Aryan1681/CSE412-Group44-AAN-Manufacturing-Explorer

**Database backup:** `db/dumps/cse412_group44_aan_phase3.dump` (exported via `pg_dump` from the Phase 2 PostgreSQL database; verified with `pg_restore --list` and restored cleanly into a test PostgreSQL 18 `cse412_phase2` instance with all 13 tables and expected row counts).

Other files include `README.md`, `requirements.txt`, backend/frontend source code, `docs/User_Manual.docx`, and the original Phase 2 SQL scripts under `db/`. The user manual includes actual screenshots from the completed application.

## 7. Individual contributions
**Aryan Raval:** Built the initial Phase 3 FastAPI backend, frontend + upgraded visual dashboard (`enhance.js`), Phase 2 SQL scripts, helper scripts, and baseline unit test; connected the application to his local Mac PostgreSQL (`cse412_phase2`), exported and committed the Phase 3 database dump (`db/dumps/cse412_group44_aan_phase3.dump`), and recorded Part 1 of the demonstration covering Overview, Machine Explorer, and Database Schema.

**Aljon Malabanan:** Tested the frontend pages in the browser, fixed the `Segments` navigation mapping in `app/static/main.js`, captured live application screenshots for the user manual (`docs/CSE412_Group44_AAN_Phase3_User_Manual_DRAFT.docx`), and recorded Part 2 of the demonstration covering Activity Analysis and Transducer Metrics.

**Nigel Tang:** Restored and verified the Phase 3 dump in PostgreSQL, validated `LEAD()` activity calculations (`320` busy / `250` idle / `30` down min across 12 machines) against `db/03_demo_queries.sql`, tested transducer filters and `/api/ask` question-answering prompts, fixed Q&A routing/filtering/tie-reporting bugs in `app/main.py` and Turnaround chart/filter issues in `app/static/enhance.js`, expanded `tests/test_questions.py` to 10 passing unit tests, updated report verification notes, recorded Part 3, stitched the full team demonstration video, and uploaded it to YouTube.

We coordinated the integration via GitHub, tested our respective modules, and divided the final walkthrough video into three parts covering the full application.

## 8. Limitations and next steps
The uploaded configuration workbook is a component-variable catalog rather than timestamped simulation output. The current seeded run is synthetic, so its utilization and throughput numbers are examples. Our next step is to import real DEVS-Suite experiment CSV trajectories, validate phase/metric calculations, and expand the agent features after testing them against authentic simulation records.
