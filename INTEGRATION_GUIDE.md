# Integration Guide

Connect the Test API with your ADR Scanner and validate end-to-end functionality.

## Overview

The Test API simulates Fyers API responses, allowing you to test the entire ADR Scanner workflow without consuming real Fyers API quota.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    GitHub Actions CI/CD                      │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                   Test API (This Repo)                       │
│  - Flask app simulating Fyers API                           │
│  - Deployed to AWS Lambda + API Gateway                     │
│  - Multiple mock scenarios (stable, high_volatility, etc.)  │
└─────────────────────────────────────────────────────────────┘
                            ↓
                      Test Endpoint
           https://test-api.execute-api.ap-south-1
           .amazonaws.com/dev
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                   ADR Scanner (Your Repo)                    │
│  - Lambda: adr-calculation-dev (ADR calculation)            │
│  - Lambda: adr-scanner-dashboard-dev (dashboard)            │
│  - Lambda: adr-ai-assistant-dev (AI queries)                │
│  - DynamoDB: ADR levels, crossings, history                 │
│  - React Frontend: Display and interact                      │
└─────────────────────────────────────────────────────────────┘
```

## Step 1: Deploy Test API to AWS

### Option A: Via Bash Script (Linux/macOS)

```bash
cd AI-Project-ADR-Test-API
export AWS_REGION=ap-south-1
export MOCK_SCENARIO=stable
./deploy.sh
```

**Output:**
```
API Endpoint: https://abc123.execute-api.ap-south-1.amazonaws.com/dev
```

### Option B: Via Batch Script (Windows)

```batch
cd AI-Project-ADR-Test-API
set AWS_REGION=ap-south-1
set MOCK_SCENARIO=stable
deploy.bat
```

### Option C: Via GitHub Actions (Automated)

```bash
# Add secrets (see GITHUB_ACTIONS_SETUP.md)
gh secret set AWS_ACCOUNT_ID --body "471533886200"
gh secret set AWS_ROLE_ARN --body "arn:aws:iam::471533886200:role/github-actions-adr-test-api"

# Push to main
git push origin main

# Workflow automatically deploys
```

**Save the endpoint URL** — you'll need it in Step 2.

## Step 2: Configure ADR Scanner to Use Test API

### Update Environment Variable

In your ADR Scanner Lambda `adr_calculation.py`:

```python
# Change this line:
# FYERS_API_BASE = "https://api.fyers.in/api/v3"

