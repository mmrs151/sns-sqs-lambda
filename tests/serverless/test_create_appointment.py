"""
Unit tests for create_appointment Lambda — Part 3

Tests:
- Request body parsing
- Appointment validation
- Response structure
- Lambda handler error handling
"""
import json
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta


def future_date():
    return (datetime.utcnow() + timedelta(days=7)).isoformat()


def past_date():
    return (datetime.utcnow() - timedelta(days=7)).isoformat()


def make_api_event(body):
    return {'body': json.dumps(body)}


class TestParseBody(unittest.TestCase):

    def setUp(self):
        import serverless.functions.create_appointment.app as app
        self.app = app

    def test_valid_json_parses_correctly(self):
        event = make_api_event({'client_id': 'client-123'})
        result = self.app.parse_body(event)
        self.assertEqual(result['client_id'], 'client-123')

    def test_invalid_json_raises_validation_error(self):
        event = {'body': 'not-valid-json'}
        with self.assertRaises(self.app.ValidationError):
            self.app.parse_body(event)

    def test_none_body_returns_empty_dict(self):
        event = {'body': None}
        result = self.app.parse_body(event)
        self.assertEqual(result, {})

    def test_empty_string_body_returns_empty_dict(self):
        event = {'body': '{}'}
        result = self.app.parse_body(event)
        self.assertEqual(result, {})


class TestValidateAppointment(unittest.TestCase):

    def setUp(self):
        import serverless.functions.create_appointment.app as app
        self.app = app

    def test_valid_appointment_passes(self):
        body = {
            'client_id': 'client-123',
            'service_id': 'service-456',
            'scheduled_date': future_date(),
        }
        self.app.validate_appointment(body)  # should not raise

    def test_missing_client_id_raises(self):
        body = {
            'service_id': 'service-456',
            'scheduled_date': future_date(),
        }
        with self.assertRaises(self.app.ValidationError) as ctx:
            self.app.validate_appointment(body)
        self.assertIn('client_id', str(ctx.exception))

    def test_missing_service_id_raises(self):
        body = {
            'client_id': 'client-123',
            'scheduled_date': future_date(),
        }
        with self.assertRaises(self.app.ValidationError) as ctx:
            self.app.validate_appointment(body)
        self.assertIn('service_id', str(ctx.exception))

    def test_missing_scheduled_date_raises(self):
        body = {
            'client_id': 'client-123',
            'service_id': 'service-456',
        }
        with self.assertRaises(self.app.ValidationError):
            self.app.validate_appointment(body)

    def test_past_date_raises(self):
        body = {
            'client_id': 'client-123',
            'service_id': 'service-456',
            'scheduled_date': past_date(),
        }
        with self.assertRaises(self.app.ValidationError) as ctx:
            self.app.validate_appointment(body)
        self.assertIn('future', str(ctx.exception))

    def test_invalid_date_format_raises(self):
        body = {
            'client_id': 'client-123',
            'service_id': 'service-456',
            'scheduled_date': '15/03/2024',  # wrong format
        }
        with self.assertRaises(self.app.ValidationError) as ctx:
            self.app.validate_appointment(body)
        self.assertIn('ISO 8601', str(ctx.exception))

    def test_notes_field_is_optional(self):
        body = {
            'client_id': 'client-123',
            'service_id': 'service-456',
            'scheduled_date': future_date(),
            # no notes field
        }
        self.app.validate_appointment(body)  # should not raise


class TestResponseHelper(unittest.TestCase):

    def setUp(self):
        import serverless.functions.create_appointment.app as app
        self.app = app

    def test_response_has_correct_status_code(self):
        result = self.app.response(201, {'key': 'value'})
        self.assertEqual(result['statusCode'], 201)

    def test_response_body_is_json_string(self):
        result = self.app.response(200, {'key': 'value'})
        parsed = json.loads(result['body'])
        self.assertEqual(parsed['key'], 'value')

    def test_response_has_content_type_header(self):
        result = self.app.response(200, {})
        self.assertEqual(
            result['headers']['Content-Type'],
            'application/json'
        )

    def test_response_has_cors_header(self):
        result = self.app.response(200, {})
        self.assertIn('Access-Control-Allow-Origin', result['headers'])

    def test_response_500_structure(self):
        result = self.app.response(500, {'error': 'Internal server error'})
        self.assertEqual(result['statusCode'], 500)
        body = json.loads(result['body'])
        self.assertIn('error', body)


class TestLambdaHandler(unittest.TestCase):

    def setUp(self):
        import serverless.functions.create_appointment.app as app
        self.app = app

    @patch('boto3.resource')
    @patch('boto3.client')
    def test_returns_400_on_missing_fields(
        self, mock_client, mock_resource
    ):
        event = make_api_event({'client_id': 'only-this'})
        result = self.app.lambda_handler(event, {})
        self.assertEqual(result['statusCode'], 400)

    @patch('boto3.resource')
    @patch('boto3.client')
    def test_returns_400_on_bad_json(
        self, mock_client, mock_resource
    ):
        event = {'body': '{bad json}'}
        result = self.app.lambda_handler(event, {})
        self.assertEqual(result['statusCode'], 400)

    @patch('boto3.resource')
    @patch('boto3.client')
    def test_returns_400_on_past_date(
        self, mock_client, mock_resource
    ):
        event = make_api_event({
            'client_id': 'client-123',
            'service_id': 'service-456',
            'scheduled_date': past_date(),
        })
        result = self.app.lambda_handler(event, {})
        self.assertEqual(result['statusCode'], 400)


if __name__ == '__main__':
    unittest.main()