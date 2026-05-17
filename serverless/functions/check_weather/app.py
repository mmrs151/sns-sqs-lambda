import json
import logging
import boto3
import os
import urllib.request
import urllib.error

logger = logging.getLogger()
logger.setLevel(logging.INFO)

sns = boto3.client('sns')
sns_topic_arn = os.environ['WEATHER_ALERT_TOPIC_ARN']
weather_api_key = os.environ.get('WEATHER_API_KEY', '')

# Thresholds for bad weather
MAX_WIND_SPEED = 50   # km/h
MIN_TEMPERATURE = 2   # celsius — too cold for outdoor work


def lambda_handler(event, context):
    """
    Triggered by SQS WeatherCheckQueue.
    Checks weather conditions for each appointment.
    Publishes weather.alert to SNS if conditions are bad.

    Re-raises exceptions so SQS retries failed records.
    After maxReceiveCount retries, message moves to DLQ.
    """
    for record in event['Records']:
        try:
            process_record(record)
        except Exception as e:
            logger.error(json.dumps({
                'event': 'record_processing_failed',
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
    scheduled_date = appointment.get('scheduled_date')
    client_id = appointment.get('client_id')

    logger.info(json.dumps({
        'event': 'checking_weather',
        'appointment_id': appointment_id,
        'scheduled_date': scheduled_date,
    }))

    # Get weather forecast
    # Fails silently — weather check must never break booking flow
    conditions = get_weather(scheduled_date)

    if is_bad_weather(conditions):
        logger.warning(json.dumps({
            'event': 'bad_weather_detected',
            'appointment_id': appointment_id,
            'conditions': conditions,
        }))

        # Publish weather alert — Notification and Appointment
        # services will pick this up and act accordingly
        sns.publish(
            TopicArn=sns_topic_arn,
            Message=json.dumps({
                'event': 'weather.alert',
                'appointment_id': appointment_id,
                'client_id': client_id,
                'scheduled_date': scheduled_date,
                'conditions': conditions,
            }),
            MessageAttributes={
                'event_type': {
                    'DataType': 'String',
                    'StringValue': 'weather.alert'
                }
            }
        )
    else:
        logger.info(json.dumps({
            'event': 'weather_ok',
            'appointment_id': appointment_id,
            'conditions': conditions,
        }))


def get_weather(date):
    """
    Call third-party weather API.
    Returns safe default on failure — weather check
    must never cascade into a booking failure.
    """
    url = (
        f"https://api.openweathermap.org/data/2.5/forecast"
        f"?q=London,UK&appid={weather_api_key}&units=metric"
    )
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read())
            return parse_weather(data)

    except urllib.error.URLError as e:
        logger.error(json.dumps({
            'event': 'weather_api_network_error',
            'error': str(e),
        }))
        return safe_default()

    except Exception as e:
        logger.error(json.dumps({
            'event': 'weather_api_unexpected_error',
            'error': str(e),
        }))
        return safe_default()


def parse_weather(data):
    """Extract relevant fields from API response"""
    forecast = data.get('list', [{}])[0]
    weather = forecast.get('weather', [{}])[0]
    main = forecast.get('main', {})
    wind = forecast.get('wind', {})

    return {
        'description': weather.get('description', 'unknown'),
        'temperature': main.get('temp', 20),
        'wind_speed': wind.get('speed', 0),
        'rain': 'rain' in weather.get('main', '').lower(),
    }


def is_bad_weather(conditions):
    """
    Determine if conditions are unsuitable for outdoor gardening work.
    Bad weather = rain OR high wind OR freezing temperature.
    """
    return (
        conditions.get('rain', False) or
        conditions.get('wind_speed', 0) > MAX_WIND_SPEED or
        conditions.get('temperature', 20) < MIN_TEMPERATURE
    )


def safe_default():
    """
    Return safe defaults when API is unavailable.
    Assume good weather — don't block appointments
    because of a third-party API outage.
    """
    return {
        'description': 'unknown — API unavailable',
        'temperature': 15,
        'wind_speed': 0,
        'rain': False,
    }