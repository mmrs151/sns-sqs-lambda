"""
Unit tests for check_weather Lambda — Part 3

Patching strategy:
- Patch 'serverless.functions.check_weather.app.sns' directly
- boto3.client('sns') runs at module level so we patch
  the already-created client, not boto3 itself
"""
import json
import unittest
from unittest.mock import patch, MagicMock


class TestIsBadWeather(unittest.TestCase):

    def setUp(self):
        import serverless.functions.check_weather.app as app
        self.app = app

    def test_rain_is_bad_weather(self):
        conditions = {'rain': True, 'wind_speed': 10, 'temperature': 15}
        self.assertTrue(self.app.is_bad_weather(conditions))

    def test_high_wind_is_bad_weather(self):
        conditions = {'rain': False, 'wind_speed': 60, 'temperature': 15}
        self.assertTrue(self.app.is_bad_weather(conditions))

    def test_freezing_temperature_is_bad_weather(self):
        conditions = {'rain': False, 'wind_speed': 10, 'temperature': 1}
        self.assertTrue(self.app.is_bad_weather(conditions))

    def test_good_conditions_not_bad_weather(self):
        conditions = {'rain': False, 'wind_speed': 20, 'temperature': 18}
        self.assertFalse(self.app.is_bad_weather(conditions))

    def test_borderline_wind_not_bad(self):
        """Wind exactly at threshold — not over it"""
        conditions = {'rain': False, 'wind_speed': 50, 'temperature': 15}
        self.assertFalse(self.app.is_bad_weather(conditions))

    def test_wind_just_over_threshold_is_bad(self):
        conditions = {'rain': False, 'wind_speed': 51, 'temperature': 15}
        self.assertTrue(self.app.is_bad_weather(conditions))

    def test_missing_rain_key_defaults_to_good(self):
        conditions = {'wind_speed': 10, 'temperature': 15}
        self.assertFalse(self.app.is_bad_weather(conditions))


class TestSafeDefault(unittest.TestCase):

    def setUp(self):
        import serverless.functions.check_weather.app as app
        self.app = app

    def test_safe_default_never_triggers_alert(self):
        """Weather API failure must never block appointments"""
        defaults = self.app.safe_default()
        self.assertFalse(self.app.is_bad_weather(defaults))

    def test_safe_default_has_required_keys(self):
        defaults = self.app.safe_default()
        self.assertIn('rain', defaults)
        self.assertIn('wind_speed', defaults)
        self.assertIn('temperature', defaults)

    def test_safe_default_rain_is_false(self):
        defaults = self.app.safe_default()
        self.assertFalse(defaults['rain'])


class TestGetWeather(unittest.TestCase):

    def setUp(self):
        import serverless.functions.check_weather.app as app
        self.app = app

    @patch('urllib.request.urlopen')
    def test_network_error_returns_safe_default(self, mock_urlopen):
        import urllib.error
        mock_urlopen.side_effect = urllib.error.URLError('timeout')
        result = self.app.get_weather('2024-03-15')
        self.assertFalse(self.app.is_bad_weather(result))

    @patch('urllib.request.urlopen')
    def test_unexpected_error_returns_safe_default(self, mock_urlopen):
        mock_urlopen.side_effect = Exception('unexpected')
        result = self.app.get_weather('2024-03-15')
        self.assertFalse(self.app.is_bad_weather(result))


class TestLambdaHandlerReRaise(unittest.TestCase):
    """
    SQS consumers MUST re-raise exceptions.
    If they swallow exceptions, SQS marks the message as
    processed and discards it — messages are silently lost.
    """

    def setUp(self):
        import serverless.functions.check_weather.app as app
        self.app = app

    def test_reraises_on_unparseable_json(self):
        """Unparseable JSON in SQS body must cause re-raise"""
        event = {
            'Records': [
                {
                    'messageId': 'test-id',
                    'body': 'invalid json {{{',
                }
            ]
        }
        with patch.object(self.app, 'sns'):
            with self.assertRaises(Exception):
                self.app.lambda_handler(event, {})


if __name__ == '__main__':
    unittest.main()