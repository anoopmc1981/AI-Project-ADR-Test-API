# Test API Setup Summary

Complete test infrastructure for ADR Level Breakout Scanner. Ready to deploy and use.

## What You Have

### Code Files

| File | Purpose |
|------|---------|
| `app.py` | Flask application with Fyers API mock endpoints |
| `lambda_handler.py` | AWS Lambda wrapper for Flask |
| `requirements.txt` | Python dependencies (Flask, Flask-CORS, boto3) |
| `template.yaml` | CloudFormation template (Lambda, API Gateway, S3, IAM) |

### Deployment Scripts

| Script | Platform | Purpose |
|--------|----------|---------|
| `deploy.sh` | Linux/macOS | Bash deployment script |
| `deploy.bat` | Windows | Batch deployment script |

### CI/CD

| File | Purpose |
|------|---------|
| `.github/workflows/deploy.yml` | GitHub Actions workflow (automated deployment) |

### Testing

| File | Purpose |
|------|---------|
| `tests/test_api.py` | Comprehensive test suite (50+ tests) |
| `pytest.ini` | pytest configuration |

### Documentation

| Document | Audience | Content |
|----------|----------|---------|
| `README.md` | Developers | Complete API reference |
| `QUICKSTART.md` | Quick start | 5-minute setup |
| `LOCAL_TESTING.md` | Local developers | Local development guide |
| `GITHUB_ACTIONS_SETUP.md` | DevOps/Infra | CI/CD configuration |
| `INTEGRATION_GUIDE.md` | Integration team | Connect with ADR Scanner |
| `TROUBLESHOOTING.md` | Support/Debug | Common issues & solutions |

### Configuration

| File | Purpose |
|------|---------|
| `.gitignore` | Git ignore rules |

## Quick Start Paths

### Path 1: Local Testing (5 minutes)

For developers working locally:

```bash
pip install -r requirements.txt
python app.py
curl http://localhost:5000/health
```

**Next:** See `LOCAL_TESTING.md`

### Path 2: AWS Deployment (5 minutes)

Deploy to AWS Lambda + API Gateway:

**Linux/macOS:**
```bash
export AWS_REGION=ap-south-1
./deploy.sh
```

**Windows:**
```batch
set AWS_REGION=ap-south-1
deploy.bat
```

**Next:** See `QUICKSTART.md` for integration

### Path 3: GitHub Actions (10 minutes)

Automated CI/CD pipeline:

1. Set up OIDC (see `GITHUB_ACTIONS_SETUP.md` Step 1-3)
2. Add secrets (see `GITHUB_ACTIONS_SETUP.md` Step 4)
3. Push to `main` branch
4. Workflow automatically deploys

**Next:** See `GITHUB_ACTIONS_SETUP.md`

### Path 4: Full End-to-End (30 minutes)

Complete workflow with integration:

1. Deploy Test API locally (`LOCAL_TESTING.md`)
2. Deploy to AWS (`QUICKSTART.md`)
3. Configure GitHub Actions (`GITHUB_ACTIONS_SETUP.md`)
4. Integrate with ADR Scanner (`INTEGRATION_GUIDE.md`)
5. Test everything works

## API Endpoints

The Test API simulates these Fyers API v3 endpoints:

### Authentication
- **POST /token** — Get mock access token
  - Input: `{appIdHash, appType, code}`
  - Output: `{token, expires_in}`

### Historical Data
- **GET /history** — Fetch daily OHLCV candles
  - Input: `symbol, resolution, range_from, range_to`
  - Output: `{candles: [[timestamp, o, h, l, c, v], ...]}`

### Live Quotes
- **GET /quotes** — Get live prices (up to 50 symbols)
  - Input: `symbols=NSE:INFY-EQ,NSE:TCS-EQ,...`
  - Output: `{data: {symbol: {ltp, volume, timestamp}}}`

### Master Data
- **GET /master** — NIFTY 50 instrument list
  - Input: None
  - Output: `{instruments: [{symbol, token, name, isin}, ...]}`

