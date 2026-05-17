import os
import sys

# ─────────────────────────────────────────────────────────────
# conftest.py — shared pytest configuration
# Loaded automatically by pytest before any test file
# Sets environment variables needed by all Lambda functions
# ─────────────────────────────────────────────────────────────

os.environ.setdefault('APPOINTMENTS_TABLE', 'appointments-test')
os.environ.setdefault('CLIENTS_TABLE', 'clients-test')
os.environ.setdefault('APPOINTMENT_CREATED_TOPIC_ARN', 'arn:aws:sns:eu-west-1:123:appointment-created')
os.environ.setdefault('OUTBOUND_NOTIFICATION_TOPIC_ARN', 'arn:aws:sns:eu-west-1:123:outbound-notification')
os.environ.setdefault('WEATHER_ALERT_TOPIC_ARN', 'arn:aws:sns:eu-west-1:123:weather-alert')
os.environ.setdefault('REMINDER_DUE_TOPIC_ARN', 'arn:aws:sns:eu-west-1:123:reminder-due')
os.environ.setdefault('WEATHER_API_KEY', 'test-api-key')
os.environ.setdefault('SENDER_EMAIL', 'test@test.com')
os.environ.setdefault('AWS_DEFAULT_REGION', 'eu-west-1')
os.environ.setdefault('AWS_ACCESS_KEY_ID', 'testing')
os.environ.setdefault('AWS_SECRET_ACCESS_KEY', 'testing')

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))