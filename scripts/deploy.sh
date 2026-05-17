#!/bin/bash
# ─────────────────────────────────────────────────────────────
# deploy.sh
# Deploys the serverless app to AWS using SAM
# Usage: bash scripts/deploy.sh [--guided]
#
# First time: bash scripts/deploy.sh --guided
# Subsequent: bash scripts/deploy.sh
# ─────────────────────────────────────────────────────────────

set -e

GUIDED=${1:-""}
STACK_NAME="gardening-platform"
REGION="eu-west-1"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Landscape Gardening Platform — AWS Deploy"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# ── Step 1 — Check prerequisites ────────────────────────────
echo ""
echo "→ Checking prerequisites..."

command -v aws >/dev/null 2>&1 || {
    echo "ERROR: AWS CLI not found."
    echo "Install: https://docs.aws.amazon.com/cli/latest/userguide/install-cliv2.html"
    exit 1
}

command -v sam >/dev/null 2>&1 || {
    echo "ERROR: SAM CLI not found."
    echo "Install: brew install aws-sam-cli"
    exit 1
}

command -v docker >/dev/null 2>&1 || {
    echo "ERROR: Docker not found. SAM build requires Docker."
    echo "Install: https://www.docker.com/products/docker-desktop"
    exit 1
}

echo "  AWS CLI: $(aws --version)"
echo "  SAM CLI: $(sam --version)"

# ── Step 2 — Check AWS credentials ──────────────────────────
echo ""
echo "→ Checking AWS credentials..."
aws sts get-caller-identity --query Account --output text >/dev/null 2>&1 || {
    echo "ERROR: AWS credentials not configured."
    echo "Run: aws configure"
    exit 1
}
echo "  Credentials OK — Account: $(aws sts get-caller-identity --query Account --output text)"

# ── Step 3 — Check SSM parameter exists ─────────────────────
echo ""
echo "→ Checking SSM Parameter Store..."
aws ssm get-parameter \
    --name /gardening/weather-api-key \
    --region "$REGION" \
    --query Parameter.Name \
    --output text >/dev/null 2>&1 || {
    echo ""
    echo "WARNING: SSM parameter /gardening/weather-api-key not found."
    echo "Create it now? (y/n)"
    read -r CREATE_PARAM
    if [ "$CREATE_PARAM" = "y" ]; then
        echo "Enter your OpenWeatherMap API key:"
        read -r WEATHER_API_KEY
        aws ssm put-parameter \
            --name /gardening/weather-api-key \
            --value "$WEATHER_API_KEY" \
            --type SecureString \
            --region "$REGION"
        echo "  Parameter created."
    else
        echo "Skipping. Lambda will use empty key — weather checks will fail silently."
    fi
}

# ── Step 4 — Build ──────────────────────────────────────────
echo ""
echo "→ Building SAM application..."
cd serverless
sam build

# ── Step 5 — Deploy ─────────────────────────────────────────
echo ""
echo "→ Deploying to AWS ($REGION)..."

if [ "$GUIDED" = "--guided" ]; then
    echo "  Running guided deploy..."
    sam deploy --guided \
        --stack-name "$STACK_NAME" \
        --region "$REGION"
else
    sam deploy \
        --stack-name "$STACK_NAME" \
        --region "$REGION" \
        --no-confirm-changeset \
        --no-fail-on-empty-changeset
fi

# ── Step 6 — Print outputs ──────────────────────────────────
echo ""
echo "→ Stack outputs..."
aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$REGION" \
    --query "Stacks[0].Outputs" \
    --output table

cd ..

# ── Done ────────────────────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Deployment complete."
echo ""
echo "  Test your API:"
echo '    curl -X POST {ApiEndpoint}appointments \'
echo '      -H "Content-Type: application/json" \'
echo '      -d '"'"'{"client_id":"c1","service_id":"s1","scheduled_date":"2024-06-15T10:00:00"}'"'"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"