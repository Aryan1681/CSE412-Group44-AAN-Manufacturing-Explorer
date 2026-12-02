"""Offline tests for the rule-based question classifier.

The classifier is loaded without opening a PostgreSQL connection.
"""
import ast
import re
import unittest
from pathlib import Path

source = Path(__file__).resolve().parents[1] / 'app' / 'main.py'
module = ast.parse(source.read_text())
function = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'local_plan')
code = compile(ast.Module(body=[function], type_ignores=[]), str(source), 'exec')
ns = {'re': re}
exec(code, ns)
local_plan = ns['local_plan']
ALLOWED_INTENTS = {'machine_timing','bottlenecks','idle_time','down_time','transducer_metrics','schema','list_components','help'}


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


if __name__ == '__main__':
    unittest.main()
