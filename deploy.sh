#!/bin/bash

# ADR Scanner Test API - AWS Deployment Script
# Deploys Mock Fyers API to AWS Lambda + API Gateway

set -e

# Configuration
STACK_NAME="adr-test-api-stack"
REGION=${AWS_REGION:-ap-south-1}
MOCK_SCENARIO=${MOCK_SCENARIO:-stable}
LAMBDA_MEMORY=${LAMBDA_MEMORY:-512}
LAMBDA_TIMEOUT=${LAMBDA_TIMEOUT:-30}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}ADR Scanner Test API - AWS Deployment${NC}"
echo "========================================"
echo "Stack Name: $STACK_NAME"
echo "Region: $REGION"
echo "Mock Scenario: $MOCK_SCENARIO"
echo "Lambda Memory: $LAMBDA_MEMORY MB"
echo "Lambda Timeout: $LAMBDA_TIMEOUT s"
echo ""

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}AWS CLI not found. Please install it first.${NC}"
    exit 1
fi

# Check required files
if [ ! -f "template.yaml" ]; then
    echo -e "${RED}template.yaml not found${NC}"
    exit 1
fi

# Get AWS Account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "AWS Account ID: $ACCOUNT_ID"

# Package Lambda code
echo ""
echo -e "${YELLOW}Packaging Lambda function...${NC}"

TEMP_DIR=$(mktemp -d)
trap "rm -rf $TEMP_DIR" EXIT

# Copy application code
cp app.py lambda_handler.py requirements.txt $TEMP_DIR/

# Install dependencies
pip install -q -r requirements.txt -t $TEMP_DIR/ 2>/dev/null || {
    echo "Note: Some dependencies may not have installed (this is OK for binary-free packages)"
}

# Create ZIP file
cd $TEMP_DIR
ZIP_FILE="/tmp/adr-test-api-code.zip"
zip -q -r "$ZIP_FILE" . || {
    echo -e "${RED}Failed to create deployment package${NC}"
    exit 1
}
cd -

CODE_SIZE=$(du -h "$ZIP_FILE" | cut -f1)
echo -e "${GREEN}✓ Deployment package created ($CODE_SIZE)${NC}"

# Upload to S3
BUCKET_NAME="adr-test-api-code-${ACCOUNT_ID}"
echo ""
echo -e "${YELLOW}Uploading to S3...${NC}"

aws s3api create-bucket \
    --bucket "$BUCKET_NAME" \
    --region "$REGION" \
    --create-bucket-configuration LocationConstraint="$REGION" 2>/dev/null || {
    echo "Bucket already exists"
}

aws s3 cp "$ZIP_FILE" "s3://$BUCKET_NAME/adr-test-api-code.zip" --region "$REGION"
echo -e "${GREEN}✓ Code uploaded to S3${NC}"

# Deploy CloudFormation stack
echo ""
echo -e "${YELLOW}Deploying CloudFormation stack...${NC}"

aws cloudformation deploy \
    --template-file template.yaml \
    --stack-name "$STACK_NAME" \
    --region "$REGION" \
    --parameter-overrides \
        MockScenario="$MOCK_SCENARIO" \
        LambdaMemory="$LAMBDA_MEMORY" \
        LambdaTimeout="$LAMBDA_TIMEOUT" \
    --capabilities CAPABILITY_IAM \
    --no-fail-on-empty-changeset

# Get stack outputs
echo ""
echo -e "${YELLOW}Retrieving stack outputs...${NC}"

API_ENDPOINT=$(aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$REGION" \
    --query 'Stacks[0].Outputs[?OutputKey==`APIEndpoint`].OutputValue' \
    --output text)

LAMBDA_ARN=$(aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$REGION" \
    --query 'Stacks[0].Outputs[?OutputKey==`LambdaFunctionArn`].OutputValue' \
    --output text)

# Update Lambda function code
echo ""
echo -e "${YELLOW}Updating Lambda function code...${NC}"

LAMBDA_FUNCTION=$(echo $LAMBDA_ARN | awk -F: '{print $NF}')

aws lambda update-function-code \
    --function-name "$LAMBDA_FUNCTION" \
    --s3-bucket "$BUCKET_NAME" \
    --s3-key "adr-test-api-code.zip" \
    --region "$REGION" > /dev/null

echo -e "${GREEN}✓ Lambda function updated${NC}"

# Display results
echo ""
echo -e "${GREEN}========================================"
echo "✓ Deployment Complete!"
echo "========================================${NC}"
echo ""
echo "API Endpoint: $API_ENDPOINT"
echo ""
echo "Test endpoints:"
echo "  GET  $API_ENDPOINT/"
echo "  GET  $API_ENDPOINT/health"
echo "  POST $API_ENDPOINT/token"
echo "  GET  $API_ENDPOINT/history?symbol=NSE:INFY-EQ&resolution=D&range_from=X&range_to=Y"
echo "  GET  $API_ENDPOINT/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ"
echo "  GET  $API_ENDPOINT/master"
echo ""
echo "Example curl commands:"
echo ""
echo "1. Health check:"
echo "   curl $API_ENDPOINT/health"
echo ""
echo "2. Get token:"
echo "   curl -X POST $API_ENDPOINT/token \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"appIdHash\": \"test\", \"appType\": \"web\", \"code\": \"test\"}'"
echo ""
echo "3. Get quotes (10 NIFTY 50 stocks):"
echo "   curl '$API_ENDPOINT/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ,NSE:WIPRO-EQ,NSE:RELIANCE-EQ,NSE:HDFCBANK-EQ,NSE:ICICIBANK-EQ,NSE:SBIN-EQ,NSE:HINDUNILVR-EQ,NSE:BHARTIARTL-EQ,NSE:HDFC-EQ'"
echo ""
echo "4. Get historical data (ADR calculation):"
echo "   curl '$API_ENDPOINT/history?symbol=NSE:INFY-EQ&resolution=D&range_from=1234567890&range_to=1234654290'"
echo ""
echo "Current scenario: $MOCK_SCENARIO"
echo ""
echo "To change scenario, re-run with:"
echo "  MOCK_SCENARIO=high_volatility ./deploy.sh"
echo ""
