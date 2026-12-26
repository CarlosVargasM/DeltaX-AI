import json,unittest
from calculators.automatic import calculate,evaluate
from integrations.agricultural import FIN
from integrations.impact import vpd_from_temperature
from test_automatic_calculators import fixture

class ImpactTests(unittest.TestCase):
    def test_risk_is_variability_not_probability(self):
        r=calculate('yield_risk','cafe','SV',sources=fixture())
        self.assertAlmostEqual(r['value'],20)
        self.assertIn('Variabilidad',r['metric'])
    def test_cost_first_year_and_country(self):
        s=fixture()
        s.cache[FIN+'mida-cost-reference.json']=json.dumps({'schema':'deltax.mida-cost-reference/1','country_m49':'591','currency':'PAB','artifact_sha256':'fixture','rows':[
            {'crop':'café','basis':'establishment_years','period':'2026-2027','cost_pab_ha_by_year':[100,1]},
            {'crop':'café','basis':'establishment_years','period':'2026-2027','cost_pab_ha_by_year':[200,1]}]}).encode()
        r=calculate('cost',5,'café','PA',sources=s)
        self.assertEqual((r['minimum'],r['maximum']),(500,1000))
        self.assertIn('primer año',r['metric'])
        with self.assertRaises(ValueError):calculate('cost',5,'café','SV',sources=s)
    def test_nitrogen_component(self):
        r,meta=evaluate('nitrogen_emissions',10,100)
        self.assertAlmostEqual(r['value'],4.29)
        self.assertAlmostEqual(meta['N2O_kg'],15.714285714285714)
    def test_vpd_formula(self):
        self.assertAlmostEqual(vpd_from_temperature(25,25),0)
        self.assertGreater(vpd_from_temperature(30,20),1)
        with self.assertRaises(ValueError):vpd_from_temperature(20,30)

if __name__=='__main__':unittest.main()
