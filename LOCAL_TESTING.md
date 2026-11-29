# Local Testing Guide

Run the test API locally for development and testing before deploying to AWS.

## Setup

### Prerequisites

- Python 3.11+
- pip (Python package manager)

### Install Dependencies

```bash
pip install -r requirements.txt
pip install pytest  # For running tests
```

## Running Locally

### 1. Start the Flask Server

```bash
python app.py
```

The server will start on `http://localhost:5000`

**Output:**
```
 * Running on http://127.0.0.1:5000
 * Press CTRL+C to quit
```

### 2. Test Endpoints

Open another terminal and test:

#### Health Check
```bash
curl http://localhost:5000/health
```

**Response:**
```json
{
  "status": "ok",
  "scenario": "stable",
  "timestamp": "2024-11-29T10:30:45.123456"
}
```

#### Get Token
```bash
curl -X POST http://localhost:5000/token \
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
  "s": "ok",
  "token": "abc123def456...",
  "expires_in": 86400
}
```

#### Get Quotes (10 Stocks)
```bash
curl "http://localhost:5000/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ,NSE:WIPRO-EQ,NSE:RELIANCE-EQ,NSE:HDFCBANK-EQ,NSE:ICICIBANK-EQ,NSE:SBIN-EQ,NSE:HINDUNILVR-EQ,NSE:BHARTIARTL-EQ,NSE:HDFC-EQ"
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
    ...
  }
}
```

#### Get Historical Data (ADR Calculation)
```bash
curl "http://localhost:5000/history?symbol=NSE:INFY-EQ&resolution=D&range_from=1234567890&range_to=1234654290"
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

#### Get NIFTY 50 Master
```bash
curl "http://localhost:5000/master"
```

## Running Tests

### Run All Tests
```bash
pytest
```

**Output:**
```
tests/test_api.py::TestTokenEndpoint::test_token_generation PASSED
tests/test_api.py::TestTokenEndpoint::test_token_missing_params PASSED
tests/test_api.py::TestHistoryEndpoint::test_history_valid_symbol PASSED
...

======================== 50 passed in 2.34s ========================
```

### Run Specific Test Class
```bash
pytest tests/test_api.py::TestQuotesEndpoint -v
```

### Run Specific Test
```bash
pytest tests/test_api.py::TestQuotesEndpoint::test_quotes_single_symbol -v
```

### Run with Coverage
```bash
pip install pytest-cov
pytest --cov=. tests/
```

## Mock Scenarios

Change the mock scenario for testing different behaviors:

### Stable Scenario (Default)
```bash
MOCK_SCENARIO=stable python app.py
```

Stocks stay close to base price (within 0.3 × ADR).

### High Volatility
```bash
MOCK_SCENARIO=high_volatility python app.py
```

Daily range is 2× normal (stress testing).

### Reversal
```bash
MOCK_SCENARIO=reversal python app.py
```

Stocks cross both upper and lower ADR levels (edge case testing).

### No Crossing
```bash
MOCK_SCENARIO=no_crossing python app.py
```

No stocks cross ADR levels (baseline testing).

## Integration Testing with ADR Lambda

### 1. Update ADR Lambda Config

Edit your `adr_calculation.py` or Lambda environment variable:

```python
FYERS_API_BASE = "http://localhost:5000"  # Local
# or
FYERS_API_BASE = "https://api-test-endpoint.execute-api.ap-south-1.amazonaws.com/dev"  # AWS
```

### 2. Run ADR Calculation

```bash
python adr_calculation.py
```

This will:
1. Call `/token` to get mock Fyers token
2. Call `/history` for each NIFTY 50 stock
3. Calculate ADR levels
4. Store in DynamoDB

### 3. Run Dashboard Lambda

```bash
python app.py
```

This will:
1. Query DynamoDB for ADR levels
2. Fetch `/quotes` to detect crossings
3. Return dashboard data

### 4. Test AI Assistant

```bash
curl -X POST http://localhost:5000/ai-query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Which stocks crossed the upper ADR level?"
  }'
```

## Performance Testing

### Load Testing (Locust)

```bash
pip install locust

cat > locustfile.py << 'EOF'
from locust import HttpUser, task, between

class TestAPIUser(HttpUser):
    wait_time = between(1, 3)
    
    @task(1)
    def health(self):
        self.client.get("/health")
    
    @task(5)
    def quotes(self):
        self.client.get("/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ,NSE:WIPRO-EQ")
    
    @task(2)
    def history(self):
        self.client.get("/history?symbol=NSE:INFY-EQ&resolution=D&range_from=1234567890&range_to=1234654290")
EOF

locust -f locustfile.py --host=http://localhost:5000
```

Then open http://localhost:8089 for the UI.

### Monitor Latency

```bash
while true; do
  time curl -s http://localhost:5000/health > /dev/null
  sleep 1
done
```

## Debugging

### Enable Debug Mode

```bash
DEBUG=true python app.py
```

Enables Flask debug mode with auto-reloading.

### View Logs

Flask logs are printed to stdout:

```
 * Running on http://127.0.0.1:5000
 * Debug mode: on
 * Press CTRL+C to quit
 * Restarting with reloader
...
```

### Check Data Consistency

Verify mock data is realistic:

```bash
# Get quotes multiple times and verify consistency
for i in {1..5}; do
  curl -s "http://localhost:5000/quotes?symbols=NSE:INFY-EQ" | jq '.data."NSE:INFY-EQ".ltp'
  sleep 1
done
```

Prices should vary but stay within ADR band (stable scenario).

## Troubleshooting

### Port Already in Use
```bash
# Windows
netstat -ano | findstr :5000

# macOS/Linux
lsof -i :5000
```

Kill the process or use a different port:
```bash
PORT=5001 python app.py
```

### Dependencies Not Installing
```bash
# Upgrade pip
pip install --upgrade pip

# Install dependencies one by one
pip install Flask==3.0.0
pip install Flask-CORS==4.0.0
pip install boto3==1.28.85
```

### Historical Data Empty
Check that the timestamp range is reasonable:

```python
from datetime import datetime, timedelta

now = datetime.utcnow()
range_from = int((now - timedelta(days=30)).timestamp())
range_to = int(now.timestamp())

print(f"Range: {range_from} to {range_to}")
print(f"Days: {(range_to - range_from) / 86400}")
```

## Next Steps

1. **Local testing complete** → Deploy to AWS: `./deploy.sh`
2. **AWS deployment complete** → Point ADR Lambda to test API endpoint
3. **Full end-to-end test** → Run ADR calculation and check dashboard
4. **Production ready** → Switch ADR Lambda to real Fyers API endpoint (single config change)

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MOCK_SCENARIO` | `stable` | Mock data scenario |
| `DEBUG` | `false` | Flask debug mode |
| `PORT` | `5000` | Server port |
| `FLASK_ENV` | `development` | Flask environment |

## Support

For issues, check:
- `README.md` — API overview
- `app.py` — Source code with comments
- `tests/test_api.py` — Test examples
- GitHub Issues — Report bugs
