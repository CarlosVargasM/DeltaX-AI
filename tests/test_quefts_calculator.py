import os
import unittest
from calculators.quefts import reference, evaluate

class QueftsTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv("DELTAX_QUEFTS_SOURCE"),"Pinned upstream checkout not provisioned")
    def test_original_example(self):
        value,e=reference(os.environ["DELTAX_QUEFTS_SOURCE"])
        self.assertAlmostEqual(value["value"],3756.94929,places=4)
        self.assertLess(e["max_abs_error"],1e-4)
    def test_provenance(self):
        with self.assertRaises(ValueError):
            evaluate(500,"coffee","SV-05",provider=lambda *a:{},executable="unused")
