import os
import unittest
from pathlib import Path

from calculators import threepg, scientific


class ThreePGTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("DELTAX_3PG_SOURCE"),"Pinned 3-PG2Py checkout required")
    def test_original(self):
        result,evidence=scientific.evaluate("3-PG",mode="reference",
                            upstream=Path(os.environ["DELTAX_3PG_SOURCE"]))
        self.assertEqual(evidence["numeric_checks"],36)
        self.assertLess(evidence["max_absolute_difference"],1e-9)
        self.assertAlmostEqual(result["value"],8.812285963575277,places=10)
        self.assertEqual(result["unit"],"m³/ha/año")
        self.assertEqual(evidence["sites"]["Site2"]["monthly_rows"],596)

    @unittest.skipUnless(os.environ.get("DELTAX_3PG_SOURCE"),"Pinned 3-PG2Py checkout required")
    def test_internally_resolved_site(self):
        upstream=Path(os.environ["DELTAX_3PG_SOURCE"])
        def provider(model,crop,location):
            return {"scope":"Original site arithmetic test, not regional data",
                    "provenance":"Published workbook fixture","upstream":upstream,
                    "workbook":upstream/"Data"/"3PGxl_Parameters.xls",
                    "site_fractions":{"Site1":1.0},"end_age":50}
        result=scientific.calculate("3-PG",500,"forest","original example",
                                    mode="territorial",provider=provider)
        self.assertAlmostEqual(result["value"],4406.1429817876385,places=8)
        self.assertEqual(result["unit"],"m³/año")

    def test_no_invented_provenance(self):
        with self.assertRaises(ValueError):
            threepg.evaluate(500,"café","El Salvador",provider=lambda *a:{})
