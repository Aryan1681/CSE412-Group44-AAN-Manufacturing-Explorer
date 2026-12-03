"""Offline tests for question routing, analytics calculations, and transducer Q&A.

Tests run without opening a PostgreSQL connection.
"""
import ast
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'app' / 'main.py'
module = ast.parse(source.read_text())
function = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'local_plan')
code = compile(ast.Module(body=[function], type_ignores=[]), str(source), 'exec')
ns = {'re': re}
exec(code, ns)
local_plan = ns['local_plan']
ALLOWED_INTENTS = {'machine_timing','bottlenecks','idle_time','down_time','transducer_metrics','schema','list_components','help'}

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import app.main as app_main
    APP_AVAILABLE = True
except ImportError:
    app_main = None
    APP_AVAILABLE = False


class QuestionRoutingTests(unittest.TestCase):
    def test_machine_timing(self):
        intent, machine, _, _ = local_plan('What is the processing time for e1?')
        self.assertEqual(intent, 'machine_timing')
        self.assertEqual(machine.group(0), 'e1')

    def test_idle(self):
        self.assertEqual(local_plan('Which machines were idle longest?')[0], 'idle_time')

    def test_downtime(self):
        self.assertEqual(local_plan('Which machine was down longest?')[0], 'down_time')

    def test_schema(self):
        self.assertEqual(local_plan('Show schema columns')[0], 'schema')

    def test_metrics(self):
        self.assertEqual(local_plan('Show throughput for trl1')[0], 'transducer_metrics')

    def test_every_intent_safe(self):
        for sentence in ['hello', 'What is e1 setup?', 'bottleneck analysis', 'show machine list']:
            self.assertIn(local_plan(sentence)[0], ALLOWED_INTENTS)

    def test_suggested_ui_prompts(self):
        expected = [
            ('Show e1 processing time', 'machine_timing'),
            ('Which machines were down longest?', 'down_time'),
            ('Show utilization', 'bottlenecks'),
            ('Show throughput for trl1', 'transducer_metrics'),
            ('List components', 'list_components'),
        ]
        for prompt, want in expected:
            self.assertEqual(local_plan(prompt)[0], want)

    def test_part_matching_avoids_english_article(self):
        _, _, tr1, part1 = local_plan('Show a throughput metric for trl1')
        self.assertEqual(tr1.group(0), 'trl1')
        self.assertIsNone(part1)

        _, _, _, part_lead = local_plan('A transducer throughput summary')
        self.assertIsNone(part_lead)

        _, _, _, part_upper = local_plan('Show throughput for A')
        self.assertEqual(part_upper.group(0), 'A')

        _, _, _, part_phrase = local_plan('Show throughput for part a')
        self.assertEqual(part_phrase.group(0), 'a')

        _, _, _, part_coo = local_plan('Show throughput for Coo1')
        self.assertEqual(part_coo.group(0), 'coo1')


@unittest.skipUnless(APP_AVAILABLE, 'FastAPI dependencies not installed in active interpreter')
class EndpointLogicTests(unittest.TestCase):
    def test_ask_preserves_coo1_case_and_filters_throughput(self):
        sample_metrics = [
            {'transducer_id': 'trl1', 'part_type_id': 'Coo1', 'metric_type': 'Throughput', 'event_minute': 600, 'metric_value': 2.7, 'data_origin': 'synthetic'},
            {'transducer_id': 'trl1', 'part_type_id': 'Coo1', 'metric_type': 'Turnaround', 'event_minute': 600, 'metric_value': 228.0, 'data_origin': 'synthetic'},
        ]
        with patch.object(app_main, 'record_question'), \
             patch.object(app_main, 'optional_llm_plan', return_value=None), \
             patch.object(app_main, 'rows', return_value=sample_metrics) as mock_rows:
            res = app_main.ask(app_main.Question(question='Show throughput for trl1 and Coo1', run_id=1))
        _, params = mock_rows.call_args[0]
        self.assertEqual(params, (1, 'trl1', 'trl1', 'Coo1', 'Coo1'))
        self.assertEqual(len(res['data']), 1)
        self.assertEqual(res['data'][0]['metric_type'], 'Throughput')

    def test_analytics_tie_and_verify_math(self):
        run_info = {'run_id': 1, 'run_name': 'Illustrative 600-minute demonstration', 'duration_minutes': 600, 'data_origin': 'synthetic', 'notes': 'demo'}
        machines = [
            {'machine_id': mid, 'busy_minutes': 320, 'idle_minutes': 250, 'down_minutes': 30, 'observed_minutes': 600}
            for mid in ['a1', 'a2', 'b1', 'b2', 'c1', 'c2', 'd1', 'd2', 'e1', 'e2', 'f1', 'g1']
        ]
        with patch.object(app_main, 'one', return_value=run_info), \
             patch.object(app_main, 'rows', return_value=machines), \
             patch.object(app_main, 'record_question'), \
             patch.object(app_main, 'optional_llm_plan', return_value=None):
            res_analytics = app_main.analytics(run_id=1)
            self.assertEqual(res_analytics['machines'][0]['busy_percent'], 53.3)
            self.assertEqual(res_analytics['machines'][0]['down_percent'], 5.0)

            res_verify = app_main.verify_analytics(run_id=1)
            self.assertTrue(res_verify['all_valid'])
            self.assertEqual(len(res_verify['details']), 12)

            res_ask = app_main.ask(app_main.Question(question='Which machines were down longest?', run_id=1))
            self.assertIn('tied across 12 machines', res_ask['answer'])
            self.assertEqual(len(res_ask['data']), 12)


if __name__ == '__main__':
    unittest.main()
