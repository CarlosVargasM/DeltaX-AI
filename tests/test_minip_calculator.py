import unittest
from datetime import date
from calculators import minip, scientific


class MINIPTests(unittest.TestCase):
    def test_published_reference(self):
        r,e=scientific.evaluate("MINIP",mode="reference")
        self.assertEqual(e["numeric_checks"],6)
        self.assertAlmostEqual(r["value"],895.6902534578279,places=8)
        self.assertEqual(r["unit"],"kg C/ha")
        self.assertAlmostEqual(e["box2_arithmetic"]["difference_kg_C_ha"],64)
        self.assertAlmostEqual(e["box2_arithmetic"]["recalculated_annual_input_using_printed_terms_kg_C_ha"],1991)

    def test_cohort_and_units(self):
        def provider(*args):
            return {"scope":"Test using reference straw parameters, not real territorial data",
                    "provenance":"Alterra 1726 test fixture",
                    "constant_conditions_confirmed":True,"start_date":"2025-01-01",
                    "end_date":"2026-01-01","cohorts":[{"application_date":"2025-01-01",
                    "initial_kg_C_ha":2000,"R":1.11,"S":.66}]}
        r=scientific.calculate("MINIP",500,"straw","reference",mode="territorial",provider=provider)
        self.assertAlmostEqual(r["value"],(minip.remaining(2000,1,1.11,.66)-2000)*.5)
        self.assertEqual(r["unit"],"t C/año")

    def test_anniversary_and_missing_inputs(self):
        self.assertEqual(minip.elapsed_years(date(2020,2,29),date(2021,2,28)),1)
        with self.assertRaises(ValueError):
            minip.evaluate(500,"café","El Salvador",provider=lambda *a:{})
        with self.assertRaises(ValueError):
            minip.remaining(1,1,1,1)
