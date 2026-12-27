import unittest
from unittest.mock import patch
from calculators import scientific as c


class Source:
    def crop_record(self, crop, location):
        return {'annual': {2022:{'yield_t_ha':1},2023:{'yield_t_ha':2},
                           2024:{'yield_t_ha':3}}, 'source':'shared-source',
                'source_sha256':'abc','name':crop,'country':location}


class TestScientificCalculators(unittest.TestCase):
    def test_native_models_selected_independently(self):
        with patch.object(c, '_predict', return_value={'point':[4,5]}) as predict:
            for model in c.FORECAST_MODELS:
                r, meta = c.evaluate(model, 500, 'cafe', 'El Salvador', sources=Source(), year=2026)
                self.assertEqual(r['value'],2500)
                self.assertEqual(r['unit'],'t')
                self.assertEqual(meta['model'],model)
                predict.assert_called_with(model,[1,2,3],2,'2022','Y',False)

    def test_no_silent_substitute(self):
        with patch.object(c, '_predict', side_effect=RuntimeError('missing checkpoint')):
            with self.assertRaisesRegex(RuntimeError,'missing checkpoint'):
                c.calculate('TimesFM 2.5', 500,'cafe','El Salvador',sources=Source(),year=2025)

    def test_no_negative_yield(self):
        with patch.object(c, '_predict', return_value={'point':[-1]}):
            with self.assertRaisesRegex(ValueError,'negative'):
                c.calculate('Lag-Llama', 500,'cafe','El Salvador',sources=Source(),year=2025)

    def test_no_unattributed_process_data(self):
        with self.assertRaisesRegex(ValueError,'provenance'):
            c.evaluate('RothC_Py',500,'cafe','SV-05',mode='territorial',
                       provider=lambda *args:{'inputs':{},'provenance':None})

    def test_reference_model_dispatch(self):
        with patch.object(c,'reference', return_value={'outputs':{'year':{'final_soc_t_C_ha':38.19}}}):
            r = c.calculate('RothC_Py',mode='reference',upstream='/path')
            self.assertEqual(r['value'],38.19)
            self.assertEqual(r['unit'],'t C/ha')

    def test_unknown_is_not_implemented(self):
        with self.assertRaises(ValueError):
            c.calculate('CENTURY',500,'cafe','El Salvador')

    def test_bad_area(self):
        with self.assertRaises(ValueError):
            c.calculate('Moirai 2.0 small',0,'cafe','El Salvador',sources=Source(),year=2025)


if __name__ == '__main__':
    unittest.main()
