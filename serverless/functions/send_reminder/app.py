import json
import logging
import boto3
import os
from datetime import datetime, timedelta

logger = logging.getLogger()
logger.setLevel(logging.INFO)

ses = boto3.client('ses', region_name='eu-west-1')
sender_email = os.environ.get('SENDER_EMAIL', 'noreply@gardening.com')


def lambda_handler(event, context):
    """
    Triggered by SQS ReminderQueue.
    Sends appointment reminder email to client.

    Re-raises exceptions so SQS retries failed records.
    After maxReceiveCount retries, message moves to DLQ.
    """
    for record in event['Records']:
        try:
            process_record(record)
        except Exception as e:
            logger.error(json.dumps({
                'event': 'reminder_failed',
                'error': str(e),
                'message_id': record.get('messageId'),
            }), exc_info=True)
            raise  # re-raise — tells SQS this message failed, trigger retry

    return {'statusCode': 200}


def process_record(record):
    """Process a single SQS message"""
    body = json.loads(record['body'])
    appointment = body.get('appointment', {})

    appointment_id = appointment.get('appointment_id')
    client_email = appointment.get('client_email')
    client_name = appointment.get('client_name', 'Valued Customer')
    scheduled_date = appointment.get('scheduled_date')
    service_name = appointment.get('service_name', 'gardening service')

    # Skip if no email — log and move on, don't fail the batch
    if not client_email:
        logger.warning(json.dumps({
            'event': 'reminder_skipped_no_email',
            'appointment_id': appointment_id,
        }))
        return

    send_reminder_email(
        to_email=client_email,
        client_name=client_name,
        appointment_id=appointment_id,
        scheduled_date=scheduled_date,
        service_name=service_name,
    )

    logger.info(json.dumps({
        'event': 'reminder_sent',
        'appointment_id': appointment_id,
        'client_email': client_email,
    }))


def send_reminder_email(
    to_email,
    client_name,
    appointment_id,
    scheduled_date,
    service_name
):
    """Send reminder email via AWS SES"""

    # Format date for human readability
    try:
        dt = datetime.fromisoformat(scheduled_date)
        formatted_date = dt.strftime('%A %d %B %Y at %I:%M %p')
    except (ValueError, TypeError):
        formatted_date = scheduled_date

    subject = f"Reminder: Your {service_name} appointment tomorrow"

    body_text = f"""
Dear {client_name},

This is a friendly reminder about your upcoming appointment.

Service:  {service_name}
Date:     {formatted_date}
Ref:      {appointment_id}

Please ensure access to your garden is available at the scheduled time.

If you need to reschedule, please contact us as soon as possible.

Kind regards,
The Gardening Team
    """.strip()

    ses.send_email(
        Source=sender_email,
        Destination={
            'ToAddresses': [to_email]
        },
        Message={
            'Subject': {
                'Data': subject,
                'Charset': 'UTF-8',
            },
            'Body': {
                'Text': {
                    'Data': body_text,
                    'Charset': 'UTF-8',
                }
            }
        }
    )