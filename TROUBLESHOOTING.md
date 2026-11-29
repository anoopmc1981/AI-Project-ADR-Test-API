# Troubleshooting Guide

Common issues and solutions for the Test API.

## Local Development

### "OSError: [Errno 48] Address already in use"

**Cause:** Another process is using port 5000.

**Solution (Linux/macOS):**
```bash
# Find process using port 5000
lsof -i :5000

# Kill the process
kill -9 <PID>

# Or use different port
PORT=5001 python app.py
```

**Solution (Windows):**
```bash
# Find process using port 5000
netstat -ano | findstr :5000

# Kill the process
taskkill /PID <PID> /F

# Or use different port
set PORT=5001
python app.py
```

### "ModuleNotFoundError: No module named 'flask'"

**Cause:** Dependencies not installed.

**Solution:**
```bash
# Install requirements
pip install -r requirements.txt

# Or install individually
pip install Flask==3.0.0
pip install Flask-CORS==4.0.0
```

### "Failed to decode JSON" when calling `/token`

**Cause:** Malformed JSON in request body.

**Solution:**
```bash
# Check JSON is valid
echo '{"appIdHash":"test","appType":"web","code":"test"}' | python -m json.tool

# Use curl with correct header
curl -X POST http://localhost:5000/token \
  -H "Content-Type: application/json" \
  -d '{"appIdHash":"test","appType":"web","code":"test"}'
```

### No data in `/history` response

**Cause:** Timestamp range is too small or invalid.

**Solution:**
```bash
# Check timestamp format (should be Unix timestamp)
from datetime import datetime, timedelta

now = datetime.utcnow()
range_from = int((now - timedelta(days=20)).timestamp())
range_to = int(now.timestamp())

print(f"From: {range_from}, To: {range_to}")
print(f"Days: {(range_to - range_from) / 86400}")

# Should be ~20 days
```

### `/quotes` returns empty data

**Cause:** Invalid symbol format or symbol not in NIFTY 50.

**Solution:**
```bash
# Check symbol format: NSE:SYMBOL-EQ
# Valid: NSE:INFY-EQ, NSE:TCS-EQ
# Invalid: INFY, NSE:INFY, INFY-EQ

# Check if symbol exists
curl http://localhost:5000/master | grep INFY

# If symbol exists, try single quote
curl "http://localhost:5000/quotes?symbols=NSE:INFY-EQ"
```

## AWS Deployment

### "failed to create S3 bucket: BucketAlreadyExists"

**Cause:** Bucket name already exists (S3 bucket names are globally unique).

**Solution:**
```bash
# Check if bucket exists
aws s3 ls s3://adr-test-api-code-471533886200/

# If exists, delete old code or use different account ID
aws s3 rm s3://adr-test-api-code-471533886200/adr-test-api-code.zip

# Or deploy.sh will skip creation and use existing
# Just make sure permissions are correct
```

### "InvalidParameterValueException: Invalid region: ap-south-1"

**Cause:** AWS region not set or invalid.

**Solution:**
```bash
# Set region
export AWS_REGION=ap-south-1

# Verify region is valid (us-east-1, eu-west-1, ap-south-1, etc.)
aws ec2 describe-regions --region-names ap-south-1
```

### "Insufficient permissions" in CloudFormation

**Cause:** IAM user/role doesn't have required permissions.

**Solution:**
1. Check IAM permissions:
```bash
aws iam get-user-policy --user-name <username> --policy-name <policy>
```

2. Ensure policy includes:
   - `cloudformation:*`
   - `lambda:*`
   - `apigateway:*`
   - `s3:*`
   - `iam:PassRole`

3. For GitHub Actions, verify OIDC role has correct policy (see `GITHUB_ACTIONS_SETUP.md`)

### "Lambda function updated, but API still returns old response"

**Cause:** API Gateway is caching response.

