import unittest
from models.forecasting.baselines import persistence, metrics
class BaselineTests(unittest.TestCase):
    def test_persistence(self):
        self.assertEqual(persistence([1,2,3],2),[3,3])
    def test_metrics(self):
        self.assertEqual(metrics([1,2],[2,3]),{"mae":1,"rmse":1,"bias":1})
    def test_invalid(self):
        with self.assertRaises(ValueError):
            persistence([],2)
