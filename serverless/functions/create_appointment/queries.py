import boto3
from boto3.dynamodb.conditions import Key
import os

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['APPOINTMENTS_TABLE'])


def get_client_appointments(client_id):
    response = table.query(
        IndexName='client-date-index',
        KeyConditionExpression=Key('client_id').eq(client_id)
    )
    return response['Items']


def get_appointments_by_date_range(client_id, date_from, date_to):
    response = table.query(
        IndexName='client-date-index',
        KeyConditionExpression=(
            Key('client_id').eq(client_id) &
            Key('scheduled_date').between(date_from, date_to)
        )
    )
    return response['Items']

def get_appointment_by_id(appointment_id):
    response = table.get_item(
        Key={'appointment_id': appointment_id}
    )
    return response.get('Item')


def update_appointment_status(appointment_id, new_status):
    table.update_item(
        Key={'appointment_id': appointment_id},
        UpdateExpression='SET #s = :status',
        ExpressionAttributeNames={'#s': 'status'},
        ExpressionAttributeValues={':status': new_status}
    )