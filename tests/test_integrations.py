import csv
import json
import math
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

from agents.orchestration import Finding, investigate
from agents.tradingagents_adapter import analyze, analyze_question
from models.forecasting.external import _validate
from validation.forecast_benchmark import load_months

ROOT=Path(__file__).resolve().parents[1]

class CatalogTests(unittest.TestCase):
    def test_inventory(self):
        entries=json.loads((ROOT/'registry/models.json').read_text())['entries']
        self.assertEqual(len(entries),67)
        self.assertEqual(len({e['id'] for e in entries}),67)
        self.assertEqual(len({e['name'] for e in entries}),67)
        self.assertEqual(sum(e['group']=='original' for e in entries),47)
        self.assertEqual(sum(e['group']=='complementary' for e in entries),17)
        self.assertEqual(sum(e['group']=='existing_deltax' for e in entries),2)
        self.assertTrue(all(e['source_url'].startswith('https://') for e in entries))
    def test_status_evidence(self):
        entries=json.loads((ROOT/'registry/models.json').read_text())['entries']
        for entry in entries:
            if entry['validation_status']!='not_run':
                self.assertTrue((ROOT/entry['evidence']).is_file(),entry['name'])

class InputTests(unittest.TestCase):
    def test_forecast_validation(self):
        self.assertEqual(_validate([1,2],1),[1.,2.])
        for series,h in [([],2),([math.nan],2),([1],0),([1],True)]:
            with self.assertRaises(ValueError):_validate(series,h)
    def test_months_refuse_missing_or_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'series.csv'
            f.write_text('indicator,month,status,area_weighted_mean\nNDVI,2023-01,complete,0.3\nNDVI,2023-01,complete,0.4\n')
            with self.assertRaises(ValueError):load_months(f,'NDVI',start='2023-01',end='2023-02')
            f.write_text('indicator,month,status,area_weighted_mean\nNDVI,2023-01,complete,0.3\nNDVI,2023-02,complete,0.4\nEVI,2023-01,complete,0.9\n')
            self.assertEqual(load_months(f,'NDVI',start='2023-01',end='2023-02')[1],[.3,.4])

class AgentTests(unittest.TestCase):
    def test_orchestration_failures(self):
        def bad(q):raise RuntimeError('provider failed')
        x=investigate('q',{'climate':lambda q:Finding('climate','result',['source']), 'risk':bad},lambda q,f,e:len(f))
        self.assertEqual(x['review'],1)
        self.assertEqual(x['failures'],{'risk':'RuntimeError'})
    def test_cli_contract_only(self):
        with patch('agents.tradingagents_adapter.subprocess.run',side_effect=[CompletedProcess([],0,'1.0.4\n',''),CompletedProcess([],0,'{"type":"test-only"}\n','')]) as run:
            result=analyze_question('test question',model='configured/local',executable='ta',limits=['x=1'])
        self.assertEqual(result['mode'],'research_only')
        self.assertEqual(run.call_args.args[0],['ta','--prompt','test question','--model','configured/local','--json','--limit','x=1'])
    def test_explicit_provider(self):
        with self.assertRaises(ValueError):analyze_question('q',model='')
        with self.assertRaises(ValueError):analyze('TEST','2020-01-01',{})
