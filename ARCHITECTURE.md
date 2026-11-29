# Test API Architecture

Complete architecture for the ADR Test API mock Fyers endpoint.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           GitHub (Repository)                            │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐  │
│  │  GitHub Actions Workflow (.github/workflows/deploy.yml)         │  │
│  │  - Triggered on push to main                                    │  │
│  │  - Uses OIDC for AWS authentication (no credentials in GitHub)  │  │
│  │  - Deploys CloudFormation stack                                 │  │
│  │  - Updates Lambda function code                                 │  │
│  │  - Runs smoke tests                                             │  │
│  └─────────────────────────────────────────────────────────────────┘  │
│                                    ↓                                     │
└────────────────────────────────────┼────────────────────────────────────┘
                                    │
                   ┌────────────────┴─────────────────┐
                   │                                  │
         ┌─────────▼──────────┐         ┌────────────▼─────────┐
         │   AWS IAM (OIDC)   │         │   AWS Secrets Mgr    │
         │                    │         │                      │
         │ ┌────────────────┐ │         │ ┌────────────────┐   │
         │ │ OIDC Provider  │ │         │ │ GitHub Secrets │   │
         │ │ token.actions. │ │         │ │ - AWS_ACCOUNT_ │   │
         │ │ githubusercontent │         │ │   ID           │   │
         │ └────────────────┘ │         │ │ - AWS_ROLE_ARN │   │
         │                    │         │ └────────────────┘   │
         │ ┌────────────────┐ │         │                      │
         │ │ IAM Role       │ │         │ ┌────────────────┐   │
         │ │ github-actions-│ │         │ │ Lambda Env Var │   │
         │ │ adr-test-api   │ │         │ │ FYERS_API_BASE │   │
         │ └────────────────┘ │         │ └────────────────┘   │
         └────────────────────┘         └──────────────────────┘
                   │                                  │
                   └────────────────┬─────────────────┘
                                    │
                   ┌────────────────▼─────────────────┐
                   │                                  │
         ┌─────────▼──────────┐         ┌────────────▼─────────┐
         │   AWS CloudFormation   │         │   Lambda Code       │
         │   (IaC)                │         │   (Deployment Pkg)  │
         │                        │         │                     │
         │ ┌────────────────────┐ │         │ ┌─────────────────┐ │
         │ │ Stack: adr-test-   │ │         │ │ S3 Bucket:      │ │
         │ │ api-stack          │ │         │ │ adr-test-api-   │ │
         │ │                    │ │         │ │ code-ACCOUNT_ID │ │
         │ │ ┌────────────────┐ │ │         │ │                 │ │
         │ │ │ Parameters     │ │ │         │ │ Contains:       │ │
         │ │ │ - MockScenario │ │ │         │ │ - app.py        │ │
         │ │ │ - LambdaMemory │ │ │         │ │ - Flask libs    │ │
         │ │ │ - LambdaTimeout│ │ │         │ │ - Dependencies  │ │
         │ │ └────────────────┘ │ │         │ └─────────────────┘ │
         │ └────────────────────┘ │         └─────────────────────┘
         └────────────────────────┘
                   │
         ┌─────────▼──────────────────────────────────────────┐
         │   AWS CloudFormation Creates/Updates:              │
         │                                                     │
         │  ┌──────────────────────────────────────────────┐  │
         │  │ 1. IAM Role (TestAPILambdaRole)              │  │
         │  │    - Trust policy for Lambda service         │  │
         │  │    - S3 read permissions for code bucket     │  │
         │  │    - CloudWatch Logs permissions             │  │
         │  └──────────────────────────────────────────────┘  │
         │                      │                              │
         │  ┌──────────────────▼─────────────────────────┐  │
         │  │ 2. Lambda Function (adr-test-api)         │  │
         │  │    - Runtime: Python 3.11                 │  │
         │  │    - Handler: lambda_handler.lambda_handler│  │
         │  │    - Memory: 512 MB (configurable)        │  │
         │  │    - Timeout: 30s (configurable)          │  │
         │  │    - Env Vars: MOCK_SCENARIO, DEBUG       │  │
         │  │    - Reserved Concurrency: 100            │  │
         │  └──────────────────────────────────────────┘  │
         │                      │                              │
         │  ┌──────────────────▼─────────────────────────┐  │
         │  │ 3. API Gateway REST API                    │  │
         │  │    - Resource: /                           │  │
         │  │    - Resource: /{proxy+}                   │  │
         │  │    - Methods: GET, POST, OPTIONS           │  │
         │  │    - Integration: Lambda (proxy)           │  │
         │  │    - Stage: dev                            │  │
         │  │    - CORS: Enabled (all origins)           │  │
         │  │    - Endpoint: https://...execute-api...   │  │
         │  └──────────────────────────────────────────┘  │
         │                      │                              │
         │  ┌──────────────────▼─────────────────────────┐  │
         │  │ 4. CloudWatch Logs                         │  │
         │  │    - Log Group: /aws/lambda/adr-test-api  │  │
         │  │    - Retention: 7 days                     │  │
         │  │    - Auto-created by Lambda execution      │  │
         │  └──────────────────────────────────────────┘  │
         │                      │                              │
         │  ┌──────────────────▼─────────────────────────┐  │
         │  │ 5. CloudWatch Alarms                       │  │
         │  │    - adr-test-api-errors                  │  │
         │  │      (Errors > 5 in 5 minutes)             │  │
         │  │    - adr-test-api-throttles               │  │
         │  │      (Throttles > 1 in 1 minute)           │  │
         │  │    - adr-test-api-gateway-errors          │  │
         │  │      (5xx errors > 5 in 5 minutes)         │  │
         │  │    - Action: CloudWatch logs only           │  │
         │  │    - Can add SNS topics for notifications   │  │
         │  └──────────────────────────────────────────┘  │
         │                      │                              │
         │  ┌──────────────────▼─────────────────────────┐  │
         │  │ 6. S3 Bucket (adr-lambda-code-*)           │  │
         │  │    - Versioning: Enabled                   │  │
         │  │    - Public Access: Blocked                │  │
         │  │    - Encryption: AES-256                   │  │
         │  │    - Lifecycle: Delete old versions 30d    │  │
         │  │    - Contents: Lambda deployment packages  │  │
         │  └──────────────────────────────────────────┘  │
         └────────────────────────────────────────────────┘
                            │
        ┌───────────────────┴────────────────────┐
        │                                        │
        ▼                                        ▼
  AWS Lambda                              API Gateway Endpoint
  Container                               https://abc123.execute-api
  (Flask App Running)                     .ap-south-1.amazonaws.com/dev
  
  Python 3.11                             REST Endpoints:
  - Flask app.py                          - GET /
  - Lambda handler wrapper                - GET /health
  - Flask-CORS enabled                    - POST /token
  - Requests routing                      - GET /history
  - Response formatting                   - GET /quotes
  - Error handling                        - GET /master
                                         
                                         CORS Headers:
                                         - Access-Control-Allow-Origin: *
                                         - Access-Control-Allow-Headers: *
                                         - Access-Control-Allow-Methods: *
