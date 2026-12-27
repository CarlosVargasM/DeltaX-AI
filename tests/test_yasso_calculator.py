import unittest
import numpy as np
from calculators.yasso import reference,step
class YassoTests(unittest.TestCase):
    def test_original_fixture(self):
        value,e=reference()
        self.assertTrue(e['historical_pass'])
        self.assertFalse(e['current_matches_historical_expected'])
        self.assertLess(e['max_abs_error'],1e-4)
    def test_zero_rain(self):
        p=np.ones(35)
        actual=step(p,np.ones(12),0,np.ones(5),np.ones(5),years=2)
        np.testing.assert_array_equal(actual,np.ones(5)*3)
