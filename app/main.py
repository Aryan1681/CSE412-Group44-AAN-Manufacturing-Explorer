"""CSE 412 AAN: a small PostgreSQL-backed manufacturing simulation explorer.

The application reads the Phase 2 tables. It never claims synthetic run data is real.
"""
import json
import os
import re
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from psycopg2 import connect
from psycopg2.extras import RealDictCursor

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT.parent / '.env')
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://localhost:5432/cse412_phase2')
app = FastAPI(title='AAN Manufacturing Explorer', version='1.1')
app.mount('/static', StaticFiles(directory=str(ROOT / 'static')), name='static')


@contextmanager
def connection():
    try:
        conn = connect(DATABASE_URL, connect_timeout=5)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f'Cannot connect to PostgreSQL: {exc.__class__.__name__}. Check DATABASE_URL and that PostgreSQL is running.')
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute('SET search_path TO aan_phase2, public')
            yield conn, cursor
    finally:
        conn.close()


def rows(sql, params=()):
    with connection() as (_, cur):
        cur.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]


def one(sql, params=()):
    result = rows(sql, params)
    return result[0] if result else None


@app.get('/')
def home():
    return FileResponse(ROOT / 'static' / 'index.html')


@app.get('/api/health')
def health():
    found = one('SELECT current_database() AS db, current_schema() AS schema')
    return {'ok': True, 'database': found['db'], 'schema': found['schema']}


@app.get('/api/summary')
def summary():
    counts = one('''
      SELECT (SELECT count(*) FROM machine) AS machines,
             (SELECT count(*) FROM segment) AS segments,
             (SELECT count(*) FROM transducer) AS transducers,
             (SELECT count(*) FROM simulation_run) AS runs
    ''')
    origins = rows('SELECT run_id, run_name, duration_minutes, data_origin, notes FROM simulation_run ORDER BY run_id')
    return {'counts': counts, 'runs': origins}


@app.get('/api/machines')
def machines(group: str = ''):
    if group:
        return rows('SELECT * FROM machine WHERE group_label = %s ORDER BY machine_id', (group.lower(),))
    return rows('SELECT * FROM machine ORDER BY machine_id')


@app.get('/api/machines/{machine_id}')
def machine_detail(machine_id: str):
    info = one('SELECT * FROM machine WHERE machine_id=%s', (machine_id,))
    if not info:
        raise HTTPException(status_code=404, detail='Machine not found')
    info['steps'] = rows('SELECT step_no,processing_minutes FROM machine_timing_param WHERE machine_id=%s ORDER BY step_no', (machine_id,))
    info['attributes'] = rows("SELECT attribute_name FROM configuration_attribute WHERE component_type='machine' AND component_id=%s ORDER BY attribute_name", (machine_id,))
    return info


@app.get('/api/segments')
def segments():
    return rows('''SELECT s.segment_id,s.segment_family,s.source_file,
      COUNT(q.step_no) AS configured_steps
      FROM segment s LEFT JOIN segment_queue_param q USING(segment_id)
      GROUP BY s.segment_id,s.segment_family,s.source_file ORDER BY s.segment_id''')


@app.get('/api/transducers')
def transducers():
    return rows('SELECT * FROM transducer ORDER BY transducer_id')


@app.get('/api/metrics')
def metrics(run_id: int = Query(default=1, ge=1), transducer_id: str = '', part_type_id: str = ''):
    return rows('''SELECT t.event_minute,t.transducer_id,t.part_type_id,t.metric_type,
      t.metric_value, r.data_origin FROM transducer_state_log t
      JOIN simulation_run r ON r.run_id=t.run_id
      WHERE t.run_id=%s AND (%s='' OR t.transducer_id=%s)
        AND (%s='' OR t.part_type_id=%s)
      ORDER BY t.transducer_id,t.part_type_id,t.event_minute,t.metric_type LIMIT 150''',
      (run_id, transducer_id,transducer_id,part_type_id,part_type_id))


