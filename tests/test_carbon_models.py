import unittest
from calculators.carbon_models import *
class CarbonTests(unittest.TestCase):
    def test_icbm_original(self):
        v,a=reference("ICBM")
        self.assertEqual(len(a["runs"]),8)
        self.assertTrue(all(x["passed"] for x in a["checks"].values()))
    def test_icbm_integrator(self):
        from scipy.integrate import solve_ivp
        y,o,i,h,r=.3,4.11,.285,.125,1.
        result=solve_ivp(lambda t,x: [i-.8*r*x[0],h*.8*r*x[0]-.00605*r*x[1]],(0,20),(y,o),rtol=1e-11,atol=1e-12)
        for a,b in zip(icbm_step(y,o,i,h,r,years=20),result.y[:,-1]):
            self.assertAlmostEqual(a,b,places=9)
    def test_invest_original(self):
        v,a=reference("InVEST")
        self.assertAlmostEqual(v["value"],-.58)
        self.assertTrue(all(x["passed"] for x in a["checks"].values()))
    def test_invest_requires_all_pools(self):
        with self.assertRaises(KeyError):
            invest_carbon({1:{"c_above":1}},{1:1})
    def test_reject_unequal_area(self):
        with self.assertRaises(ValueError):
            invest_carbon({1:dict.fromkeys(POOLS,1)},{1:1},{1:2})
    def test_reject_missing_provenance(self):
        with self.assertRaises(ValueError):
            calculate("ICBM",500,"coffee","SV-05",provider=lambda *a:{"inputs":{}})
if __name__=="__main__":
    unittest.main()
