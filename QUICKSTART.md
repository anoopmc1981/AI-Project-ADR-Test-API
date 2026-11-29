# Quick Start Guide

Get the Test API running in 5 minutes.

## Local Testing (1 minute)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the server
python app.py

# 3. In another terminal, test the API
curl http://localhost:5000/health
```

**Output:**
```json
{
  "status": "ok",
  "scenario": "stable",
  "timestamp": "2024-11-29T10:30:45.123456"
}
```

✅ API is working!

## AWS Deployment (5 minutes)

### On Linux/macOS

```bash
# 1. Configure AWS
export AWS_REGION=ap-south-1
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export MOCK_SCENARIO=stable

# 2. Deploy
./deploy.sh
```

### On Windows

```batch
# 1. Set environment
set AWS_REGION=ap-south-1
set MOCK_SCENARIO=stable

# 2. Deploy
deploy.bat
```

**Output (at end):**
```
API Endpoint: https://k4lkh87k36.execute-api.ap-south-1.amazonaws.com/dev

✓ Deployment Complete!
```

✅ API is live on AWS!

## GitHub Actions Automation (5 minutes)

### 1. Set Up Secrets

```bash
# Get your AWS Account ID
aws sts get-caller-identity --query Account --output text
# Output: 471533886200

# Get your Role ARN
aws iam get-role --role-name github-actions-adr-test-api --query Role.Arn --output text
# Output: arn:aws:iam::471533886200:role/github-actions-adr-test-api
```

### 2. Add Secrets to GitHub

Go to your repository → Settings → Secrets and variables → Actions

Add:
- `AWS_ACCOUNT_ID`: `471533886200`
- `AWS_ROLE_ARN`: `arn:aws:iam::471533886200:role/github-actions-adr-test-api`

### 3. Trigger Deployment

```bash
# Push to main (or use GitHub UI)
git push origin main

# Or manually trigger
gh workflow run deploy.yml -f mock_scenario=stable
```

✅ Workflow deploys automatically!

## Test the API

### Get Quotes (Crossing Detection)

```bash
curl "https://k4lkh87k36.execute-api.ap-south-1.amazonaws.com/dev/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ,NSE:WIPRO-EQ"
```

### Get Historical Data (ADR Calculation)

```bash
curl "https://k4lkh87k36.execute-api.ap-south-1.amazonaws.com/dev/history?symbol=NSE:INFY-EQ&resolution=D&range_from=1234567890&range_to=1234654290"
```

### Get Token

```bash
curl -X POST https://k4lkh87k36.execute-api.ap-south-1.amazonaws.com/dev/token \
  -H "Content-Type: application/json" \
  -d '{"appIdHash":"test","appType":"web","code":"test"}'
```

## Use in ADR Scanner

Update your ADR Lambda environment variable:

```python
FYERS_API_BASE = "https://k4lkh87k36.execute-api.ap-south-1.amazonaws.com/dev"
```

Then run ADR calculation — it will use the test API instead of real Fyers!

## Change Mock Scenario

Deploy with different data scenario:

```bash
# Windows
set MOCK_SCENARIO=high_volatility
deploy.bat

# Linux/macOS
MOCK_SCENARIO=high_volatility ./deploy.sh
```

**Available scenarios:**
- `stable` — Realistic small ADR
- `high_volatility` — 2x daily range
- `reversal` — Both upper and lower crossings
- `no_crossing` — No ADR crossings

## Run Tests

```bash
# Install test dependencies
pip install pytest

# Run all tests
pytest

# Run specific test
pytest tests/test_api.py::TestQuotesEndpoint -v
```

## Troubleshooting

### "Port already in use"

```bash
# Windows
netstat -ano | findstr :5000

# macOS/Linux
lsof -i :5000

# Kill the process
# Then restart app
```

### "AccessDenied" in GitHub Actions

Check OIDC setup:
```bash
aws iam list-open-id-connect-providers
aws iam get-role --role-name github-actions-adr-test-api
```

See `GITHUB_ACTIONS_SETUP.md` for full setup.

### API returns 500 error

Check CloudWatch logs:
```bash
aws logs tail /aws/lambda/adr-test-api --follow
```

## Next Steps

1. ✅ Test API running locally
2. ✅ Deployed to AWS
3. ✅ GitHub Actions working
4. → Update ADR Lambda to use test API
5. → Run ADR calculation and verify crossings
6. → Run dashboard and check results
7. → Test AI assistant queries
8. → Switch to real Fyers API when ready

## Full Documentation

- `README.md` — Complete API reference
- `LOCAL_TESTING.md` — Detailed local testing guide
- `GITHUB_ACTIONS_SETUP.md` — GitHub Actions configuration
- `app.py` — Source code with comments

## Support

**Issue?** Check the relevant guide:
- Port conflicts → `LOCAL_TESTING.md`
- AWS errors → `GITHUB_ACTIONS_SETUP.md`
- API behavior → `README.md`
