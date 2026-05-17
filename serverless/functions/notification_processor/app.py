import json
import logging
import boto3
import os

logger = logging.getLogger()
logger.setLevel(logging.INFO)

ses = boto3.client('ses', region_name='eu-west-1')
sender_email = os.environ.get('SENDER_EMAIL', 'noreply@gardening.com')


def lambda_handler(event, context):
    """
    Triggered by SQS NotificationQueue.
    The dumb worker — receives notification requests, sends them.

    This function has NO business logic.
    It does not know about appointments, weather, or teams.
    It only knows how to send messages.

    This makes it reusable by every other service.
    """
    for record in event['Records']:
        try:
            process_record(record)
        except Exception as e:
            logger.error(json.dumps({
                'event': 'notification_failed',
                'error': str(e),
                'message_id': record.get('messageId'),
            }), exc_info=True)
            raise  # re-raise — SQS retries, then DLQ

    return {'statusCode': 200}


def process_record(record):
    """Process a single notification request"""
    body = json.loads(record['body'])

    # Handle SNS envelope wrapping
    if 'Message' in body:
        payload = json.loads(body['Message'])
    else:
        payload = body

    notification_type = payload.get('notification_type', 'email')
    appointment = payload.get('appointment', {})
    subject = payload.get('subject', 'Notification from Gardening Platform')
    body_text = payload.get('body', '')

    # Get recipient email
    # In production: look up client email from Client Service
    to_email = appointment.get('client_email')

    if not to_email:
        logger.warning(json.dumps({
            'event': 'notification_skipped_no_recipient',
            'appointment_id': appointment.get('appointment_id'),
            'event_type': payload.get('event'),
        }))
        return

    # Route to correct channel
    if notification_type == 'email':
        send_email(to_email, subject, body_text)
    elif notification_type == 'sms':
        send_sms(to_email, body_text)
    else:
        logger.warning(json.dumps({
            'event': 'unknown_notification_type',
            'notification_type': notification_type,
        }))
        return

    logger.info(json.dumps({
        'event': 'notification_sent',
        'notification_type': notification_type,
        'appointment_id': appointment.get('appointment_id'),
        'source_event': payload.get('event'),
    }))


def send_email(to_email, subject, body_text):
    """Send email via AWS SES"""
    ses.send_email(
        Source=sender_email,
        Destination={'ToAddresses': [to_email]},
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


def send_sms(phone_number, message):
    """
    Send SMS via AWS SNS.
    Placeholder — extend when SMS is needed.
    """
    sns_client = boto3.client('sns')
    sns_client.publish(
        PhoneNumber=phone_number,
        Message=message,
    )