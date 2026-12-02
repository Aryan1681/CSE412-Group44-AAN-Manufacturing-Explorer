# CSE 412 — Final Report (Phase 3)
## DEVS Manufacturing Pipeline Idle-Time & Bottleneck Agent
**Group 44 — AAN**  
**Members:** Aryan Raval, Aljon Malabanan, Nigel Tang

## 1. Application overview
For our final phase, we developed AAN Manufacturing Explorer, a browser-based interface built around the relational database we created in Phase 2. The application connects to the `cse412_phase2` PostgreSQL database and uses its `aan_phase2` schema. The goal is to make semiconductor simulation configuration and sample activity results easier to explore without manually writing every SQL query.

The source workbook contains definitions for 12 machines, six segments, and six transducers. The course handout supplies reference timing values. The available Phase 2 state histories and transducer readings are **synthetic demonstration records**, not actual simulator experiment outcomes. The application labels this distinction.

## 2. Interface and implemented functionality
The application includes an Overview with database record counts and run provenance; Machine Explorer with timing parameters and step-specific values; Activity Analysis with machine busy, idle and down durations, chart visualization, event history and CSV export; Transducer Metrics with run and transducer filtering; Ask the Database with built-in question routing to predefined parameterized SQL queries; and a Database Schema browser.

The optional external language-model classifier can route user questions to the same safe tools if an API key is configured. **[REPLACE with what your team actually tested: built-in routing only / LLM-assisted routing verified]**. This phase does not implement unrestricted language-model-generated SQL or every optional tool proposed in Phase 1.

## 3. Connection to Phase 1 and Phase 2
Our Phase 1 proposal described a DEVS-based manufacturing analysis agent for machine configuration, idle/down time, throughput and bottleneck questions. Our Phase 2 report translated that design into 13 PostgreSQL tables with primary and foreign keys. Phase 3 uses those same tables directly. Machine details join `machine` and `machine_timing_param`; activity calculations use `simulation_run` and `machine_state_log`; metric views use `transducer_state_log` and `transducer`; and the schema browser reads PostgreSQL column metadata.

The activity query uses `LEAD()` to determine phase durations from consecutive state changes, using the run duration as the endpoint for the final recorded phase. Busy includes loading, processing, unloading, and transporting; idle and down phases are reported separately. High utilization alone does not establish an actual bottleneck.

## 4. Architecture and testing
**Frontend:** responsive HTML, CSS, JavaScript. **Backend:** Python FastAPI. **Database:** PostgreSQL 14 (`cse412_phase2`, `aan_phase2`). The backend uses parameterized SQL for inputs and only supports predefined read-oriented analysis tools. Logged questions are saved in `query_log` when database permissions permit. There is no destructive database-editing UI.

**Real local verification:** [REPLACE with results after running the application on the team's computer. Example: server loaded, all seven views checked, two natural-language questions tested, CSV export checked, no unexpected errors.]

## 5. Video demonstration
**YouTube demo (approximately five minutes):** [PASTE actual YouTube link here]

The video demonstrates database connection, the machine explorer, machine activity calculations and charts, transducer metrics, sample question-answering, and the relational schema.

## 6. Submitted code and database
**GitHub repository:** [PASTE accessible GitHub repository URL here]

**Database backup:** `db/dumps/cse412_group44_aan_phase3.dump` [REPLACE after exporting and verifying real pg_dump]

Other files include `README.md`, `requirements.txt`, backend/frontend source code, `docs/User_Manual.docx`, and the original Phase 2 SQL scripts under `db/`. The user manual includes actual screenshots from the completed application.

## 7. Individual contributions
**Aryan Raval:** [REPLACE with actual contributions completed and reviewed by your teammates]

**Aljon Malabanan:** [REPLACE with actual contributions completed and reviewed by your teammates]

**Nigel Tang:** [REPLACE with actual contributions completed and reviewed by your teammates]

We coordinated the integration, reviewed one another's work and participated in the final demonstration. [EDIT to reflect what actually happened.]

## 8. Limitations and next steps
The uploaded configuration workbook is a component-variable catalog rather than timestamped simulation output. The current seeded run is synthetic, so its utilization and throughput numbers are examples. Our next step is to import real DEVS-Suite experiment CSV trajectories, validate phase/metric calculations, and expand the agent features after testing them against authentic simulation records.
