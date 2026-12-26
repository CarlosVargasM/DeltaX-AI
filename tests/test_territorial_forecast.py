import unittest

from integrations.territorial_forecast import forecast
from models.forecasting.run import month_label


def reader(series):
    return lambda ident, variable: ([{'month': month_label(24276 + i), 'value': i % 12 / 10} for i in range(series[ident])],
                                    {'source': 'fixture', 'geometry_sha256': 'x', 'unit': '1'})


class TerritorialForecastTests(unittest.TestCase):
    def test_next_months_follow_the_series_and_short_ones_are_explained(self):
        data = forecast(['A', 'B'], 'ndvi_mean', 3, 24, ['seasonal_naive'], reader({'A': 26, 'B': 20}))
        self.assertEqual(data['territories']['A']['forecast']['seasonal_naive'],
                         {month_label(24276 + 26 + i): (2 + i) / 10 for i in range(3)})
        self.assertIn('20 consecutive months', data['excluded']['B'])

    def test_a_model_that_fails_is_not_published(self):
        with self.assertRaises(RuntimeError):
            forecast(['A'], 'ndvi_mean', 3, 24, ['not a model'], reader({'A': 26}))


if __name__ == '__main__':
    unittest.main()
