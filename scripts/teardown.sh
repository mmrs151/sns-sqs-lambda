#!/bin/bash
# ─────────────────────────────────────────────────────────────
# teardown.sh
# Removes all AWS resources created by deploy.sh
# Usage: bash scripts/teardown.sh
#
# WARNING: This permanently deletes all data in DynamoDB
# ─────────────────────────────────────────────────────────────

set -e

STACK_NAME="gardening-platform"
REGION="eu-west-1"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Landscape Gardening Platform — Teardown"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "  WARNING: This will permanently delete:"
echo "  - All Lambda functions"
echo "  - All DynamoDB tables and data"
echo "  - All SQS queues and messages"
echo "  - All SNS topics"
echo "  - All CloudWatch alarms"
echo ""
echo "  Stack: $STACK_NAME"
echo "  Region: $REGION"
echo ""
echo "  Are you sure? Type 'delete' to confirm:"
read -r CONFIRM

if [ "$CONFIRM" != "delete" ]; then
    echo "Cancelled."
    exit 0
fi

# ── Step 1 — Check prerequisites ────────────────────────────
echo ""
echo "→ Checking prerequisites..."
command -v aws >/dev/null 2>&1 || {
    echo "ERROR: AWS CLI not found."
    exit 1
}

# ── Step 2 — Check stack exists ─────────────────────────────
echo ""
echo "→ Checking stack exists..."
aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$REGION" \
    --query "Stacks[0].StackStatus" \
    --output text >/dev/null 2>&1 || {
    echo "Stack $STACK_NAME not found in $REGION — nothing to delete."
    exit 0
}

# ── Step 3 — Empty DLQs before deletion ─────────────────────
echo ""
echo "→ Purging SQS queues..."
for QUEUE in \
    "appointment-processor-dlq" \
    "weather-check-dlq" \
    "weather-processor-dlq" \
    "reminder-dlq" \
    "notification-dlq"
do
    QUEUE_URL=$(aws sqs get-queue-url \
        --queue-name "$QUEUE" \
        --region "$REGION" \
        --query QueueUrl \
        --output text 2>/dev/null || echo "")

    if [ -n "$QUEUE_URL" ]; then
        aws sqs purge-queue \
            --queue-url "$QUEUE_URL" \
            --region "$REGION" 2>/dev/null || true
        echo "  Purged: $QUEUE"
    fi
done

# ── Step 4 — Delete CloudFormation stack ────────────────────
echo ""
echo "→ Deleting CloudFormation stack..."
aws cloudformation delete-stack \
    --stack-name "$STACK_NAME" \
    --region "$REGION"

echo "  Waiting for deletion to complete..."
aws cloudformation wait stack-delete-complete \
    --stack-name "$STACK_NAME" \
    --region "$REGION"

# ── Step 5 — Optionally remove SSM parameter ────────────────
echo ""
echo "→ Remove SSM parameter /gardening/weather-api-key? (y/n)"
read -r REMOVE_PARAM
if [ "$REMOVE_PARAM" = "y" ]; then
    aws ssm delete-parameter \
        --name /gardening/weather-api-key \
        --region "$REGION" 2>/dev/null || echo "  Parameter not found — skipping."
    echo "  SSM parameter removed."
fi

# ── Done ────────────────────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Teardown complete."
echo "  All AWS resources have been removed."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"