# AAN Manufacturing Explorer - CSE 412 Phase 3

Group 44: Aryan Raval, Aljon Malabanan, Nigel Tang

- **GitHub Repository:** https://github.com/Aryan1681/CSE412-Group44-AAN-Manufacturing-Explorer
- **YouTube Demo:** https://youtu.be/ogvVNQ3d7rc

A small full-stack web application built on the PostgreSQL database from our Phase 2 report. It helps explore semiconductor manufacturing model configuration and sample simulation event histories.

## Enhanced visual dashboard (Phase 3 update)

The redesigned overview shows the six-step model route, a run-level phase distribution, and clear source labels. Activity analysis now has interactive phase-comparison bars and per-machine event timelines. The metrics page includes separate interactive trend views for throughput and turnaround, and Database schema shows verified foreign-key relationships.

The flow is **illustrative rather than measured throughput**, and all current run histories remain synthetic. The application has to be checked against your Mac PostgreSQL before it is ready for final submission.

## What it does

- **Overview:** component and run counts, data provenance
- **Machine explorer:** find a machine, inspect load/unload/setup/transport times and per-step processing durations
- **Activity analysis:** compute busy, idle, and down minutes from event transitions; bar-chart visualization, detail table, event timeline, CSV export
- **Transducer metrics:** filter throughput/turnaround observations by run and transducer
- **Ask the database:** natural-language question templates routed to predefined, parameterized SQL queries; optional OpenAI-assisted *intent classification* if an API key is supplied
- **Database schema:** browse columns for the 13 tables

**Important:** The Phase 2 seeded state histories are synthetic. Synthetic utilization and transducer metrics are not actual semiconductor factory measurements. The optional OpenAI classifier is not free-form SQL generation, and this application intentionally does not claim to implement every proposed Phase 1 agent tool.

## Setup on a Mac that already has Phase 2 PostgreSQL

```bash
# Open the project folder (adjust the path after extracting the ZIP)
cd ~/Downloads/CSE412_Group44_AAN_Phase3

# Confirm your pre-existing Phase 2 database is available
psql -d cse412_phase2 -c 'SELECT COUNT(*) FROM aan_phase2.machine;'

# Create a Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Configure the local PostgreSQL connection
cp .env.example .env
# Edit .env if your PostgreSQL username, port, or password is different.

# Start the application
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** in Chrome/Safari. Verify that the top-right status says `cse412_phase2 connected`. The `Overview` page should show 12 machines, 6 segments and 6 transducers.

If `psql` works but the app reports a connection error, check `.env`. Use the same database user that works in Terminal. To discover the actual PostgreSQL port, run `psql -d cse412_phase2 -c 'SHOW port;'`. On a typical Homebrew install, no database password is required for the local OS user.

Do **not** re-run `db/01_schema.sql` on the working database: it drops `aan_phase2` and all existing tables. Keep your Phase 2 database as-is.

## Demo walkthrough

1. Start on Overview and explain that the database contains configuration + synthetic histories.
2. Open Machine explorer → select `e1` → show Step 3 = 55 minutes and Step 6 = 10 minutes.
3. Open Activity analysis → select synthetic run 1 → show busy, down, idle and the chart; click a machine timeline.
4. Open Transducer metrics → view sample part metrics (clearly labeled synthetic).
5. Open Ask the database → ask `Show e1 processing time` and `Which machines were down longest?`.
6. Open Database schema → select `machine_state_log` and explain the foreign keys.
7. Show the Final Report, User Manual, and a terminal/database dump for code delivery.

## Optional LLM-assisted routing

In `.env`, fill `OPENAI_API_KEY` with your own key (do not upload it to GitHub), and set an available `OPENAI_MODEL`. Questions are classified into a small set of allowed intents. Queries are always predefined and parameterized. Without a key, built-in rules provide reliable question templates. Only claim an LLM demonstration if you actually configured and tested a key.

## Tests

```bash
python -m unittest discover -s tests -v
python -m compileall -q app
```

## Export the real PostgreSQL database dump

Run on the same Mac where `cse412_phase2` exists:

```bash
./scripts/create_database_dump.sh
```

This creates `db/dumps/cse412_group44_aan_phase3.dump` using `pg_dump`. It is a genuine backup of the existing `aan_phase2` schema, rather than an invented or empty dump. Verify with `pg_restore --list db/dumps/cse412_group44_aan_phase3.dump`.

To restore into a new local database (do not restore over the original without planning):

```bash
createdb cse412_phase3_copy
pg_restore -d cse412_phase3_copy --no-owner --no-privileges db/dumps/cse412_group44_aan_phase3.dump
```

## GitHub upload

```bash
git init
git add .
git commit -m 'CSE 412 AAN Phase 3 application'
# Create a NEW GitHub repository in your own account, then use the URL GitHub provides:
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

Make the repository accessible to the graders. `.env` is excluded. If your database dump is too large for GitHub's normal file upload limit, attach it to the Canvas submission or a permitted release/cloud file link and put the location in the report.

## Final submission checklist

- Test the live app against your own PostgreSQL database
- Replace report placeholder text with real tested results, YouTube URL, GitHub URL and **actual individual contributions**
- Capture screenshots of the real working app and paste them into the Word user manual
- Record a roughly five-minute **screen-capture** demo; upload to YouTube and include the link in the final report
- Export an actual `pg_dump` backup using the script above
- Submit final code, dump, report, and manual according to Canvas accepted file types
- Complete assigned Canvas peer reviews after they appear (0–10 rating, strength, weakness, suggestion)

## Project structure

```
app/main.py                  FastAPI backend and query tools
app/static/                  Responsive web interface (HTML, CSS, JavaScript)
db/01_schema.sql             Original Phase 2 schema (do not rerun against live data)
db/02_seed_data.sql          Original Phase 2 data loader
db/03_demo_queries.sql       Original Phase 2 SQL demonstrations
scripts/create_database_dump.sh  Back up real database
scripts/verify_database.sh  Check source database
CSE412_Group44_AAN_Phase3_Final_Report.pdf / .docx   Final Phase 3 report
CSE412_Group44_AAN_Phase3_User_Manual.pdf / .docx    User manual with screenshots
tests/                       Offline question-routing and analytics tests
```