```

## Request Flow

```
┌────────────────────────────────────────────────────────────────────┐
│ Client Request to Test API                                         │
│                                                                    │
│ curl "https://abc.execute-api.ap-south-1.amazonaws.com/dev/quotes │
│   ?symbols=NSE:INFY-EQ,NSE:TCS-EQ"                                │
└────────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────────────────┐
│ API Gateway                                                         │
│ - Route matching: /quotes → /{proxy+} → Lambda                   │
│ - Method: GET                                                      │
│ - Query parameters: symbols=...                                    │
│ - CORS pre-flight (if needed)                                      │
│ - Invoke Lambda with event                                         │
└────────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────────────────┐
│ Lambda Function (adr-test-api)                                     │
│ - Cold start (first request): ~1-3 seconds                        │
│ - Warm start (subsequent): ~200-500ms                             │
│ - Handler: lambda_handler.lambda_handler()                        │
│ - Parse API Gateway event                                         │
│ - Call Flask test client                                          │
└────────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────────────────┐
│ Flask Application                                                   │
│                                                                    │
│ 1. CORS handler                                                    │
│    - Add headers for cross-origin requests                        │
│                                                                    │
│ 2. Route matching (/quotes)                                        │
│    - Extract query parameters (symbols)                            │
│    - Validate parameters                                           │
│                                                                    │
│ 3. Business logic (get_quotes())                                   │
│    - Parse symbol list                                            │
│    - Check max 50 symbols                                         │
│    - For each symbol:                                              │
│      a. Get base price from NIFTY_50_DATA                        │
│      b. Get ADR % from NIFTY_50_DATA                             │
│      c. Get scenario from environment                             │
│      d. Generate realistic LTP using scenario rules               │
│      e. Generate volume (80-120% of average)                      │
│      f. Add timestamp                                              │
│    - Build response JSON                                          │
│                                                                    │
│ 4. Return response (JSON)                                          │
│    - Format: {"s": "ok", "data": {symbol: {...}}}                │
│    - HTTP 200 OK                                                  │
└────────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────────────────┐
│ Lambda Handler Wrapper (lambda_handler.py)                        │
│ - Convert Flask response to API Gateway format                    │
│ - Add CORS headers                                                │
│ - Return:                                                          │
│   {                                                                │
│     "statusCode": 200,                                             │
│     "body": "{...json...}",                                        │
│     "headers": {"Content-Type": "application/json", ...}          │
│   }                                                                │
└────────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────────────────┐
│ API Gateway                                                         │
│ - Convert Lambda response to HTTP response                        │
│ - Add headers                                                      │
│ - Return HTTP 200 to client                                        │
└────────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────────────────┐
│ CloudWatch Logs                                                     │
│ - Execution log: duration, memory used, etc.                      │
│ - Application log: print() statements from Flask                  │
│ - Retained for 7 days                                              │
│ - Searchable via AWS Console or CLI                                │
└────────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────────────────┐
│ Client Response                                                     │
│                                                                    │
│ HTTP/1.1 200 OK                                                    │
│ Content-Type: application/json                                    │
│ Access-Control-Allow-Origin: *                                    │
│                                                                    │
│ {                                                                  │
│   "s": "ok",                                                       │
│   "data": {                                                        │
│     "NSE:INFY-EQ": {                                               │
│       "ltp": 1875.5,                                               │
│       "volume": 1250000,                                           │
│       "timestamp": 1234567890,                                     │
│       "bid": 1875.45,                                              │
│       "ask": 1875.55                                               │
│     },                                                             │
│     "NSE:TCS-EQ": {...}                                            │
│   }                                                                │
│ }                                                                  │
└────────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    NIFTY_50_DATA Dictionary                 │
│                 (Hardcoded in app.py)                       │
│                                                             │
│  'INFY': {                                                  │
│    'token': '12345031',                                     │
│    'base_price': 1860,                                      │
│    'adr_pct': 2.0,                                          │
│    'avg_volume': 32500000                                   │
│  },                                                          │
│  'TCS': {...},                                              │
│  ...50 stocks total                                         │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
    /history            /quotes           /master
    endpoint           endpoint           endpoint
        │                   │                   │
        ▼                   ▼                   ▼
  Calculate ADR        Generate LTP      Build instrument
  from ranges          based on          master list
                       scenario          
  - Gets base price                     - Symbol
  - Calculates ADR %                    - Token
  - Generates OHLCV                     - Name
  - Repeats for period                  - Exchange
                                        - ISIN
        │                   │                   │
        ▼                   ▼                   ▼
  Return candles      Return quotes      Return instruments
  [timestamp,         {symbol: {         [{symbol: "...",
   open,              ltp: price,        token: "...",
   high,              volume: ...        ...
   low,               }}                 }]
   close,
   volume]
