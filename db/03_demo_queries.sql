-- PostgreSQL console demo; execute after 01_schema.sql and 02_seed_data.sql
SET search_path TO aan_phase2;
-- 1. Show imported real component records (rubric: SELECT *).
SELECT * FROM machine ORDER BY machine_id;
SELECT * FROM segment ORDER BY segment_id;
SELECT * FROM transducer ORDER BY transducer_id;
SELECT * FROM machine_timing_param ORDER BY machine_id,step_no;
SELECT * FROM machine_state_log WHERE run_id=1 ORDER BY machine_id,event_minute LIMIT 20;
-- 2. SELECT: configured step times for e1 (reference from course handout).
SELECT m.machine_id,m.load_minutes,m.unload_minutes,m.transport_minutes,
       m.setup_minutes,p.step_no,p.processing_minutes
FROM machine m JOIN machine_timing_param p USING(machine_id)
WHERE m.machine_id='e1' ORDER BY p.step_no;
-- 3. SELECT: top busy and down times, synthetic demo data only.
WITH timed AS (
 SELECT l.machine_id,l.phase,l.event_minute,
        LEAD(l.event_minute,1,r.duration_minutes) OVER
          (PARTITION BY l.run_id,l.machine_id ORDER BY l.event_minute) AS next_minute
 FROM machine_state_log l JOIN simulation_run r USING(run_id)
 WHERE l.run_id=1
)
SELECT machine_id,
 ROUND(SUM(CASE WHEN phase IN ('processing','loading','unloading','transporting')
                THEN next_minute-event_minute ELSE 0 END),2) AS busy_minutes,
 ROUND(SUM(CASE WHEN phase='down' THEN next_minute-event_minute ELSE 0 END),2) AS down_minutes
FROM timed GROUP BY machine_id ORDER BY busy_minutes DESC,machine_id LIMIT 5;
-- 4. INSERT rubric demo (safe to rerun with rollback).
BEGIN;
INSERT INTO query_log(user_name,request_text,tool_used,sql_generated)
VALUES ('demo','Show setup time of e1','execute_sql','SELECT setup_minutes FROM machine WHERE machine_id = e1');
SELECT * FROM query_log ORDER BY log_id DESC LIMIT 1;
ROLLBACK;
-- 5. UPDATE demo: rollback protects reference config.
BEGIN;
UPDATE machine SET setup_minutes=14 WHERE machine_id='e1';
SELECT machine_id,setup_minutes FROM machine WHERE machine_id='e1';
ROLLBACK;
-- 6. DELETE demo: log records only; rollback protects seed.
BEGIN;
INSERT INTO query_log(user_name,request_text,tool_used) VALUES ('demo','temporary demo record','execute_sql');
DELETE FROM query_log WHERE request_text='temporary demo record';
SELECT COUNT(*) AS temporary_rows_remaining FROM query_log WHERE request_text='temporary demo record';
ROLLBACK;
