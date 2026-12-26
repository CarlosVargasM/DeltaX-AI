import unittest

from models.forecasting.run import month_label
from validation.territorial_benchmark import benchmark, join, last_complete_run, summary


def rows(count, skip=()):
    return [{'month': month_label(24276 + i), 'value': i % 12 / 10} for i in range(count) if i not in skip]


def reader(series):
    return lambda ident, variable: (series[ident], {'source': 'fixture', 'geometry_sha256': 'x'})


class TerritorialBenchmarkTests(unittest.TestCase):
    def run_models(self, series, models):
        return benchmark(list(series), 'ndvi_mean', models, 6, 3, 24, reader(series))

    def test_only_the_stretch_after_a_gap_is_used(self):
        self.assertEqual(len(last_complete_run(rows(40, skip=(9,)))), 30)

    def test_folds_hide_different_months_and_short_series_are_explained(self):
        data = self.run_models({'A': rows(36), 'B': rows(20)}, ['persistence', 'seasonal_naive'])
        self.assertEqual([f['train_months'] for f in data['territories']['A']['folds']], [30, 24])
        self.assertIn('20 consecutive months', data['excluded']['B'])
        self.assertAlmostEqual(summary(data)['seasonal_naive']['mean_mae'], 0)

    def test_parts_are_joined_only_over_the_same_series(self):
        one, two = (self.run_models({'A': rows(36)}, [m]) for m in ('seasonal_naive', 'persistence'))
        self.assertEqual(summary(join([one, two]))['persistence']['cases'], 2)
        with self.assertRaises(ValueError):
            join([self.run_models({'A': rows(36)}, ['persistence']), self.run_models({'B': rows(36)}, ['persistence'])])


if __name__ == '__main__':
    unittest.main()
