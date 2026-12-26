import copy
import unittest
from integrations.coffee import REFERENCES,validate_pair
class CoffeeLinkTests(unittest.TestCase):
    def setUp(self):
        _,cols,rev,sha=REFERENCES['CAF2021']
        self.data={'territory':'SV-05','execution_run':50494215181,'original_revision':rev,
                   'artifact_sha256':sha,'artifact_id':17312521300,'period':['2025-01-01','2026-04-30'],
                   'scope':'test metadata only','results':[
                    {'weather':cell,'scenario':s,'days':485,'variables':cols,
                     'metrics':[{}],'daily_csv_sha256':'a'*64}
                    for cell in ('a','b') for s in ('shade','full_sun')]}
    def test_metadata_contract(self):
        self.assertEqual(validate_pair('CAF2021',self.data)['scenarios'],4)
    def test_reject_wrong_provenance_and_missing_pair(self):
        for key,value in [('territory','SV-06'),('artifact_sha256','invalid'),('results',self.data['results'][:-1])]:
            d=copy.deepcopy(self.data);d[key]=value
            with self.assertRaises(ValueError):validate_pair('CAF2021',d)
