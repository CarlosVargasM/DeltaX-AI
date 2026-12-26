import hashlib,json,unittest
from calculators.automatic import calculate,evaluate
from integrations.agricultural import SharedSources,FIN,MASTER,STOCK
from integrations.soilgrids import SOURCE

def fixture():
    digest='abc'
    market=b'date,commodity,unit,priceflag,pricetype,currency,price,market_id,market\n2024-01-15,Maize (white),50 KG,actual,Wholesale,USD,25,1,A\n2024-01-15,Maize (white),KG,actual,Retail,USD,10,1,A\n'
    crop={'schema':'deltax.faostat-crops/1','source_sha256':digest,'area_m49':'222','items':{'656':{'name':'Coffee, green','observations':[{'year':2023,'harvested_area_ha':100,'production_t':20},{'year':2024,'harvested_area_ha':100,'production_t':30}]}}}
    price={'schema':'deltax.faostat-producer-prices/1','source_sha256':digest,'area_m49':'222','items':{'656':{'5532':[{'year':2023,'currency':'USD','value':2000}]}}}
    mapping={
        MASTER:[{'id':'SV-X','name':'Cooperativa de prueba','country':'SV'}],
        FIN+'faostat-crops/index.json':{'schema':crop['schema'],'source':'fixture','source_sha256':digest,'countries':{'222':{'file':'222.json'}}},
        FIN+'faostat-crops/222.json':crop,
        FIN+'faostat-producer-prices/index.json':{'schema':price['schema'],'source_sha256':digest,'countries':{'222':{'file':'222.json'}}},
        FIN+'faostat-producer-prices/222.json':price,
        FIN+'wfp/index.json':{'schema':'deltax.wfp-food-prices/1','countries':{'El Salvador':{'file':'slv.csv','sha256':hashlib.sha256(market).hexdigest()}}},
        FIN+'wfp/slv.csv':market,
        STOCK+'index.json':[{'id':'SV-X','latest':{'month':'2024-01','partial':False,'ndvi_mean':.8,'biomass_t_ha':20}}],
    }
    return SharedSources(loader=lambda url:mapping[url] if isinstance(mapping[url],bytes) else json.dumps(mapping[url]))

class AutomaticTests(unittest.TestCase):
    def test_production_resolved_from_crop_and_territory(self):
        s=fixture()
        result=calculate('production',500,'café','Cooperativa de prueba',sources=s)
        self.assertEqual(result['value'],150)
        self.assertEqual(set(result),{'metric','value','unit'})
        self.assertIn('2024',result['metric'])
    def test_bands_and_same_year_revenue(self):
        s=fixture()
        b=calculate('production_bands',500,'cafe','SV',sources=s)
        self.assertEqual((b['minimum'],b['average'],b['maximum']),(100,125,150))
        r=calculate('producer_revenue',500,'cafe','SV',sources=s)
        self.assertEqual(r['value'],200000)
        self.assertIn('2023',r['metric'])
    def test_market_price_and_value(self):
        s=fixture()
        self.assertEqual(calculate('market_price','maíz blanco','El Salvador',sources=s)['value'],.5)
        self.assertEqual(calculate('market_value',200,'maíz blanco','SV',sources=s)['value'],100)
    def test_territorial_metrics(self):
        s=fixture()
        self.assertEqual(calculate('vegetation','SV-X',sources=s)['value'],.8)
        self.assertEqual(calculate('biomass','SV-X',sources=s)['value'],20)
    def test_no_substitution(self):
        with self.assertRaises(ValueError):
            calculate('production',500,'cacao','SV',sources=fixture())
    def test_missing_price_not_filled_by_market_price(self):
        s=fixture()
        data=json.loads(s.raw(FIN+'faostat-producer-prices/222.json'))
        data['items']={}
        s.cache[FIN+'faostat-producer-prices/222.json']=json.dumps(data).encode()
        with self.assertRaises(ValueError):
            calculate('producer_revenue',500,'cafe','SV',sources=s)
    def test_annual_forecast_horizon(self):
        got=[]
        def adapter(history,horizon):
            got.append((history,horizon))
            return {'point':[.4]*horizon}
        result=calculate('production_forecast',500,'coffee','SV',sources=fixture(),
                         target_year=2027,forecast_adapter=adapter)
        self.assertEqual(got,[([.2,.3],3)])
        self.assertEqual(result['value'],200)