```

## Mock Data Generation

```
┌──────────────────────────────────────────────────────────┐
│                   Mock Scenario Selection                 │
│                                                          │
│  Environment Variable: MOCK_SCENARIO                     │
│  Values: stable, high_volatility, reversal, no_crossing │
└──────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┬───────────────────┐
        │                   │                   │                   │
        ▼                   ▼                   ▼                   ▼
      stable         high_volatility       reversal            no_crossing
        │                   │                   │                   │
        ▼                   ▼                   ▼                   ▼
    Daily range =     Daily range =       Daily range =       Daily range =
    base × 2%         base × 4%           base × 3%           base × 2%
                                          
    Price within:     Price within:       Price within:       Price within:
    0.3 × ADR band    1.5 × ADR band      ADR band (both      0.3 × ADR band
                                          upper & lower)      
        │                   │                   │                   │
        ▼                   ▼                   ▼                   ▼
    Few crossings    Many crossings     Upper & lower         No crossings
    (normal)         (stress test)      crossings (edge)      (baseline)
```

## Deployment Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   Local Development                         │
│                                                             │
│  Developer Machine                                          │
│  ├── Python 3.11                                            │
│  ├── Flask app (localhost:5000)                             │
│  ├── pip install requirements.txt                           │
│  └── python app.py                                          │
│                                                             │
│  Usage:                                                     │
│  - Quick iteration                                          │
│  - Debug mode enabled                                       │
│  - Auto-reload on file changes                             │
│  - Full Python stack trace on errors                        │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                   AWS Deployment                            │
│                                                             │
│  GitHub Push (main)                                         │
│  ├── GitHub Actions triggers                                │
│  ├── OIDC authentication to AWS                             │
│  ├── Package code into ZIP                                  │
│  ├── Upload to S3                                           │
│  ├── Deploy CloudFormation stack                            │
│  ├── Update Lambda function code                            │
│  ├── Run smoke tests                                        │
│  └── Deployment summary to Actions                          │
│                                                             │
│  Result:                                                    │
│  ├── Live API endpoint (HTTPS)                              │
│  ├── Auto-scalable (Lambda)                                 │
│  ├── Monitored (CloudWatch)                                 │
│  ├── Secured (IAM, OIDC)                                    │
│  └── Logged (CloudWatch Logs)                               │
└─────────────────────────────────────────────────────────────┘
```

