"""
Unit tests for notification_processor Lambda — Part 4

Patching strategy:
- Patch 'serverless.functions.notification_processor.app.ses' directly
- boto3.client('ses') is called at module level so we patch
  the already-created client object, not boto3 itself
"""
import json
import unittest
from unittest.mock import patch, MagicMock


def make_notification_payload(client_email=None):
    return {
        'event': 'appointment.confirmation',
        'appointment': {
            'appointment_id': 'abc-123',
            'client_email': client_email,
        },
        'notification_type': 'email',
        'subject': 'Your appointment is confirmed',
        'body': 'Details here.',
    }


def make_sqs_event(payload):
    return {
        'Records': [
            {
                'messageId': 'test-id',
                'body': json.dumps(payload),
            }
        ]
    }


class TestProcessRecord(unittest.TestCase):

    def setUp(self):
        import serverless.functions.notification_processor.app as app
        self.app = app

    def test_skips_when_no_email(self):
        """
        Missing email should skip silently.
        Not every appointment has an email — skip, don't crash.
        """
        record = {
            'messageId': 'test-id',
            'body': json.dumps(make_notification_payload(client_email=None))
        }
        # Patch ses so no real AWS call is made
        with patch.object(self.app, 'ses') as mock_ses:
            self.app.process_record(record)
            mock_ses.send_email.assert_not_called()

    def test_sends_email_when_address_present(self):
        """Valid email should trigger SES send_email"""
        record = {
            'messageId': 'test-id',
            'body': json.dumps(
                make_notification_payload(client_email='client@test.com')
            )
        }
        with patch.object(self.app, 'ses') as mock_ses:
            self.app.process_record(record)
            mock_ses.send_email.assert_called_once()

    def test_handles_sns_envelope_wrapping(self):
        """
        SNS wraps the message in an envelope when delivering to SQS.
        The processor must unwrap it before reading the payload.
        """
        inner = make_notification_payload(client_email=None)
        sns_envelope = {
            'Type': 'Notification',
            'Message': json.dumps(inner),
        }
        record = {
            'messageId': 'test-id',
            'body': json.dumps(sns_envelope)
        }
        with patch.object(self.app, 'ses'):
            # Should not raise — envelope handled correctly
            self.app.process_record(record)


class TestLambdaHandlerReRaise(unittest.TestCase):
    """
    SQS consumers MUST re-raise exceptions.
    Swallowing them causes silent message loss —
    SQS marks the message as processed and discards it.
    """

    def setUp(self):
        import serverless.functions.notification_processor.app as app
        self.app = app

    def test_reraises_on_unparseable_json(self):
        """Unparseable JSON body must cause re-raise for SQS retry"""
        event = {
            'Records': [
                {
                    'messageId': 'test-id',
                    'body': 'invalid json {{{',
                }
            ]
        }
        with patch.object(self.app, 'ses'):
            with self.assertRaises(Exception):
                self.app.lambda_handler(event, {})


if __name__ == '__main__':
    unittest.main()