**Solution:**
```bash
# Wait 30 seconds for cache to expire
sleep 30

# Or immediately test with no-cache header
curl -H "Cache-Control: no-cache" http://localhost:5000/health

# Or redeploy API Gateway stage
aws cloudformation update-stack \
  --stack-name adr-test-api-stack \
  --use-previous-template
```

### "Stack creation failed: IAM role not found"

**Cause:** Lambda execution role wasn't created properly.

**Solution:**
```bash
# Check if role exists
aws iam get-role --role-name TestAPILambdaRole

# If not, delete stack and redeploy
aws cloudformation delete-stack --stack-name adr-test-api-stack
./deploy.sh

# Or manually create role
aws iam create-role \
  --role-name TestAPILambdaRole \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "lambda.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'

aws iam attach-role-policy \
  --role-name TestAPILambdaRole \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

### "Lambda function timeout"

**Cause:** Function taking too long (default 30s, max 900s).

**Solution:**
```bash
# Increase timeout
export LAMBDA_TIMEOUT=60
./deploy.sh

# Check CloudWatch logs for slow operations
aws logs tail /aws/lambda/adr-test-api --follow

# If consistently slow, increase memory (more CPU)
export LAMBDA_MEMORY=1024
./deploy.sh
```

### "API Gateway returns 502 Bad Gateway"

**Cause:** Lambda function error or not responding.

**Solution:**
```bash
# Check Lambda logs
aws logs tail /aws/lambda/adr-test-api --follow

# Check Lambda function exists
aws lambda get-function --function-name adr-test-api

# Test Lambda directly
aws lambda invoke \
  --function-name adr-test-api \
  --payload '{"httpMethod":"GET","path":"/health"}' \
  response.json

cat response.json
```

### "Cannot access API endpoint (403 Forbidden)"

**Cause:** API Gateway access denied or CORS issue.

**Solution:**
```bash
# Check API Gateway exists
aws apigateway get-rest-apis --query 'items[?name==`adr-test-api`]'

# Check Lambda has permission for API Gateway
aws lambda get-policy --function-name adr-test-api

# If not, add permission
aws lambda add-permission \
  --function-name adr-test-api \
  --statement-id AllowAPIGatewayInvoke \
  --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn 'arn:aws:execute-api:ap-south-1:471533886200:*/\*'
```

## GitHub Actions

### "Error: Credentials could not be resolved"

**Cause:** AWS_ROLE_ARN or AWS_ACCOUNT_ID incorrect or not set.

**Solution:**
1. Verify secrets:
```bash
gh secret list
```

2. Check secret values:
```bash
# Temporarily add to workflow to debug
- name: Debug secrets
  run: echo "Account ID length: ${#AWS_ACCOUNT_ID}"
```

3. Re-add secrets if needed:
```bash
gh secret set AWS_ACCOUNT_ID --body "471533886200"
gh secret set AWS_ROLE_ARN --body "arn:aws:iam::471533886200:role/github-actions-adr-test-api"
```

### "OIDC provider not found"

**Cause:** OIDC provider not created in AWS.

**Solution:**
```bash
# Check if provider exists
aws iam list-open-id-connect-providers

# If not, create it
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

### "AssumeRoleUnauthorizedOperation: User is not authorized to assume role"

**Cause:** Trust policy incorrect or workflow context doesn't match.

**Solution:**
1. Check trust policy:
```bash
aws iam get-role --role-name github-actions-adr-test-api --query Role.AssumeRolePolicyDocument
```

2. Verify it allows the correct repository:
   - Should have `token.actions.githubusercontent.com` as principal
   - Should match your GitHub organization and repo in conditions

3. Update trust policy if needed:
```bash
aws iam update-assume-role-policy \
  --role-name github-actions-adr-test-api \
  --policy-document file://trust-policy.json
```

### Workflow runs but deployment fails silently

**Cause:** CloudFormation errors not propagated to workflow.

**Solution:**
1. Check workflow logs for `deploy` step
2. Check CloudFormation stack status:
```bash
aws cloudformation describe-stacks --stack-name adr-test-api-stack \
  --query 'Stacks[0].{Status:StackStatus,Reason:StackStatusReason}'
```

