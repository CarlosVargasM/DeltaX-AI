import unittest
from importlib.util import find_spec
from calculators import cbm,climate_impact,oasis

class NativeModelTests(unittest.TestCase):
    @unittest.skipUnless(find_spec("libcbm"),"libcbm native environment not installed")
    def test_cbm_original(self):
        v,e=cbm.reference()
        self.assertEqual(e["rows"],40401)
        self.assertLess(e["max_abs_error_t_C"],1e-4)
        self.assertEqual(v["unit"],"t CO₂/año")
    @unittest.skipUnless(find_spec("climada"),"CLIMADA native environment not installed")
    def test_climada_original(self):
        v,e=climate_impact.reference()
        self.assertAlmostEqual(e["synthetic_fixture"]["actual_aggregate"],50)
        self.assertEqual(e["demo"]["events"],216)
        self.assertEqual(v["unit"],"USD/año")
    @unittest.skipUnless(find_spec("oasislmf"),"Oasis native environment not installed")
    def test_oasis_original(self):
        v,e=oasis.reference()
        self.assertEqual(v["value"],500)
        self.assertEqual(len(e["results"]),2)
    def test_provenance_required(self):
        for module in (cbm,climate_impact,oasis):
            with self.assertRaises(ValueError):
                module.evaluate(500,"café","SV-05",provider=lambda *a:{})
