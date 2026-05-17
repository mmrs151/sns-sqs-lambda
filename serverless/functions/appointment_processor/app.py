import json
import logging
import boto3
import os
from datetime import datetime
from boto3.dynamodb.conditions import Key

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')

appointments_table = dynamodb.Table(os.environ['APPOINTMENTS_TABLE'])
team_notification_topic = os.environ.get('OUTBOUND_NOTIFICATION_TOPIC_ARN', '')


def lambda_handler(event, context):
    """
    Triggered by SQS AppointmentProcessorQueue.
    Processes appointment.created events.

    Responsibilities:
    - Assign an available team member
    - Update appointment status
    - Notify team member via SNS
    - Handle conflicts gracefully
    """
    for record in event['Records']:
        try:
            process_record(record)
        except Exception as e:
            logger.error(json.dumps({
                'event': 'appointment_processing_failed',
                'error': str(e),
                'message_id': record.get('messageId'),
            }), exc_info=True)
            raise  # re-raise — SQS retries, then DLQ

    return {'statusCode': 200}


def process_record(record):
    """Process a single appointment.created event"""
    body = json.loads(record['body'])

    # Handle both direct publish and SNS-wrapped messages
    # SNS wraps the message in an envelope
    if 'Message' in body:
        payload = json.loads(body['Message'])
    else:
        payload = body

    appointment = payload.get('appointment', {})
    appointment_id = appointment.get('appointment_id')
    service_id = appointment.get('service_id')
    scheduled_date = appointment.get('scheduled_date')

    logger.info(json.dumps({
        'event': 'processing_appointment',
        'appointment_id': appointment_id,
    }))

    # Try to assign an available team member
    team_member = find_available_team_member(service_id, scheduled_date)

    if team_member:
        # Assign team member and confirm appointment
        update_appointment(appointment_id, {
            'status': 'scheduled',
            'team_member_id': team_member['team_member_id'],
            'team_member_name': team_member['name'],
        })

        # Notify team member via SNS
        notify_team_member(team_member, appointment)

        logger.info(json.dumps({
            'event': 'appointment_assigned',
            'appointment_id': appointment_id,
            'team_member_id': team_member['team_member_id'],
        }))

    else:
        # No team member available
        # Flag for manual review — never auto-cancel
        update_appointment(appointment_id, {
            'status': 'needs_reassignment',
        })

        logger.warning(json.dumps({
            'event': 'no_team_member_available',
            'appointment_id': appointment_id,
            'scheduled_date': scheduled_date,
        }))


def find_available_team_member(service_id, scheduled_date):
    """
    Find an available team member for the service on the given date.
    In production this would query a Team Service API.
    Simplified here for demonstration.
    """
    # In production: call Team Service REST API
    # response = requests.get(
    #     f"{TEAM_SERVICE_URL}/availability",
    #     params={'service_id': service_id, 'date': scheduled_date}
    # )
    # return response.json().get('team_member')

    # Simplified — return mock for demonstration
    return {
        'team_member_id': 'tm-001',
        'name': 'John Gardner',
        'email': 'john@gardening.com',
    }


def update_appointment(appointment_id, updates):
    """Update appointment attributes in DynamoDB"""
    update_expression = 'SET ' + ', '.join(
        f'#{k} = :{k}' for k in updates.keys()
    )
    expression_names = {f'#{k}': k for k in updates.keys()}
    expression_values = {f':{k}': v for k, v in updates.items()}

    appointments_table.update_item(
        Key={'appointment_id': appointment_id},
        UpdateExpression=update_expression,
        ExpressionAttributeNames=expression_names,
        ExpressionAttributeValues=expression_values,
    )


def notify_team_member(team_member, appointment):
    """Publish team notification event to SNS"""
    sns.publish(
        TopicArn=team_notification_topic,
        Message=json.dumps({
            'event': 'team.assignment',
            'team_member': team_member,
            'appointment': appointment,
            'notification_type': 'email',
            'subject': 'New appointment assigned to you',
            'body': (
                f"You have been assigned appointment "
                f"{appointment['appointment_id']} "
                f"on {appointment['scheduled_date']}."
            ),
        }),
        MessageAttributes={
            'event_type': {
                'DataType': 'String',
                'StringValue': 'team.assignment'
            }
        }
    )