# LEAD() falls back to the end of the run. This counts the final known phase too.
DURATIONS_SQL = '''
WITH intervals AS (
 SELECT l.machine_id,l.phase,l.event_minute,
        LEAD(l.event_minute,1,r.duration_minutes)
        OVER(PARTITION BY l.run_id,l.machine_id ORDER BY l.event_minute,l.log_id) AS next_minute
 FROM machine_state_log l JOIN simulation_run r ON r.run_id=l.run_id
 WHERE l.run_id=%s
)
SELECT machine_id,
 ROUND(SUM(CASE WHEN phase IN ('loading','processing','unloading','transporting')
             THEN GREATEST(0,next_minute-event_minute) ELSE 0 END),2) AS busy_minutes,
 ROUND(SUM(CASE WHEN phase='idle'
             THEN GREATEST(0,next_minute-event_minute) ELSE 0 END),2) AS idle_minutes,
 ROUND(SUM(CASE WHEN phase='down'
             THEN GREATEST(0,next_minute-event_minute) ELSE 0 END),2) AS down_minutes,
 ROUND(SUM(GREATEST(0,next_minute-event_minute)),2) AS observed_minutes
FROM intervals WHERE next_minute IS NOT NULL
GROUP BY machine_id ORDER BY busy_minutes DESC,machine_id
'''


@app.get('/api/analytics/machines')
def analytics(run_id: int = Query(default=1, ge=1)):
    run = one('SELECT run_id,run_name,duration_minutes,data_origin,notes FROM simulation_run WHERE run_id=%s', (run_id,))
    if not run:
        raise HTTPException(status_code=404, detail='Simulation run not found')
    data = rows(DURATIONS_SQL, (run_id,))
    for item in data:
        total = float(run['duration_minutes'])
        item['busy_percent'] = round(100*float(item['busy_minutes'])/total, 1) if total else 0
        item['down_percent'] = round(100*float(item['down_minutes'])/total, 1) if total else 0
    return {'run': run, 'machines': data, 'note': 'Utilization is not sufficient on its own to prove a production bottleneck.'}


@app.get('/api/analytics/timeline/{machine_id}')
def timeline(machine_id: str, run_id: int = Query(default=1, ge=1)):
    run = one('SELECT run_id,run_name,duration_minutes,data_origin FROM simulation_run WHERE run_id=%s',(run_id,))
    if not run:
        raise HTTPException(status_code=404,detail='Run not found')
    data = rows('''SELECT event_minute,phase,sigma FROM machine_state_log
        WHERE run_id=%s AND machine_id=%s ORDER BY event_minute,log_id''',(run_id,machine_id))
    return {'run': run, 'machine_id':machine_id,'events':data}


@app.get('/api/schema')
def schema():
    return rows('''SELECT table_name,column_name,data_type,is_nullable
    FROM information_schema.columns WHERE table_schema='aan_phase2'
    ORDER BY table_name,ordinal_position''')


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    run_id: int = Field(default=1, ge=1)


ALLOWED_INTENTS = {'machine_timing', 'bottlenecks', 'idle_time', 'down_time', 'transducer_metrics', 'schema', 'list_components', 'help'}


def local_plan(question: str):
    q = question.lower()
    machine = re.search(r'\b(?:a[12]|b[12]|c[12]|d[12]|e[12]|f1|g1)\b', q)
    transducer = re.search(r'\btr(?:d|i|l)[12]\b', q)
    part = (
        re.search(r'\bcoo[1-6]\b', q)
        or re.search(r'(?<=\bpart\s)[a-g]\b', q)
        or re.search(r'(?<=\bpart\stype\s)[a-g]\b', q)
        or re.search(r'(?<=\btype\s)[a-g]\b', q)
        or re.search(r'(?<!^)\bA\b(?!\s+(?:machine|segment|transducer|run|metric|question|throughput|turnaround|table|schema|list|query|component)\b)', question)
        or re.search(r'\b[B-G]\b', question)
        or re.search(r'\b[b-g]\b', q)
    )
    if any(w in q for w in ('throughput','turnaround','transducer','metric')):
        return 'transducer_metrics',machine,transducer,part
    if any(w in q for w in ('schema','columns','tables','relationships')):
        return 'schema',machine,transducer,part
    if any(w in q for w in ('idle','idling')):
        return 'idle_time',machine,transducer,part
    if any(w in q for w in ('down','downtime')):
        return 'down_time',machine,transducer,part
    if any(w in q for w in ('busy','utilization','bottleneck','slowest')):
        return 'bottlenecks',machine,transducer,part
    if machine or any(w in q for w in ('load','processing','setup','machine time','configured time')):
        return 'machine_timing',machine,transducer,part
    if any(w in q for w in ('machines','segments','components','list')):
        return 'list_components',machine,transducer,part
    return 'help',machine,transducer,part


