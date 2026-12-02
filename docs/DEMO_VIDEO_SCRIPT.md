# Five-minute screen demo plan — Group 44 AAN

**0:00–0:30 Overview** — "Our application is AAN Manufacturing Explorer, a web interface over our Phase 2 PostgreSQL database. It models a DEVS semiconductor manufacturing configuration with 12 machines, six segments, six transducers, and test histories. Our current demo run is synthetic."

**0:30–1:10 Machine explorer** — Select `e1`. "We split machine details and step timings into related tables. For e1, Step 3 is 55 minutes and Step 6 is 10. The values shown are reference/illustrative settings, not measured run results."

**1:10–2:05 Activity analysis** — Select run 1, show bar chart and table, click a machine timeline. "We use the LEAD window function over consecutive phase transitions to compute time spent busy, idle or down. These numbers demonstrate SQL logic, not a verified factory bottleneck."

**2:05–2:40 Transducer metrics** — Filter a transducer. "Metrics include throughput and turnaround readings linked to part types. The current values are synthetic placeholders."

**2:40–3:45 Ask the database** — Try `Show e1 processing time`, `Which machines were down longest?`, and `List components`. "Our UI maps questions to safe, parameterized SQL tools. Built-in question patterns work without external credentials; optional LLM-assisted classification is available only if configured."

**3:45–4:20 Database schema** — Show `machine_state_log`. "The 13 tables use primary and foreign keys to connect machines, parameters, runs and event history."

**4:20–5:00 Code + close** — Briefly show the source tree and PostgreSQL dump file (after creating the dump). "We kept the original database, added a web app and documented setup and usage. Our next improvement is to import the original DEVS experiment CSV trajectories to replace synthetic logs."

**Before recording:** maximize browser, ensure the local server is running, zoom to 90–100% so text is legible, close distracting tabs, and rehearse transitions. Record **your actual running app**, not mock screenshots. Upload the completed clip to YouTube (Unlisted is usually appropriate if permitted) and paste the working URL into both the final report and `docs/VIDEO_LINK.txt`.
