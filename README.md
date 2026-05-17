# Landscape Gardening Platform

A landscape gardening platform built to demonstrate Django monolith maintenance, microservice architecture design, and AWS serverless implementation using SAM, SNS, SQS, and Lambda.

---

## Table of Contents

- [Project Structure](#project-structure)
- [Part 1: Django Monolith — Setup](#part-1-django-monolith--setup)
- [Part 2: Microservice Architecture](#part-2-microservice-architecture)
- [Part 3 & 4: Serverless — Setup](#part-3--4-serverless--setup)
- [Running Tests](#running-tests)
- [Design Decisions](#design-decisions)

---

## Project Structure

```
ground_control/
├── core/                                   # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── gardening/                              # Django app — monolith
│   ├── models.py                           # Client, Service, Appointment, TeamMember
│   ├── views.py                            # Optimised appointment list view
│   ├── admin.py                            # Admin configuration with list_display
│   ├── urls.py
│   ├── api/
│   │   ├── views.py                        # DRF class-based API view
│   │   ├── serializers.py                  # ModelSerializer with related field names
│   │   ├── filters.py                      # Date range and status filters
│   │   └── urls.py
│   └── migrations/
│       ├── 0001_initial.py
│       ├── 0002_service_priority.py        # Schema migration — adds priority field
│       └── 0003_set_default_priority.py    # Data migration — sets existing rows to medium
│
├── serverless/                             # AWS SAM serverless service
│   ├── template.yml                        # SAM template — all AWS resources
│   ├── requirements.txt
│   └── functions/
│       ├── create_appointment/
│       │   ├── app.py                      # POST /appointments Lambda
│       │   └── queries.py                  # DynamoDB query functions
│       ├── check_weather/
│       │   └── app.py                      # Weather check Lambda
│       ├── appointment_processor/
│       │   └── app.py                      # Appointment event processor
│       ├── weather_processor/
│       │   └── app.py                      # Weather alert processor
│       ├── reminder_processor/
│       │   └── app.py                      # Daily cron reminder scheduler
│       ├── send_reminder/
│       │   └── app.py                      # Reminder email sender
│       └── notification_processor/
│           └── app.py                      # Outbound notification worker
│
├── diagrams/                               # Architecture diagrams
│   ├── event_flow_appointment_created.svg
│   ├── event_flow_weather_alert.svg
│   └── event_flow_team_unavailable.svg
│
├── tests/                                  # All tests
│   ├── conftest.py                         # Shared env vars and path setup
│   ├── django/
│   │   └── test_appointments_api.py        # Django model and filter tests
│   └── serverless/
│       ├── test_create_appointment.py      # Validation and response tests
│       ├── test_check_weather.py           # Weather logic tests
│       ├── test_reminder_processor.py      # Reminder filter tests
│       ├── test_notification_processor.py  # Notification routing tests
│       └── test_dynamodb_queries.py        # DynamoDB GSI usage tests
│
├── setup.cfg                               # Pytest and coverage configuration
├── manage.py
└── README.md
```

---

## Part 1: Django Monolith — Setup

### Prerequisites

- Python 3.11+
- pip

### 1. Create and activate virtual environment

```bash
python -m venv .venv
source .venv/bin/activate        # Mac/Linux
.venv\Scripts\activate           # Windows
```

### 2. Install dependencies

```bash
pip install django djangorestframework django-filter
```

### 3. Run migrations

```bash
python manage.py migrate
```

This runs three migrations in order:

| Migration | What it does |
|-----------|-------------|
| `0001_initial` | Creates Client, Service, Appointment, TeamMember tables |
| `0002_service_priority` | Adds priority field (low/medium/high) to Service |
| `0003_set_default_priority` | Data migration — sets all existing services to medium |

### 4. Create superuser

```bash
python manage.py createsuperuser
```

### 5. Run the development server

```bash
python manage.py runserver
```

### 6. Access the application

| URL | Description |
|-----|-------------|
| `http://127.0.0.1:8000/admin/` | Django admin panel |
| `http://127.0.0.1:8000/gardening/appointments/` | Basic appointment list view |
| `http://127.0.0.1:8000/api/v1/gardening/appointments/` | DRF REST API |

### 7. API usage

```bash
# List all appointments
GET /api/v1/gardening/appointments/

# Filter by status
GET /api/v1/gardening/appointments/?status=scheduled

# Filter by date range
GET /api/v1/gardening/appointments/?date_from=2024-03-01&date_to=2024-03-31

# Paginate
GET /api/v1/gardening/appointments/?page=2
```

---

## Part 2: Microservice Architecture

The monolith is decomposed into six independent services communicating via REST and an event bus (SNS→SQS).

### Service Decomposition

```mermaid
graph TD
    Client([Client / Browser]) --> GW

    GW[API Gateway<br/>Auth · Routing · Rate limiting]

    GW -->|REST| CS
    GW -->|REST| AS
    GW -->|REST| TS
    GW -->|REST| SC

    AS -->|sync REST| CS
    AS -->|sync REST| TS
    AS -->|sync REST| SC
    AS -->|sync REST| WS

    AS -->|publishes| EB

    EB -->|appointment.created| AP
    EB -->|appointment.created| WC
    EB -->|weather.alert| WP
    EB -->|reminder.due| NP
    EB -->|outbound.notification| NP

    WS -->|publishes| EB

    CS[(Client service<br/>PostgreSQL)]
    AS[(Appointment service<br/>PostgreSQL)]
    TS[(Team service<br/>PostgreSQL)]
    SC[(Service catalogue<br/>PostgreSQL + Cache)]
    AP[Appointment processor]
    WC[Weather check]
    WP[Weather processor]
    NP[Notification processor]
    WS[Weather service<br/>Third-party wrapper]
    EB{{Event bus<br/>SNS → SQS → Lambda}}

    style GW fill:#EEEDFE,stroke:#534AB7,color:#26215C
    style AS fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
    style CS fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    style TS fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    style SC fill:#E6F1FB,stroke:#185FA5,color:#042C53
    style NP fill:#FAEEDA,stroke:#854F0B,color:#412402
    style WS fill:#E6F1FB,stroke:#185FA5,color:#042C53
    style EB fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A
```

### Service Boundary Justification

| Service | Owns | Boundary rationale |
|---------|------|--------------------|
| API Gateway | Auth, routing, rate limiting | Single entry point — cross-cutting concerns live here |
| Client Service | Profiles, history | Isolated domain, GDPR boundary |
| Appointment Service | Bookings, availability | Core orchestrator — most complex service |
| Team Service | Availability, specialties | Write-heavy, changes at different rate to catalogue |
| Service Catalogue | Services, prices | Read-heavy, cache aggressively |
| Notification Service | Email, SMS, push | Intentionally dumb and reusable |
| Weather Service | Forecast data | Isolates third-party dependency |

### Event Flows

See `diagrams/` for SVG event flow diagrams covering:
- `event_flow_appointment_created.svg`
- `event_flow_weather_alert.svg`
- `event_flow_team_unavailable.svg`

---

## Part 3 & 4: Serverless — Setup

### Prerequisites

- AWS CLI configured with valid credentials
- AWS SAM CLI installed

```bash
# Install SAM CLI (Mac)
brew install aws-sam-cli

# Verify
sam --version
```

### 1. Store secrets in AWS SSM Parameter Store

```bash
aws ssm put-parameter \
  --name /gardening/weather-api-key \
  --value "your-openweathermap-api-key" \
  --type SecureString
```

API keys are never stored in the template or source code. They are fetched from SSM at deploy time.

### 2. Install serverless dependencies

```bash
cd serverless
pip install -r requirements.txt
```

### 3. Build

```bash
sam build
```

### 4. Deploy (first time — guided)

```bash
sam deploy --guided
```

You will be prompted for:

| Prompt | Recommended value |
|--------|------------------|
| Stack name | `gardening-platform` |
| AWS Region | `eu-west-1` |
| Confirm changes before deploy | `Y` |
| Allow SAM to create IAM roles | `Y` |
| Save config to samconfig.toml | `Y` |

### 5. Deploy (subsequent)

```bash
sam deploy
```

### 6. Test locally

```bash
sam local start-api

# Create an appointment
curl -X POST http://localhost:3000/appointments \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "client-123",
    "service_id": "service-456",
    "scheduled_date": "2024-06-15T10:00:00",
    "notes": "Side gate will be unlocked"
  }'
```

### Serverless Architecture — SNS→SQS→Lambda

```
POST /appointments
        ↓
CreateAppointmentFunction (Lambda)
        ↓ saves to DynamoDB
        ↓ publishes to AppointmentCreatedTopic (SNS)
        ↓ returns 201 immediately

AppointmentCreatedTopic fans out to TWO queues in parallel:
        ├── AppointmentProcessorQueue → AppointmentProcessorFunction
        │         assigns team member, updates DynamoDB
        │         → OutboundNotificationTopic → NotificationQueue
        │                                     → NotificationProcessorFunction
        │                                     → SES email to team member
        │
        └── WeatherCheckQueue → CheckWeatherFunction
                  calls weather API
                  if bad → WeatherAlertTopic
                              ↓
                         WeatherProcessorQueue
                              ↓
                         WeatherProcessorFunction
                              flags appointments
                              → OutboundNotificationTopic
                                → NotificationQueue
                                → NotificationProcessorFunction
                                → SES email to client

CloudWatch cron — 9am UTC daily:
        ↓
ReminderProcessorFunction
        finds tomorrow's appointments in DynamoDB
        → ReminderDueTopic
        → ReminderQueue
        → SendReminderFunction
        → SES reminder email to client
```

### AWS Resources Deployed

| Resource | Count |
|----------|-------|
| Lambda functions | 7 |
| API Gateway | 1 |
| DynamoDB tables | 2 |
| SNS topics | 4 |
| SQS queues | 4 |
| SQS dead letter queues | 4 |
| SQS queue policies | 5 |
| CloudWatch alarms | 5 |

All 33 resources defined in `serverless/template.yml` and deployed with a single `sam deploy`.

---

## Running Tests

### Install test dependencies

```bash
pip install pytest pytest-cov
```

### Run all tests with coverage

```bash
pytest
```

Coverage report generates automatically after every run.

### View HTML coverage report

```bash
open tests/coverage_report/index.html
```

### Run specific test files

```bash
# Django tests only
pytest tests/django/

# Serverless tests only
pytest tests/serverless/

# One specific file
pytest tests/serverless/test_check_weather.py -v

# One specific test
pytest tests/serverless/test_check_weather.py::TestIsBadWeather::test_rain_is_bad_weather -v
```

### Test structure

```
tests/
├── conftest.py                         # Shared env vars, path setup
├── django/
│   └── test_appointments_api.py        # Django model and filter tests
└── serverless/
    ├── test_create_appointment.py      # Validation, response structure
    ├── test_check_weather.py           # Weather detection, API failures
    ├── test_reminder_processor.py      # Reminder status filtering
    ├── test_notification_processor.py  # Email routing, re-raise pattern
    └── test_dynamodb_queries.py        # GSI usage, no table scans
```

### What is tested and why

| Test file | Critical function tested | Why it matters |
|-----------|--------------------------|----------------|
| `test_create_appointment.py` | `validate_appointment` | Bad data must never enter the system |
| `test_check_weather.py` | `is_bad_weather` | Wrong logic = missed alerts or false alarms |
| `test_reminder_processor.py` | `should_send_reminder` | Wrong filter = missed or wrongly sent reminders |
| `test_notification_processor.py` | Re-raise pattern | Swallowing exceptions causes silent message loss |
| `test_dynamodb_queries.py` | GSI index usage | Wrong index = full table scan in production |

All AWS calls are mocked. The full suite runs in under 1 second with no real infrastructure needed.

---