# To this:
FYERS_API_BASE = os.environ.get(
    'FYERS_API_BASE',
    'https://abc123.execute-api.ap-south-1.amazonaws.com/dev'  # Test API endpoint
)
```

### Update Lambda Environment Variable in AWS

```bash
# Set Lambda environment variable
aws lambda update-function-configuration \
  --function-name adr-calculation-dev \
  --environment Variables={FYERS_API_BASE=https://abc123.execute-api.ap-south-1.amazonaws.com/dev}

# Verify
aws lambda get-function-configuration \
  --function-name adr-calculation-dev \
  --query Environment.Variables
```

### Update Lambda Environment Variable in Console

1. Go to **AWS Lambda** → **Functions**
2. Select **adr-calculation-dev**
3. Go to **Configuration** → **Environment variables**
4. Edit or add `FYERS_API_BASE`:
   - Key: `FYERS_API_BASE`
   - Value: `https://abc123.execute-api.ap-south-1.amazonaws.com/dev`
5. Click **Save**

## Step 3: Run ADR Calculation with Test API

### Trigger ADR Calculation Lambda

**Via AWS Console:**
1. Go to **Lambda** → **adr-calculation-dev**
2. Click **Test**
3. Create test event (or use default)
4. Click **Test**

**Via AWS CLI:**
```bash
aws lambda invoke \
  --function-name adr-calculation-dev \
  --payload '{}' \
  response.json

cat response.json
```

**Expected output:**
```json
{
  "statusCode": 200,
  "body": {
    "message": "ADR calculation completed",
    "results": {
      "processed": 50,
      "failed": 0,
      "symbols": [...]
    }
  }
}
```

### Monitor Execution

```bash
# View Lambda logs
aws logs tail /aws/lambda/adr-calculation-dev --follow

# Expected log entries:
# - "Starting ADR calculation from Fyers API..."
# - "Got credentials for app_id..."
# - "Token generated"
# - "[1/50] Processing ADANIGREEN..."
# - "Stored ADANIGREEN: ADR=..."
```

## Step 4: Check DynamoDB Tables

### View ADR Levels

```bash
# Scan ADR settings table
aws dynamodb scan \
  --table-name adr-settings-dev \
  --max-items 5
```

**Expected output:**
```json
{
  "Items": [
    {
      "symbol": {"S": "INFY"},
      "adr_value": {"N": "37.2"},
      "upper_level": {"N": "1897.2"},
      "lower_level": {"N": "1822.8"},
      "adr_pct": {"N": "2.0"}
    },
    ...
  ]
}
```

### Query Specific Symbol

```bash
aws dynamodb query \
  --table-name adr-settings-dev \
  --key-condition-expression "symbol = :s" \
  --expression-attribute-values '{":s":{"S":"INFY"}}'
```

## Step 5: Check Dashboard Lambda

### Trigger Dashboard Lambda

```bash
aws lambda invoke \
  --function-name adr-scanner-dashboard-dev-v2 \
  --payload '{}' \
  response.json

cat response.json | python -m json.tool
```

**Expected output:**
```json
{
  "statusCode": 200,
  "body": {
    "summary": {
      "upper_count": 2,
      "lower_count": 1,
      "total_count": 3
    },
    "upper_crossings": [
      {"symbol": "INFY", "ltp": 1875.5, ...},
      {"symbol": "TCS", "ltp": 3310.0, ...}
    ],
    "lower_crossings": [
      {"symbol": "WIPRO", "ltp": 440.0, ...}
    ]
  }
}
```

## Step 6: Test AI Assistant Lambda

### Trigger AI Assistant with Query

```bash
aws lambda invoke \
  --function-name adr-ai-assistant-dev \
  --payload '{
    "body": "{\"question\":\"Which stocks crossed the upper ADR level?\"}"
  }' \
  response.json

cat response.json | python -m json.tool
```

**Expected output:**
```json
{
  "statusCode": 200,
  "body": {
    "question": "Which stocks crossed the upper ADR level?",
    "response": "📈 Stocks Crossed UPPER ADR Level:\n- INFY: Price ₹1875.50 > Level ₹1897.20\n- TCS: Price ₹3310.00 > Level ₹3301.80",
    "scan_summary": {
      "total_stocks": 5,
      "timestamp": "2024-11-29T10:30:45.123456"
    }
  }
}
```

## Step 7: Access React Dashboard

### Open Frontend

Navigate to your frontend URL:
```
http://adr-frontend-471533886200.s3-website.ap-south-1.amazonaws.com
```

### Expected Behavior

1. **Login page** appears (if not authenticated)
2. **Dashboard** shows:
   - 2 stocks crossed upper ADR level (INFY, TCS)
   - 1 stock crossed lower ADR level (WIPRO)
   - ADR %, prices, movement % for each
3. **AI Assistant chat** (if implemented) accepts questions

## Step 8: Test Different Mock Scenarios

Change behavior by deploying with different scenarios:

### Scenario: High Volatility

```bash
# Deploy with high volatility
MOCK_SCENARIO=high_volatility ./deploy.sh

# Update Lambda environment variable
aws lambda update-function-configuration \
  --function-name adr-calculation-dev \
  --environment Variables={FYERS_API_BASE=https://abc123.execute-api.ap-south-1.amazonaws.com/dev}

# Run ADR calculation again
aws lambda invoke --function-name adr-calculation-dev --payload '{}' response.json

# More stocks should cross both upper and lower levels
```

### Scenario: No Crossing

```bash
# Deploy with no crossings
MOCK_SCENARIO=no_crossing ./deploy.sh

# Run ADR calculation
aws lambda invoke --function-name adr-calculation-dev --payload '{}' response.json

# Dashboard should show 0 crossings
```

## Step 9: Run End-to-End Test

Automated test workflow:

```bash
#!/bin/bash

echo "1. Get Test API health..."
curl -s https://abc123.execute-api.ap-south-1.amazonaws.com/dev/health | python -m json.tool

echo ""
echo "2. Get quotes (10 stocks)..."
curl -s "https://abc123.execute-api.ap-south-1.amazonaws.com/dev/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ,NSE:WIPRO-EQ,NSE:RELIANCE-EQ,NSE:HDFCBANK-EQ,NSE:ICICIBANK-EQ,NSE:SBIN-EQ,NSE:HINDUNILVR-EQ,NSE:BHARTIARTL-EQ,NSE:HDFC-EQ" | python -m json.tool

echo ""
echo "3. Run ADR calculation..."
aws lambda invoke --function-name adr-calculation-dev --payload '{}' /tmp/adr-response.json
cat /tmp/adr-response.json | python -m json.tool

echo ""
echo "4. Get dashboard data..."
aws lambda invoke --function-name adr-scanner-dashboard-dev-v2 --payload '{}' /tmp/dash-response.json
cat /tmp/dash-response.json | python -m json.tool

echo ""
echo "5. Check AI assistant..."
aws lambda invoke --function-name adr-ai-assistant-dev --payload '{"body":"{\"question\":\"Which stocks crossed upper ADR?\"}"}' /tmp/ai-response.json
cat /tmp/ai-response.json | python -m json.tool

echo ""
echo "✅ End-to-end test complete!"
```

## Step 10: Switch to Real Fyers API

When ready to use real data:

```bash
# Update Lambda environment variable to real Fyers
aws lambda update-function-configuration \
  --function-name adr-calculation-dev \
  --environment Variables={FYERS_API_BASE=https://api.fyers.in/api/v3}

# Or update code to use real endpoint
# FYERS_API_BASE = "https://api.fyers.in/api/v3"

# Verify credentials are set in Secrets Manager
aws secretsmanager get-secret-value --secret-id fyers-api-credentials

# Run ADR calculation with real data
aws lambda invoke --function-name adr-calculation-dev --payload '{}' response.json
```

## Comparison: Test API vs Real Fyers

| Aspect | Test API | Real Fyers |
|--------|----------|-----------|
| **Cost** | ~$0 (AWS free tier) | $0 (free Standard plan) |
| **Rate Limits** | None (testing) | 50 symbols/batch, 100 WebSocket |
| **Data** | Mock realistic data | Real market data |
| **Availability** | Always on | Market hours + data delay |
| **Setup** | Simple (Flask) | Requires auth flow |
| **Scenarios** | Multiple (stable, volatile, etc.) | Single (real data) |
| **Latency** | <1s | 1-5s typical |
| **Validation** | Perfect for testing | Production use |

## Troubleshooting Integration

### "Lambda returns 500 error"

```bash
# Check logs
aws logs tail /aws/lambda/adr-calculation-dev --follow

# Common issues:
# 1. API endpoint wrong or unreachable
# 2. Credentials invalid or missing
# 3. Test API rate limited

# Verify API is reachable
curl https://abc123.execute-api.ap-south-1.amazonaws.com/dev/health
```

### "No ADR levels in DynamoDB"

```bash
# Check if Lambda ran successfully
aws lambda get-function-configuration --function-name adr-calculation-dev

# Check DynamoDB table exists
aws dynamodb describe-table --table-name adr-settings-dev

# Manually put a test item
aws dynamodb put-item \
  --table-name adr-settings-dev \
  --item '{
    "symbol": {"S": "TEST"},
    "adr_value": {"N": "100"},
    "upper_level": {"N": "1100"},
    "lower_level": {"N": "900"}
  }'

# Verify item was stored
aws dynamodb get-item \
  --table-name adr-settings-dev \
  --key '{"symbol": {"S": "TEST"}}'
```

### "Dashboard shows 0 crossings"

```bash
# Check ADR levels in DynamoDB
aws dynamodb scan --table-name adr-settings-dev | python -m json.tool

# If empty, run ADR calculation again
aws lambda invoke --function-name adr-calculation-dev --payload '{}' response.json

# If still empty, check Lambda logs
aws logs tail /aws/lambda/adr-calculation-dev --follow
```

## Documentation

- `README.md` — API reference
- `LOCAL_TESTING.md` — Local testing
- `GITHUB_ACTIONS_SETUP.md` — CI/CD setup
- `QUICKSTART.md` — Quick start
- `TROUBLESHOOTING.md` — Troubleshooting

## Next Steps

1. ✅ Test API deployed
2. ✅ ADR Scanner configured to use Test API
3. ✅ End-to-end testing complete
4. → Optimize mock scenarios for edge cases
5. → Load testing with concurrent requests
6. → Switch to real Fyers API for production
7. → Monitor performance and costs

## Questions?

Refer to the appropriate guide or check test logs.
