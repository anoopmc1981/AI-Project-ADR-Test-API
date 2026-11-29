# ADR Scanner Test API

Mock Fyers API for testing ADR Level Breakout Stock Scanner before production integration.

## Overview

This test API simulates the Fyers API v3 endpoints with realistic NIFTY 50 stock data, allowing you to:
- Test ADR calculation logic
- Verify crossing detection
- Validate dashboard display
- Test AI assistant queries
- Ensure end-to-end workflow without consuming real Fyers API quota

## Features

- **Historical Data Endpoint** — Returns realistic daily OHLCV candles for 14-50 day periods
- **Quote API** — Live quote data for up to 50 symbols at once
- **Token Generation** — Mock Fyers token endpoint for OAuth flow testing
- **Symbol Master** — NIFTY 50 instrument list with ISIN and tokens
- **Realistic Price Movements** — Generates ADR crossings deterministically for test scenarios

## Deployment

### Local Testing

```bash
cd test-api
pip install -r requirements.txt
python app.py
```

### AWS Deployment (Low-Cost)

Deploy to AWS Lambda + API Gateway using CloudFormation:

```bash
./deploy.sh
```

This creates:
- API Gateway REST API (free tier covered)
- Lambda function (1 GB, ~1 second execution, free tier covered)
- CloudWatch Logs (free tier covered)
- S3 bucket for Lambda code packaging

**Estimated cost:** $0 (within free tier) or <$5/month if free tier exceeded.

## Configuration

Set environment variables or use `config.json`:

```json
{
  "MOCK_SCENARIO": "stable",
  "MARKET_HOURS_START": "09:15",
  "MARKET_HOURS_END": "15:30",
  "TIMEZONE": "Asia/Kolkata"
}
```

**Scenarios:**
- `stable` — Realistic ADR crossings (default)
- `high_volatility` — 2x daily range (stress test)
- `reversal` — Stocks crossing both upper and lower (edge case test)
- `no_crossing` — No crossings detected (baseline test)

## API Endpoints

### `POST /token`
Get mock Fyers access token.

```bash
curl -X POST http://localhost:8000/token \
  -H "Content-Type: application/json" \
  -d '{
    "appIdHash": "DW15PBJR9W",
    "appType": "web",
    "code": "FAL13275"
  }'
```

**Response:**
```json
{
  "token": "mock_token_abc123xyz...",
  "expires_in": 86400
}
```

### `GET /history?symbol=NSE:INFY-EQ&resolution=D&range_from=X&range_to=Y`
Fetch historical daily candles (ADR calculation).

```bash
curl "http://localhost:8000/history?symbol=NSE:INFY-EQ&resolution=D&range_from=1234567890&range_to=1234654290"
```

**Response:**
```json
{
  "s": "ok",
  "candles": [
    [1234567890, 1850, 1900, 1840, 1880, 1250000],
    [1234654290, 1880, 1920, 1870, 1915, 1300000]
  ]
}
```

### `GET /quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ,...`
Fetch live quotes (crossing detection).

```bash
curl "http://localhost:8000/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ"
```

**Response:**
```json
{
  "s": "ok",
  "data": {
    "NSE:INFY-EQ": {
      "ltp": 1875.5,
      "volume": 1250000,
      "timestamp": 1234567890
    },
    "NSE:TCS-EQ": {
      "ltp": 3310.0,
      "volume": 950000,
      "timestamp": 1234567890
    }
  }
}
```

### `GET /master`
Fetch NIFTY 50 symbol list.

```bash
curl "http://localhost:8000/master"
```

## GitHub Actions Integration

Configure these secrets in your GitHub repository:

```
AWS_ACCOUNT_ID=471533886200
AWS_REGION=ap-south-1
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
TEST_API_ENDPOINT=https://api-test.example.com
```

Workflow deploys and tests automatically on each push.

## Testing

Run test suite:

```bash
pytest tests/
```

Test scenarios:
- `test_token_generation.py` — Token endpoint
- `test_historical_data.py` — ADR calculation inputs
- `test_quotes_api.py` — Crossing detection inputs
- `test_crossing_scenarios.py` — All crossing cases (upper, lower, reversal, none)

## Integration with ADR Scanner

Point your ADR Lambda to this test API:

```python
FYERS_API_BASE = "https://test-api-endpoint.execute-api.ap-south-1.amazonaws.com/dev"
```

Then run your ADR calculation:
- ADR values computed from mock historical data
- Crossings detected from mock live quotes
- Full end-to-end workflow validated

## Next Steps

1. Deploy test API to AWS
2. Update ADR Lambda to use test API endpoint
3. Run ADR calculation Lambda
4. Verify dashboard shows crossings
5. Test AI assistant queries
6. Once validated, switch to real Fyers API endpoint (single config change)

## Support

See `TROUBLESHOOTING.md` for common issues.