3. Check stack events:
```bash
aws cloudformation describe-stack-events --stack-name adr-test-api-stack \
  --query 'StackEvents[?ResourceStatus==`CREATE_FAILED`]'
```

### "Artifact upload failed"

**Cause:** Deployment summary file not created or permissions issue.

**Solution:**
1. Check if file was created before upload step
2. Add debugging:
```yaml
- name: Check artifacts
  run: ls -la
```

3. Try with different artifact name:
```yaml
- name: Upload deployment summary
  uses: actions/upload-artifact@v3
  if: always()  # Upload even if previous step failed
  with:
    name: deployment-summary-${{ github.run_id }}
    path: DEPLOYMENT_SUMMARY.md
```

## Testing

### "pytest: command not found"

**Cause:** pytest not installed.

**Solution:**
```bash
pip install pytest
pytest --version
```

### "Test fails: 'AssertionError: 200 != 404'"

**Cause:** API endpoint not found or wrong path.

**Solution:**
1. Check endpoint spelling in test vs app.py
2. Test manually first:
```bash
curl http://localhost:5000/health
```

3. Run specific failing test with verbose output:
```bash
pytest tests/test_api.py::TestHealthEndpoint::test_health_check -v -s
```

### "Tests pass locally but fail in GitHub Actions"

**Cause:** Environment variables not set or dependencies missing.

**Solution:**
1. Add workflow step to verify environment:
```yaml
- name: Check environment
  run: |
    python --version
    pip list
    echo "Mock Scenario: $MOCK_SCENARIO"
```

2. Add debugging to test:
```python
def test_something():
    print(f"Flask environment: {app.config}")
    # ... rest of test
```

## Performance

### API responses are slow

**Cause:** Lambda cold start, insufficient memory, or slow operations.

**Solution:**
1. Check Lambda duration:
```bash
aws logs tail /aws/lambda/adr-test-api --follow --format short | grep Duration
```

2. Increase memory (improves CPU):
```bash
export LAMBDA_MEMORY=1024
./deploy.sh
```

3. Check if data generation is slow:
   - Profile historical data generation
   - Reduce data generation complexity

### High API latency (>5s)

**Cause:** Cold Lambda start or rate limiting.

**Solution:**
1. Warm up Lambda with health checks:
```bash
# Schedule periodic health checks
# Or add Reserved Concurrency to keep warm
```

2. Check CloudWatch metrics:
```bash
aws cloudwatch get-metric-statistics \
  --namespace AWS/Lambda \
  --metric-name Duration \
  --dimensions Name=FunctionName,Value=adr-test-api \
  --statistics Average,Maximum \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300
```

## Getting Help

1. **Check logs:**
   - Local: stdout from `python app.py`
   - AWS: `aws logs tail /aws/lambda/adr-test-api --follow`
   - GitHub Actions: Workflow run logs

2. **Search issues:**
   - GitHub repository issues
   - Stack Overflow
   - AWS documentation

3. **Collect diagnostics:**
```bash
# Create diagnostics file
cat > diagnostics.txt << EOF
AWS Account: $(aws sts get-caller-identity --query Account)
AWS Region: $AWS_REGION
Lambda Function: $(aws lambda get-function --function-name adr-test-api 2>&1)
API Gateway: $(aws apigateway get-rest-apis --query 'items[?name==`adr-test-api`]')
S3 Bucket: $(aws s3 ls s3://adr-test-api-code-*/2>&1)
Recent Logs:
$(aws logs tail /aws/lambda/adr-test-api --max-items 20)
EOF

# Share diagnostics for support
cat diagnostics.txt
```

## Still Stuck?

1. Review `README.md` for API reference
2. Check `GITHUB_ACTIONS_SETUP.md` for GitHub setup
3. Review `LOCAL_TESTING.md` for local testing
4. Look at `app.py` comments for code logic
5. Run test suite: `pytest -v`
