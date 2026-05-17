import json
import logging
import boto3
import os
from boto3.dynamodb.conditions import Key

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')

appointments_table = dynamodb.Table(os.environ['APPOINTMENTS_TABLE'])
team_notification_topic = os.environ.get('OUTBOUND_NOTIFICATION_TOPIC_ARN', '')


def lambda_handler(event, context):
    """
    Triggered by SQS WeatherProcessorQueue.
    Processes weather.alert events.

    Responsibilities:
    - Find all appointments affected by bad weather
    - Flag them for review — never auto-cancel
    - Notify ops team and clients via notification topic
    """
    for record in event['Records']:
        try:
            process_record(record)
        except Exception as e:
            logger.error(json.dumps({
                'event': 'weather_processing_failed',
                'error': str(e),
                'message_id': record.get('messageId'),
            }), exc_info=True)
            raise  # re-raise — SQS retries, then DLQ

    return {'statusCode': 200}


def process_record(record):
    """Process a single weather.alert event"""
    body = json.loads(record['body'])

    # Handle SNS envelope wrapping
    if 'Message' in body:
        payload = json.loads(body['Message'])
    else:
        payload = body

    scheduled_date = payload.get('scheduled_date')
    conditions = payload.get('conditions', {})

    logger.warning(json.dumps({
        'event': 'weather_alert_received',
        'scheduled_date': scheduled_date,
        'conditions': conditions,
    }))

    # Find all appointments on this date
    affected = find_appointments_for_date(scheduled_date)

    if not affected:
        logger.info(json.dumps({
            'event': 'no_appointments_affected',
            'scheduled_date': scheduled_date,
        }))
        return

    logger.warning(json.dumps({
        'event': 'appointments_affected_by_weather',
        'count': len(affected),
        'scheduled_date': scheduled_date,
    }))

    for appointment in affected:
        # Flag for manual review — ops team decides next step
        # Never auto-cancel a paid booking
        flag_appointment_for_review(
            appointment_id=appointment['appointment_id'],
            reason='weather_alert',
            conditions=conditions,
        )

        # Notify ops team and client via notification topic
        publish_weather_notification(appointment, conditions)


def find_appointments_for_date(scheduled_date):
    """
    Find all appointments scheduled for a given date.
    Uses a scan with filter — acceptable here since this is
    a background worker, not a user-facing request.
    In production: add a date GSI for efficiency.
    """
    date_prefix = scheduled_date[:10]  # extract YYYY-MM-DD

    response = appointments_table.scan(
        FilterExpression=(
            'begins_with(scheduled_date, :date) AND '
            '#s IN (:scheduled, :in_progress)'
        ),
        ExpressionAttributeNames={'#s': 'status'},
        ExpressionAttributeValues={
            ':date': date_prefix,
            ':scheduled': 'scheduled',
            ':in_progress': 'in_progress',
        }
    )
    return response.get('Items', [])


def flag_appointment_for_review(appointment_id, reason, conditions):
    """Flag appointment status and add weather note"""
    appointments_table.update_item(
        Key={'appointment_id': appointment_id},
        UpdateExpression=(
            'SET #s = :status, '
            'weather_flag = :flag, '
            'weather_conditions = :conditions'
        ),
        ExpressionAttributeNames={'#s': 'status'},
        ExpressionAttributeValues={
            ':status': 'weather_review',
            ':flag': reason,
            ':conditions': conditions,
        }
    )


def publish_weather_notification(appointment, conditions):
    """Publish notification request to team notification topic"""
    sns.publish(
        TopicArn=team_notification_topic,
        Message=json.dumps({
            'event': 'weather.client_notification',
            'appointment': appointment,
            'conditions': conditions,
            'notification_type': 'email',
            'subject': 'Update regarding your gardening appointment',
            'body': (
                f"Due to adverse weather conditions forecast for "
                f"{appointment['scheduled_date'][:10]}, your appointment "
                f"is under review. Our team will be in touch shortly."
            ),
        }),
        MessageAttributes={
            'event_type': {
                'DataType': 'String',
                'StringValue': 'weather.client_notification'
            }
        }
    )