## Cost Analysis

```
Component          Monthly Requests    Free Tier          Estimated Cost
─────────────────────────────────────────────────────────────────────────
Lambda             100,000             1,000,000          $0 (covered)
API Gateway        100,000             1,000,000          $0 (covered)
CloudWatch Logs    ~50 MB              5 GB               $0 (covered)
S3 Storage         1 deployment         5 GB               $0 (covered)
                   (~5 MB)
─────────────────────────────────────────────────────────────────────────
                   TOTAL MONTHLY                          $0 - $5
                                                          (within free tier)

Peak Usage Scenario: 1,000,000 monthly requests
- Lambda cost: $0.20 per 1M requests = ~$0.20
- API Gateway: $3.50 per 1M requests = ~$3.50
- CloudWatch: Logs exceed free tier (5 GB) → ~$0.50/GB = $0
- S3: Within free tier limits
─────────────────────────────────────────────────────────────────────────
                   PEAK MONTHLY                           ~$3.70

Comparison with Real Fyers:
Fyers API (free Standard plan) = $0
Test API (AWS) = $0 - $5
Savings by using Test API during development = Infinite (avoid real quota consumption)
```

## Scaling Considerations

```
Current Configuration:
├── Lambda Memory: 512 MB
├── Lambda Timeout: 30 seconds
├── Reserved Concurrency: 100
└── Cold start: ~1 second

Scaling Options:
├── Increase Memory (improves CPU):
│   └── 1024 MB → More processing power, faster execution
├── Increase Timeout:
│   └── 60 seconds → Longer running requests
├── Increase Concurrency:
│   └── 500+ → More simultaneous requests
└── Use Provisioned Concurrency:
    └── Eliminates cold starts, higher cost

For current use case (testing):
├── 512 MB memory: Sufficient
├── 30 second timeout: Sufficient
├── 100 concurrent: More than needed
└── Cost: Minimal
```