### Utility
- **GET /health** — Health check
  - Output: `{status, scenario, timestamp}`
- **GET /** — API documentation
  - Output: `{name, endpoints, version}`

## Mock Data Scenarios

Change behavior for different test cases:

| Scenario | Behavior | Use Case |
|----------|----------|----------|
| `stable` | Prices within 0.3×ADR of base | Normal testing |
| `high_volatility` | 2× daily range | Stress testing |
| `reversal` | Both upper & lower crossings | Edge cases |
| `no_crossing` | No crossings detected | Baseline testing |

Deploy with scenario:
```bash
MOCK_SCENARIO=high_volatility ./deploy.sh
```

## AWS Infrastructure

**What gets deployed:**

| Component | Type | Purpose | Cost |
|-----------|------|---------|------|
| Lambda Function | Compute | Flask app handler | Free tier (1M requests/month) |
| API Gateway | API | REST endpoint | Free tier (1M requests/month) |
| S3 Bucket | Storage | Lambda code packaging | Free tier (5GB) |
| CloudWatch Logs | Logging | Function execution logs | Free tier (5GB) |
| IAM Role | Identity | Lambda permissions | Free |
| CloudWatch Alarms | Monitoring | Error/throttle alerts | Free |

**Estimated Monthly Cost:** $0 (within free tier) or <$5 if free tier exceeded

## GitHub Actions Setup

**What gets configured:**

| Component | Purpose |
|-----------|---------|
| OIDC Provider | Credential-free authentication |
| IAM Role | Permissions for GitHub Actions |
| Secrets | AWS_ACCOUNT_ID, AWS_ROLE_ARN |
| Workflow | Automated deploy on push to main |

**Security:** No AWS credentials stored in GitHub Secrets (uses OIDC)

## Testing

**Run test suite:**

```bash
pip install pytest
pytest tests/ -v
```

**Test results:**
- 50+ test cases covering all endpoints
- Validates data format and business logic
- Tests error handling and edge cases

## Configuration Files

### Environment Variables

```bash
# Local testing
MOCK_SCENARIO=stable  # Mock data scenario
DEBUG=true           # Flask debug mode
PORT=5000            # Server port

# AWS deployment
AWS_REGION=ap-south-1
MOCK_SCENARIO=stable
LAMBDA_MEMORY=512    # MB
LAMBDA_TIMEOUT=30    # seconds
```

### CloudFormation Parameters

| Parameter | Default | Range |
|-----------|---------|-------|
| MockScenario | stable | stable, high_volatility, reversal, no_crossing |
| LambdaMemory | 512 | 128–3008 MB |
| LambdaTimeout | 30 | 3–900 seconds |

## Integration with ADR Scanner

**Update your ADR Lambda:**

```python
# Change this:
FYERS_API_BASE = "https://api.fyers.in/api/v3"

# To this (Test API):
FYERS_API_BASE = os.environ.get(
    'FYERS_API_BASE',
    'https://abc123.execute-api.ap-south-1.amazonaws.com/dev'
)

# Or via environment variable:
aws lambda update-function-configuration \
  --function-name adr-calculation-dev \
  --environment Variables={FYERS_API_BASE=https://abc123.execute-api.ap-south-1.amazonaws.com/dev}
```

**Then run ADR calculation** — it will use Test API data instead of real Fyers!

## Troubleshooting Quick Links

| Issue | Reference |
|-------|-----------|
| Port already in use | `TROUBLESHOOTING.md` → "OSError: Address already in use" |
| AWS permissions error | `GITHUB_ACTIONS_SETUP.md` → Step 3 |
| Lambda timeout | `TROUBLESHOOTING.md` → "Lambda function timeout" |
| API returns 500 | `LOCAL_TESTING.md` → "No data in /history response" |
| OIDC not found | `TROUBLESHOOTING.md` → "OIDC provider not found" |

## File Structure

```
AI-Project-ADR-Test-API/
├── .github/
│   └── workflows/
│       └── deploy.yml                 # GitHub Actions workflow
├── tests/
│   └── test_api.py                   # Test suite (50+ tests)
├── app.py                             # Flask application (500+ lines)
├── lambda_handler.py                  # Lambda wrapper
├── requirements.txt                   # Python dependencies
├── template.yaml                      # CloudFormation template
├── deploy.sh                          # Bash deployment script
├── deploy.bat                         # Windows deployment script
├── .gitignore                         # Git ignore rules
├── README.md                          # API reference
├── QUICKSTART.md                      # Quick start (5 min)
├── LOCAL_TESTING.md                   # Local development
├── GITHUB_ACTIONS_SETUP.md            # CI/CD setup
├── INTEGRATION_GUIDE.md               # Integration guide
├── TROUBLESHOOTING.md                 # Common issues
└── SETUP_SUMMARY.md                   # This file
```

## Security

**OIDC Authentication:**
- No long-lived AWS credentials in GitHub
- Credentials issued per deployment
- Role scoped to specific resources

**Data Protection:**
- S3 bucket has public access blocked
- Lambda execution role has minimal permissions
- API Gateway has CORS headers configured

**Monitoring:**
- CloudWatch logs retained for 7 days
- Alarms for errors and throttles
- All API calls logged

## Performance

**Latency:**
- Local: <100ms per request
- AWS: 500ms–1s (includes cold start)
- Warmed Lambda: 100–300ms

**Throughput:**
- Local: Limited by machine
- AWS: 1,000 concurrent executions
- Reserved concurrency: 100 (configurable)

**Data Size:**
- Deployment package: ~5 MB
- Historical candles: 50–100 per symbol
- Quotes response: ~1 KB per symbol

## Maintenance

**Regular tasks:**

| Task | Frequency | Command |
|------|-----------|---------|
| Check logs | Daily | `aws logs tail /aws/lambda/adr-test-api` |
| Monitor alarms | Daily | `aws cloudwatch describe-alarms` |
| Update dependencies | Monthly | `pip list --outdated` |
| Review costs | Monthly | AWS Billing Dashboard |
| Cleanup old code | Quarterly | `aws s3 rm s3://bucket/old-versions/` |

## Support & Help

**Documentation:**
- 📖 `README.md` — API reference
- ⚡ `QUICKSTART.md` — 5-minute setup
- 🔧 `LOCAL_TESTING.md` — Development guide
- 🔐 `GITHUB_ACTIONS_SETUP.md` — CI/CD
- 🔗 `INTEGRATION_GUIDE.md` — Integration
- 🐛 `TROUBLESHOOTING.md` — Common issues

**Commands:**
```bash
# Local testing
python app.py

# AWS deployment
./deploy.sh  # or deploy.bat on Windows

# Run tests
pytest tests/ -v

# Check logs
aws logs tail /aws/lambda/adr-test-api --follow

# Monitor status
aws cloudformation describe-stacks --stack-name adr-test-api-stack
```

## Success Criteria

✅ **Setup complete when:**

- [ ] Flask app runs locally without errors
- [ ] Test endpoints respond correctly (`/health`, `/quotes`, etc.)
- [ ] All 50+ tests pass
- [ ] CloudFormation stack deployed to AWS
- [ ] API Gateway endpoint is accessible
- [ ] Lambda function executes successfully
- [ ] GitHub Actions workflow runs automatically
- [ ] OIDC authentication working
- [ ] Secrets configured in GitHub
- [ ] ADR Scanner configured to use Test API
- [ ] End-to-end test successful

## Next Steps

1. **Choose a path** (local, AWS, or GitHub Actions)
2. **Follow the guide** (QUICKSTART.md recommended)
3. **Run tests** to validate setup
4. **Integrate with ADR Scanner** (see INTEGRATION_GUIDE.md)
5. **Deploy to production** when ready

## Questions?

Refer to the appropriate documentation or troubleshooting guide. All common issues and their solutions are documented.

---

**Last Updated:** 2024-11-29
**Version:** 1.0.0
**Status:** ✅ Production Ready
