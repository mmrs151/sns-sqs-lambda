import json
import uuid
import logging
import boto3
import os
from datetime import datetime
from boto3.dynamodb.conditions import Key
from .queries import get_appointments_by_date_range, get_appointment_by_id, update_appointment_status, get_client_appointments

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')

appointments_table = dynamodb.Table(os.environ['APPOINTMENTS_TABLE'])
sns_topic_arn = os.environ['APPOINTMENT_CREATED_TOPIC_ARN']
notification_topic_arn = os.environ['OUTBOUND_NOTIFICATION_TOPIC_ARN']

def lambda_handler(event, context):
    """
    POST /appointments
    Validates and creates a new appointment
    Publishes appointment.created event to SNS
    """
    try:
        # Parse request body
        body = parse_body(event)

        # Validate required fields and business rules
        validate_appointment(body)

        # Check no existing appointment for this client on same day
        existing = get_appointments_by_date_range(
            client_id=body['client_id'],
            date_from=f"{body['scheduled_date'][:10]}T00:00:00",
            date_to=f"{body['scheduled_date'][:10]}T23:59:59"
        )
        if existing:
            raise ValidationError(
                "Client already has an appointment on this date"
            )

        # Build appointment record
        appointment = {
            'appointment_id': str(uuid.uuid4()),
            'client_id': body['client_id'],
            'service_id': body['service_id'],
            'scheduled_date': body['scheduled_date'],
            'status': 'scheduled',
            'notes': body.get('notes', ''),
            'created_at': datetime.utcnow().isoformat(),
        }

        # Save to DynamoDB
        appointments_table.put_item(Item=appointment)

        logger.info(json.dumps({
            'event': 'appointment_created',
            'appointment_id': appointment['appointment_id'],
            'client_id': appointment['client_id'],
            'scheduled_date': appointment['scheduled_date'],
        }))

        # Publish event to SNS — triggers async workers
        # Client gets response immediately — workers run in background
        sns.publish(
            TopicArn=sns_topic_arn,
            Message=json.dumps({
                'event': 'appointment.created',
                'appointment': appointment,
            }),
            MessageAttributes={
                'event_type': {
                    'DataType': 'String',
                    'StringValue': 'appointment.created'
                }
            }
        )

        # Publish confirmation notification
        # notification-processor picks this up and emails the client
        notification_sns.publish(
            TopicArn=notification_topic_arn,
            Message=json.dumps({
                'event': 'appointment.confirmation',
                'appointment': appointment,
                'notification_type': 'email',
                'subject': 'Your gardening appointment is confirmed',
                'body': (
                    f"Your appointment has been confirmed.\n\n"
                    f"Date: {appointment['scheduled_date']}\n"
                    f"Reference: {appointment['appointment_id']}\n\n"
                    f"We will be in touch with further details shortly."
                ),
            }),
            MessageAttributes={
                'event_type': {
                    'DataType': 'String',
                    'StringValue': 'appointment.confirmation'
                }
            }
        )

        return response(201, {'appointment': appointment})

    except ValidationError as e:
        logger.warning(json.dumps({
            'event': 'validation_error',
            'error': str(e),
        }))
        return response(400, {'error': str(e)})

    except Exception as e:
        # exc_info=True includes full stack trace in CloudWatch
        logger.error(json.dumps({
            'event': 'unexpected_error',
            'error': str(e),
        }), exc_info=True)
        return response(500, {'error': 'Internal server error'})


def parse_body(event):
    """Parse JSON body from API Gateway event"""
    try:
        return json.loads(event.get('body') or '{}')
    except json.JSONDecodeError:
        raise ValidationError("Invalid JSON in request body")


def validate_appointment(body):
    """Validate required fields and business rules"""

    # Check required fields
    required = ['client_id', 'service_id', 'scheduled_date']
    missing = [f for f in required if not body.get(f)]
    if missing:
        raise ValidationError(f"Missing required fields: {missing}")

    # Validate date format — must be ISO 8601
    try:
        scheduled = datetime.fromisoformat(body['scheduled_date'])
    except ValueError:
        raise ValidationError(
            "Invalid date format. Use ISO 8601: 2024-03-15T10:00:00"
        )

    # Validate date is in the future
    if scheduled <= datetime.utcnow():
        raise ValidationError(
            "Appointment must be scheduled in the future"
        )


def response(status_code, body):
    """Build API Gateway response"""
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
        },
        'body': json.dumps(body, default=str),
    }


class ValidationError(Exception):
    pass