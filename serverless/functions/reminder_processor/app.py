import json
import logging
import boto3
import os
from datetime import datetime, timedelta
from boto3.dynamodb.conditions import Key, Attr

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')

appointments_table = dynamodb.Table(os.environ['APPOINTMENTS_TABLE'])
reminder_due_topic = os.environ.get('REMINDER_DUE_TOPIC_ARN', '')


def lambda_handler(event, context):
    """
    Triggered by CloudWatch Events schedule — daily at 9am UTC.
    NOT triggered by SQS — this is a cron job, not an event consumer.

    Responsibilities:
    - Find all appointments scheduled for tomorrow
    - Publish reminder-due event for each one
    - Notification processor handles the actual sending
    """
    try:
        # Calculate tomorrow's date
        tomorrow = (datetime.utcnow() + timedelta(days=1)).strftime('%Y-%m-%d')

        logger.info(json.dumps({
            'event': 'reminder_job_started',
            'target_date': tomorrow,
        }))

        # Find all appointments for tomorrow
        appointments = find_tomorrows_appointments(tomorrow)

        logger.info(json.dumps({
            'event': 'appointments_found',
            'count': len(appointments),
            'target_date': tomorrow,
        }))

        # Publish reminder event for each appointment
        sent = 0
        skipped = 0

        for appointment in appointments:
            if should_send_reminder(appointment):
                publish_reminder(appointment)
                sent += 1
            else:
                skipped += 1

        logger.info(json.dumps({
            'event': 'reminder_job_completed',
            'sent': sent,
            'skipped': skipped,
            'target_date': tomorrow,
        }))

        return {
            'statusCode': 200,
            'body': json.dumps({
                'sent': sent,
                'skipped': skipped,
            })
        }

    except Exception as e:
        logger.error(json.dumps({
            'event': 'reminder_job_failed',
            'error': str(e),
        }), exc_info=True)
        raise


def find_tomorrows_appointments(date_str):
    """
    Find all active appointments scheduled for tomorrow.
    Scans with date filter — runs once per day so cost is acceptable.
    In production: add a date GSI for efficiency at scale.
    """
    response = appointments_table.scan(
        FilterExpression=(
            Attr('scheduled_date').begins_with(date_str) &
            Attr('status').is_in(['scheduled', 'confirmed'])
        )
    )
    return response.get('Items', [])


def should_send_reminder(appointment):
    """
    Determine if a reminder should be sent.
    Skip cancelled, completed, or weather_review appointments.
    """
    skip_statuses = {
        'cancelled',
        'completed',
        'weather_review',
        'needs_reassignment',
        'in_progress',
    }
    return appointment.get('status') not in skip_statuses


def publish_reminder(appointment):
    """Publish reminder-due event to SNS"""
    sns.publish(
        TopicArn=reminder_due_topic,
        Message=json.dumps({
            'event': 'reminder.due',
            'appointment': appointment,
            'notification_type': 'email',
            'subject': 'Reminder: Your gardening appointment tomorrow',
            'body': (
                f"This is a reminder for your appointment "
                f"on {appointment.get('scheduled_date', '')}.\n\n"
                f"Please ensure access to your garden is available."
            ),
        }),
        MessageAttributes={
            'event_type': {
                'DataType': 'String',
                'StringValue': 'reminder.due'
            }
        }
    )

    logger.info(json.dumps({
        'event': 'reminder_published',
        'appointment_id': appointment.get('appointment_id'),
    }))