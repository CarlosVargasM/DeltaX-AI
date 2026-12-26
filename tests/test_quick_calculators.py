import json
import unittest
from calculators.quick import calculate, catalog, resolve_and_calculate, soil
from integrations.soilgrids import profile

def archive():
    props={'phh2o':'pH','soc':'g/kg','bdod':'kg/dm3','sand':'%','silt':'%','clay':'%','cec':'cmol(c)/kg'}
    def row(ident,value):
        return {'id':ident,'status':'available' if value is not None else 'no_soilgrids_value_at_point',
                'latitude':1,'longitude':2,'values':{p:[[value,value,value]] for p in props}}
    return json.dumps({'schema':1,'source':'ISRIC SoilGrids 2.0','statistics':['mean','Q0.05','Q0.95'],
       'depths_cm':['0-5'],'properties':{p:{'unit':u} for p,u in props.items()},
       'territories':[row('A',10),row('B',None)],'retrieved_at':'test','nature':'predicted',
       'resolution_m':250,'license':'CC BY 4.0'})

class QuickTests(unittest.TestCase):
    def test_ten_calculators(self):
        cases={'production':(500,2,1000),'revenue':(1000,5,5000),
               'margin':(5000,2000,3000),'water_productivity':(1000,500,2),
               'water_volume':(10,20,2000),'ndvi':(.7,.3,.4),
               'annual_carbon_change':(10,13,11),'emissions':(100,2,200),
               'expected_loss':(1000,15,150),'food_supply':(100,5,20)}
        self.assertEqual(len(catalog()),len(cases))
        for key,(first,second,value) in cases.items():
            with self.subTest(key=key):
                result=calculate(key,first,second)
                self.assertAlmostEqual(result['value'],value)
                self.assertEqual(set(result),{'metric','value','unit'})
        self.assertTrue(all(len(x['inputs'])==2 for x in catalog()))
    def test_invalid_physical_input(self):
        for args in [('production',-1,2),('water_productivity',1,0),
                     ('expected_loss',1,101),('ndvi',0,0),('emissions',1,float('nan'))]:
            with self.assertRaises(ValueError):
                calculate(*args)
    def test_negative_carbon_change_is_not_capture(self):
        self.assertLess(calculate('annual_carbon_change',10,8)['value'],0)
    def test_resolver(self):
        self.assertEqual(resolve_and_calculate('production',500,'coffee','SV',
           resolver=lambda *a:{'source':'test fixture','first':a[1],'second':2})['value'],1000)
        with self.assertRaises(ValueError):
            resolve_and_calculate('production',500,'coffee','SV',resolver=lambda *a:{})
    def test_shared_soil_profile_and_demo(self):
        loader=lambda source:archive()
        data=profile('A',loader=loader)
        self.assertEqual(data['properties']['soc']['values'][0]['mean'],10)
        self.assertEqual(soil('A','soc',loader=loader)['value'],10)
        self.assertIsNone(soil('B','soc',loader=loader)['value'])
        with self.assertRaises(ValueError):
            profile('UNKNOWN',loader=loader)

class SimpleForecastTests(unittest.TestCase):
    def test_real_baseline_dispatch_with_supplied_series(self):
        from calculators.quick import forecast
        data={'schema':'deltax.territorial-stock/1','territory':{'id':'T','geometry_sha256':'test'},
              'interpretation':'test','months':[{'month':'2026-01','ndvi_mean':.3,'status':'calculated','partial':False},
              {'month':'2026-02','ndvi_mean':.4,'status':'calculated','partial':False}]}
        result=forecast('T','ndvi_mean',2,model='persistence',loader=lambda path:json.dumps(data))
        self.assertEqual(result,{'metric':'ndvi_mean','values':{'2026-03':.4,'2026-04':.4},'unit':'1'})