def optional_llm_plan(q: str):
    """Optional intent classifier. It returns only a permitted intent, never SQL."""
    key = os.getenv('OPENAI_API_KEY', '').strip()
    if not key:
        return None
    instruction = 'Classify the user question into EXACTLY ONE label from: ' + ', '.join(sorted(ALLOWED_INTENTS)) + '. Respond with only the label. Do not write SQL.'
    payload = json.dumps({'model':os.getenv('OPENAI_MODEL','gpt-4o-mini'), 'messages':[
        {'role':'system','content':instruction}, {'role':'user','content':q}], 'temperature':0,'max_tokens':30}).encode()
    request = urllib.request.Request('https://api.openai.com/v1/chat/completions', data=payload,
        headers={'Authorization':f'Bearer {key}','Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=7) as response:
            raw = json.load(response)
        intent = raw['choices'][0]['message']['content'].strip().lower()
        return intent if intent in ALLOWED_INTENTS else None
    except (urllib.error.URLError,ValueError,KeyError,TimeoutError):
        return None


def record_question(question: str, intent: str):
    # Logging is best-effort; the dashboard stays usable even if insert permission is missing.
    try:
        with connection() as (conn, cur):
            cur.execute('INSERT INTO query_log(user_name,request_text,tool_used,sql_generated) VALUES(%s,%s,%s,%s)',
                        ('dashboard',question,intent,'Predefined parameterized SELECT tool'))
            conn.commit()
    except Exception:
        pass


@app.post('/api/ask')
def ask(payload: Question):
    intent, machine, transducer, part = local_plan(payload.question)
    from_llm = optional_llm_plan(payload.question)
    if from_llm:
        intent=from_llm
    record_question(payload.question,intent)
    provenance = 'LLM-assisted routing' if from_llm else 'Built-in question routing (no LLM key)'
    if intent=='machine_timing':
        mid=machine.group(0) if machine else 'e1'
        data=machine_detail(mid)
        return {'intent':intent,'routing':provenance,'answer':f"Machine {mid} has {len(data['steps'])} configured processing steps. The times below are reference or illustrative values.",'data':data}
    if intent in ('bottlenecks','idle_time','down_time'):
        data=analytics(payload.run_id)
        metric={'bottlenecks':'busy_minutes','idle_time':'idle_minutes','down_time':'down_minutes'}[intent]
        ranking=sorted(data['machines'],key=lambda d:float(d[metric]),reverse=True)
        best=ranking[0] if ranking else None
        if best:
            ties=sum(1 for d in ranking if float(d[metric])==float(best[metric]))
            tie_note=f'; tied across {ties} machines' if ties>1 else ''
            answer=f"Highest {metric.replace('_',' ')}: {best['machine_id']} ({best[metric]} min{tie_note})."
        else:
            answer='No state logs are available for this run.'
        answer += ' These are '+data['run']['data_origin']+' records; high utilization alone does not prove a bottleneck.'
        return {'intent':intent,'routing':provenance,'answer':answer,'data':ranking[:12],'origin':data['run']['data_origin']}
    if intent=='transducer_metrics':
        tid=transducer.group(0) if transducer else ''
        raw_part=part.group(0) if part else ''
        pid=('Coo'+raw_part[3:]) if raw_part.lower().startswith('coo') else raw_part.upper()
        q_lower=payload.question.lower()
        asks_thru='throughput' in q_lower
        asks_ta='turnaround' in q_lower
        data=metrics(payload.run_id,tid,pid)
        if asks_thru and not asks_ta:
            data=[d for d in data if d.get('metric_type')=='Throughput']
        elif asks_ta and not asks_thru:
            data=[d for d in data if d.get('metric_type')=='Turnaround']
        return {'intent':intent,'routing':provenance,'answer':f'Found {len(data)} metric records for the selected run. Values from synthetic runs are examples, not measured outcomes.','data':data[:20]}
    if intent=='schema':
        data=schema()
        return {'intent':intent,'routing':provenance,'answer':f"The Phase 2 schema has {len(set(x['table_name'] for x in data))} tables. Here are the first 20 columns.",'data':data[:20]}
    if intent=='list_components':
        data=summary()
        return {'intent':intent,'routing':provenance,'answer':f"The model has {data['counts']['machines']} machines, {data['counts']['segments']} segments, and {data['counts']['transducers']} transducers.",'data':data['counts']}
    return {'intent':'help','routing':provenance,'answer':'Try: Show timing for e1; Which machines were down longest?; Compare busy machines; Show throughput for trl1; List components; or Show schema.','data':[]}

@app.get('/api/segments/{segment_id}')
def segment_detail(segment_id: str):
    info=one('SELECT * FROM segment WHERE segment_id=%s',(segment_id,))
    if not info:
        raise HTTPException(status_code=404,detail='Segment not found')
    info['queue_steps']=rows('SELECT step_no,configured_queue_minutes FROM segment_queue_param WHERE segment_id=%s ORDER BY step_no',(segment_id,))
    info['attributes']=rows("SELECT attribute_name FROM configuration_attribute WHERE component_type='segment' AND component_id=%s ORDER BY attribute_name",(segment_id,))
    return info


@app.get('/api/metadata/search')
def search_metadata(q: str = Query(min_length=2, max_length=80)):
    return rows('''SELECT table_name,column_name,data_type FROM information_schema.columns
    WHERE table_schema='aan_phase2' AND (table_name ILIKE %s OR column_name ILIKE %s)
    ORDER BY table_name,column_name LIMIT 50''',('%'+q+'%','%'+q+'%'))


@app.get('/api/analytics/phase-duration')
def phase_duration(run_id: int = Query(ge=1), machine_id: str = Query(min_length=1,max_length=8), phase: str = Query(min_length=1,max_length=24)):
    run=one('SELECT duration_minutes,data_origin FROM simulation_run WHERE run_id=%s',(run_id,))
    if not run: raise HTTPException(status_code=404,detail='Run not found')
    data=rows('''WITH intervals AS (
      SELECT phase,event_minute,
        LEAD(event_minute,1,%s) OVER(ORDER BY event_minute,log_id) AS next_minute
      FROM machine_state_log WHERE run_id=%s AND machine_id=%s
    ) SELECT COUNT(*) AS occurrences,
        COALESCE(SUM(GREATEST(0,next_minute-event_minute)),0) AS total_minutes
        FROM intervals WHERE phase=%s''',
        (run['duration_minutes'],run_id,machine_id,phase))
    return {'run_id':run_id,'machine_id':machine_id,'phase':phase,'data_origin':run['data_origin'],**data[0]}


@app.get('/api/analytics/verify')
def verify_analytics(run_id: int = Query(ge=1)):
    analysis=analytics(run_id)
    horizon=float(analysis['run']['duration_minutes'])
    details=[]
    for m in analysis['machines']:
        measured=float(m['busy_minutes'])+float(m['idle_minutes'])+float(m['down_minutes'])
        logged=float(m['observed_minutes'])
        issues=[]
        if measured>horizon+0.01:issues.append('Mapped phases exceed run duration')
        if abs(measured-logged)>0.01:issues.append('Other/unclassified phases may be present')
        if logged>horizon+0.01:issues.append('Logged intervals exceed run duration')
        details.append({'machine_id':m['machine_id'],'run_minutes':horizon,
                        'logged_minutes':logged,'classified_minutes':round(measured,2),'valid':not issues,'notes':issues})
    return {'run_id':run_id,'data_origin':analysis['run']['data_origin'],
            'all_valid':all(x['valid'] for x in details),'details':details}

# Additional dashboard views use the same Phase 2 database and only read its data.
@app.get('/api/insights')
def insights(run_id: int = Query(default=1, ge=1)):
    """High-level activity summary and reference processing times."""
    analysis_result = analytics(run_id)
    machine_rows = analysis_result['machines']
    totals = {'busy_minutes': 0.0, 'idle_minutes': 0.0, 'down_minutes': 0.0}
    for machine_row in machine_rows:
        for metric in totals:
            totals[metric] += float(machine_row[metric])
    totals = {key: round(val, 2) for key, val in totals.items()}
    group_data = rows('''SELECT m.group_label, COUNT(DISTINCT m.machine_id) AS machines,
        COALESCE(SUM(p.processing_minutes), 0) AS total_reference_processing_minutes
        FROM machine m LEFT JOIN machine_timing_param p ON p.machine_id = m.machine_id
        GROUP BY m.group_label ORDER BY m.group_label''')
    return {'run': analysis_result['run'], 'machine_count': len(machine_rows),
            'totals': totals, 'groups': group_data,
            'notice': 'Activity totals are summed across machines. Reference processing times are configuration examples, not measured wafer flow.'}


@app.get('/api/analytics/phase-intervals/{machine_id}')
def phase_intervals(machine_id: str, run_id: int = Query(default=1, ge=1)):
    run = one('SELECT run_id,run_name,duration_minutes,data_origin FROM simulation_run WHERE run_id=%s', (run_id,))
    if not run:
        raise HTTPException(status_code=404, detail='Run not found')
    if not one('SELECT machine_id FROM machine WHERE machine_id=%s', (machine_id,)):
        raise HTTPException(status_code=404, detail='Machine not found')
    data = rows('''SELECT phase,event_minute AS start_minute,
        LEAD(event_minute, 1, %s) OVER (ORDER BY event_minute,log_id) AS end_minute
        FROM machine_state_log WHERE run_id=%s AND machine_id=%s
        ORDER BY event_minute,log_id''', (run['duration_minutes'],run_id,machine_id))
    intervals = []
    for entry in data:
        start = float(entry['start_minute'])
        end = min(float(run['duration_minutes']), float(entry['end_minute']))
        if end > start:
            intervals.append({'phase': entry['phase'], 'start_minute': start,
                              'end_minute': end, 'duration_minutes': round(end-start, 3)})
    return {'run': run, 'machine_id': machine_id, 'intervals': intervals}


@app.get('/api/metrics/trends')
def metric_trends(run_id: int = Query(default=1, ge=1),
                  transducer_id: str = '', metric_type: str = ''):
    if metric_type and metric_type not in ('Throughput', 'Turnaround'):
        raise HTTPException(status_code=422, detail='Unknown metric type')
    return rows('''SELECT t.transducer_id, t.part_type_id, t.event_minute, t.metric_type,
        t.metric_value, r.data_origin
        FROM transducer_state_log t JOIN simulation_run r ON r.run_id=t.run_id
        WHERE t.run_id=%s AND (%s='' OR t.transducer_id=%s)
          AND (%s='' OR t.metric_type=%s)
        ORDER BY t.event_minute,t.transducer_id,t.part_type_id,t.metric_type LIMIT 300''',
        (run_id,transducer_id,transducer_id,metric_type,metric_type))

@app.get('/api/schema/relationships')
def schema_relationships():
    """Read real foreign key relationships from PostgreSQL's catalog."""
    return rows('''SELECT tc.table_name AS source_table, kcu.column_name AS source_column,
        ccu.table_name AS target_table, ccu.column_name AS target_column,
        tc.constraint_name
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
          ON tc.constraint_name=kcu.constraint_name AND tc.table_schema=kcu.table_schema
        JOIN information_schema.constraint_column_usage ccu
          ON ccu.constraint_name=tc.constraint_name AND ccu.constraint_schema=tc.table_schema
        WHERE tc.constraint_type='FOREIGN KEY' AND tc.table_schema='aan_phase2'
        ORDER BY tc.table_name,kcu.column_name''')
