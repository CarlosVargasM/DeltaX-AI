import json
import io
import unittest
from unittest import mock
from urllib.error import HTTPError

from integrations.territorial import monthly_series, territories
from models.forecasting.run import run


def month(label, value, status='calculated', partial=False):
    return {'month': label, 'status': status, 'partial': partial, 'ndvi_mean': value}


def loader(months):
    files = {'index.json': [{'id': 'T-1'}],
             'T-1.json': {'schema': 'deltax.territorial-stock/1', 'interpretation': 'fixture',
                          'territory': {'id': 'T-1', 'geometry_sha256': 'x'}, 'months': months}}
    return lambda name: json.dumps(files[name])


def forecast(rows, meta):
    return run(rows, territory='T-1', source=meta['source'], variable='ndvi_mean', unit=meta['unit'],
               start='2026-03', end='2026-04', models=['persistence'])


class TerritorialSeriesTests(unittest.TestCase):
    def test_partial_month_is_not_an_observation(self):
        source = loader([month('2026-01', .4), month('2026-02', .5), month('2026-03', .9, partial=True)])
        self.assertEqual(territories(source), ['T-1'])
        rows, meta = monthly_series('T-1', 'ndvi_mean', source)
        self.assertEqual([r['value'] for r in rows], [.4, .5])
        self.assertEqual(forecast(rows, meta)['results']['persistence']['monthly'], {'2026-03': .5, '2026-04': .5})

    def test_gap_is_rejected_and_not_filled(self):
        rows, meta = monthly_series('T-1', 'ndvi_mean', loader(
            [month('2025-12', .4), month('2026-01', None, 'no_data'), month('2026-02', .5)]))
        with self.assertRaisesRegex(ValueError, 'gaps'):
            forecast(rows, meta)

    def test_temporary_failure_is_retried_and_a_missing_file_is_not(self):
        def fail(code):
            return HTTPError('u', code, 'x', None, None)
        with mock.patch('integrations.territorial.time.sleep'), mock.patch('integrations.territorial.urlopen') as get:
            get.side_effect = [fail(503), io.BytesIO(b'[{"id": "T-1"}]')]
            self.assertEqual(territories(), ['T-1'])
            get.side_effect = fail(404)
            with self.assertRaises(HTTPError):
                territories()
            self.assertEqual(get.call_count, 3)

    def test_totals_and_foreign_series_are_rejected(self):
        with self.assertRaises(ValueError):
            monthly_series('T-1', 'biomass_t', loader([month('2026-01', .4)]))
        with self.assertRaises(ValueError):
            monthly_series('T-1', 'ndvi_mean', lambda name: json.dumps({'schema': 'other'}))


if __name__ == '__main__':
    unittest.main()
