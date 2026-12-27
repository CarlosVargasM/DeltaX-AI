import csv,hashlib,io,json,tempfile,unittest,zipfile
from datetime import date,timedelta
from pathlib import Path
from calculators.coffee_scientific import calculate,evaluate


class TestCoffeeCalculators(unittest.TestCase):
    def fixture(self,root,model):
        p=Path(root)/'native.zip'
        start=date(2025,1,1)
        weather='cell.csv';prefix=model.lower()+'/cell/shade/'
        s=io.StringIO()
        fields=['date','GPP','NPP'] if model=='DynACof' else ['date','C_f','CT_f','Csoil_f']
        w=csv.DictWriter(s,fieldnames=fields);w.writeheader()
        for i in range(366):
            row={'date':(start+timedelta(days=i)).isoformat()}
            row.update({'GPP':1,'NPP':.5} if model=='DynACof' else {'C_f':i/365,'CT_f':0,'Csoil_f':2})
            w.writerow(row)
        raw=s.getvalue().encode()
        with zipfile.ZipFile(p,'w') as z:
            z.writestr(prefix+'daily.csv',raw)
            if model=='CAF2021':
                z.writestr(prefix+'units.csv','variable,unit\nC_f,(kgC m-2)\nCT_f,(kgC m-2)\nCsoil_f,(kgC m-2)\n')
        manifest={'territory':'TEST','artifact_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
                  'results':[{'weather':weather,'scenario':'shade','days':366,'daily_csv_sha256':hashlib.sha256(raw).hexdigest()}],
                  'artifact_id':1,'execution_run':1,'original_revision':'fixture','scope':'synthetic contract'}
        return {'artifact':p,'manifest':manifest}

    def test_gpp_and_npp_are_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(tmp,'DynACof')
            rows=calculate('DynACof',2,'TEST',year=2025,provider=lambda *x:f)
            self.assertAlmostEqual(rows[0]['minimum'],365*2*.01*44/12)
            self.assertAlmostEqual(rows[1]['minimum'],365*2*.01*44/12*.5)

    def test_caf_uses_annual_difference(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(tmp,'CAF2021')
            rows=calculate('CAF2021',2,'TEST',year=2025,provider=lambda *x:f)
            self.assertAlmostEqual(rows[0]['minimum'],2*10*44/12)

    def test_reject_unverified_and_wrong_territory(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(tmp,'DynACof')
            with self.assertRaisesRegex(ValueError,'different territory'):
                calculate('DynACof',1,'OTHER',year=2025,provider=lambda *x:f)
            f['manifest']['artifact_sha256']='wrong'
            with self.assertRaisesRegex(ValueError,'digest'):
                calculate('DynACof',1,'TEST',year=2025,provider=lambda *x:f)

if __name__=='__main__':unittest.main()