## Security Architecture

```
┌────────────────────────────────────────────────┐
│          GitHub Actions OIDC Flow              │
│                                                │
│ 1. GitHub generates OIDC token                │
│    - Signed with GitHub's private key          │
│    - Contains job details (repo, branch, etc.) │
│    - Short-lived (5 minutes)                   │
│                                                │
│ 2. GitHub Actions sends token to AWS          │
│    - via sts:AssumeRoleWithWebIdentity         │
│                                                │
│ 3. AWS IAM verifies token                      │
│    - Checks GitHub's public certificate       │
│    - Verifies token signature                  │
│    - Checks subject matches configured repo   │
│                                                │
│ 4. AWS issues temporary credentials            │
│    - Access Key ID (expires)                   │
│    - Secret Access Key (expires)               │
│    - Session Token                             │
│    - Duration: 1 hour default                  │
│                                                │
│ 5. GitHub Actions uses credentials             │
│    - Calls AWS API with temporary credentials │
│    - No long-lived secrets stored              │
│    - Automatically rotated each deployment     │
└────────────────────────────────────────────────┘

Advantages over static credentials:
├── No secrets stored in GitHub
├── Credentials expire automatically
├── Fine-grained permission control
├── Audit trail of all actions
└── Complies with security best practices
```

## Monitoring Architecture

```
┌──────────────────────────────────┐
│      Lambda Execution Event       │
│  (every request triggers)         │
└──────────────────────┬────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
    Duration      Memory Used    Errors/Logs
        │              │              │
        └──────────────┼──────────────┘
                       │
                       ▼
        ┌──────────────────────────────┐
        │   CloudWatch Metrics         │
        │                              │
        │ - Duration histogram         │
        │ - Memory utilization         │
        │ - Error count                │
        │ - Invocation count           │
        │ - Throttling count           │
        └──────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
    CloudWatch    CloudWatch       AWS
    Alarms         Logs            Console
        │              │              │
        └──────────────┼──────────────┘
                       │
                       ▼
            ┌──────────────────────┐
            │   Developer/Ops      │
            │  - Alert on errors   │
            │  - Review logs       │
            │  - Analyze metrics   │
            └──────────────────────┘
```

## Disaster Recovery

```
┌────────────────────────────────────────────┐
│            Backup & Recovery               │
│                                            │
│ Code                                       │
│ ├── GitHub repository (primary)           │
│ ├── S3 bucket (versioning enabled)        │
│ └── Local machine (developer backup)      │
│                                            │
│ Configuration                              │
│ ├── CloudFormation template (IaC)         │
│ ├── GitHub repository (source control)    │
│ └── AWS Parameter Store (secrets)         │
│                                            │
│ State                                      │
│ ├── CloudFormation stack metadata         │
│ ├── Lambda environment variables          │
│ └── CloudWatch logs (7-day retention)     │
│                                            │
│ Recovery Procedure                         │
│ ├── Delete failed stack                   │
│ ├── Re-deploy from CloudFormation         │
│ ├── Update Lambda environment              │
│ └── Run smoke tests                        │
│                                            │
│ RTO (Recovery Time Objective): ~5 minutes  │
│ RPO (Recovery Point Objective): 0 minutes  │
└────────────────────────────────────────────┘
```

---

**Last Updated:** 2024-11-29
**Version:** 1.0.0
