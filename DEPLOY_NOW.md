# Deploy Now! 🚀

Your GitHub secrets are ready. Deploy the Test API immediately.

## 3 Deployment Options

### Option 1: Automatic Deployment (Recommended - Push to Main)

**Simplest approach** — Just push your changes:

```bash
cd d:\Project\Git-AI-Projects\AI-Project-ADR-Test-API

# If you haven't already committed the changes
git add .
git commit -m "Deploy test API"

# Push to main (triggers automatic deployment)
git push origin main
```

**What happens:**
1. GitHub detects push to `main`
2. GitHub Actions workflow starts automatically
3. Workflow deploys to AWS using your credentials
4. Takes ~5-10 minutes

**Monitor deployment:**
```bash
# Watch in real-time
gh workflow run deploy.yml --watch

# Or go to GitHub UI: Actions tab → Deploy Test API to AWS
```

---

### Option 2: Manual Deployment via GitHub UI

**No command line needed** — Use GitHub's web interface:

1. Go to your repository on GitHub
2. Click **Actions** tab
3. Click **Deploy Test API to AWS** workflow
4. Click **Run workflow** button
5. Choose:
   - Branch: `main`
   - Scenario: `stable` (default)
6. Click **Run workflow**
7. Watch the workflow execute in real-time

**Output:**
You'll see a deployment summary with:
- ✅ API endpoint URL
- ✅ Lambda function ARN
- ✅ S3 bucket name
- ✅ CloudFormation stack status

---

### Option 3: Manual Deployment via AWS CLI (Local)

**Deploy from your machine:**

```bash
cd d:\Project\Git-AI-Projects\AI-Project-ADR-Test-API

# Set your AWS credentials (if not already in environment)
set AWS_ACCESS_KEY_ID=your_key_here
set AWS_SECRET_ACCESS_KEY=your_secret_here
set AWS_REGION=ap-south-1

# Deploy
deploy.bat
```

**Output:**
```
✓ Deployment Complete!

API Endpoint: https://abc123.execute-api.ap-south-1.amazonaws.com/dev
```

---

## After Deployment: Test It Works

### 1. Get Your API Endpoint

**From workflow logs (GitHub Actions):**
```
Check GitHub Actions run → Look for "API Endpoint:" in logs
```

**From AWS CLI:**
```bash
aws cloudformation describe-stacks ^
  --stack-name adr-test-api-stack ^
  --region ap-south-1 ^
  --query "Stacks[0].Outputs[?OutputKey=='APIEndpoint'].OutputValue" ^
  --output text
```

**Expected output:**
```
https://abc123def456.execute-api.ap-south-1.amazonaws.com/dev
```

### 2. Test API Health

```bash
# Replace with your endpoint
curl https://abc123def456.execute-api.ap-south-1.amazonaws.com/dev/health
```

**Expected response:**
```json
{
  "status": "ok",
  "scenario": "stable",
  "timestamp": "2024-11-29T10:30:45.123456"
}
```

✅ **If you see this, deployment is successful!**

### 3. Test Get Quotes

```bash
curl "https://abc123def456.execute-api.ap-south-1.amazonaws.com/dev/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ,NSE:WIPRO-EQ"
```

**Expected response:**
```json
{
  "s": "ok",
  "data": {
    "NSE:INFY-EQ": {"ltp": 1875.5, "volume": 1250000, ...},
    "NSE:TCS-EQ": {"ltp": 3310.0, "volume": 950000, ...},
    "NSE:WIPRO-EQ": {"ltp": 445.0, "volume": 1100000, ...}
  }
}
```

✅ **API is working!**

---

## Next: Integrate with ADR Scanner

Once your Test API is deployed:

```bash
# Update your ADR Lambda to use Test API
aws lambda update-function-configuration \
  --function-name adr-calculation-dev \
  --environment Variables={FYERS_API_BASE=https://abc123def456.execute-api.ap-south-1.amazonaws.com/dev} \
  --region ap-south-1

# Run ADR calculation (uses mock data from Test API)
aws lambda invoke \
  --function-name adr-calculation-dev \
  --payload '{}' \
  response.json \
  --region ap-south-1

# Check results
type response.json
```

---

## Troubleshooting Quick Links

| Issue | Fix |
|-------|-----|
| "GitHub workflow won't start" | Check secrets are added (`gh secret list`) |
| "AWS deployment fails" | Check IAM permissions, see TROUBLESHOOTING.md |
| "API returns 500 error" | Check CloudWatch logs: `aws logs tail /aws/lambda/adr-test-api --follow` |
| "Can't connect to endpoint" | Verify URL is correct, check API Gateway exists |
| "Credentials error in workflow" | Re-add secrets: `gh secret set AWS_ACCESS_KEY_ID --body "key"` |

---

## Deployment Status Checklist

Track your deployment:

- [ ] Git changes committed (`git log --oneline -1`)
- [ ] Pushed to main branch (`git push origin main`)
- [ ] GitHub Actions workflow started (`gh run list`)
- [ ] Workflow completed successfully
- [ ] API endpoint returned
- [ ] Health check passes (`curl /health`)
- [ ] Quotes endpoint works (`curl /quotes`)
- [ ] ADR Lambda updated with Test API endpoint
- [ ] ADR calculation runs successfully
- [ ] Dashboard displays mock crossing data

---

## Command Reference

| Task | Command |
|------|---------|
| View all secrets | `gh secret list` |
| Update a secret | `gh secret set NAME --body "value"` |
| View deployments | `gh run list --workflow deploy.yml` |
| Watch deployment | `gh workflow run deploy.yml --watch` |
| View logs | `gh run view <RUN_ID> --log` |
| Get API endpoint | `aws cloudformation describe-stacks --stack-name adr-test-api-stack --query "Stacks[0].Outputs[?OutputKey=='APIEndpoint'].OutputValue" --output text` |
| View Lambda logs | `aws logs tail /aws/lambda/adr-test-api --follow` |
| Delete stack (cleanup) | `aws cloudformation delete-stack --stack-name adr-test-api-stack` |

---

## Expected Timeline

| Step | Time | Status |
|------|------|--------|
| Commit & push | 1 min | ⏱️ |
| GitHub workflow starts | 1 min | ⏱️ |
| Package code | 1 min | ⏱️ |
| Upload to S3 | 1 min | ⏱️ |
| Deploy CloudFormation | 3-5 min | ⏱️ |
| Update Lambda | 1 min | ⏱️ |
| Run smoke tests | 1 min | ⏱️ |
| **TOTAL** | **~10-15 min** | ✅ |

---

## Success Indicators

✅ **Deployment successful when:**

1. GitHub Actions workflow completes (green checkmark)
2. CloudFormation stack shows "CREATE_COMPLETE" status
3. Lambda function exists and is executable
4. API Gateway endpoint is accessible
5. Health check returns 200 OK
6. Quotes endpoint returns mock data
7. No errors in CloudWatch logs

---

## Support

**Something wrong?**

1. **Check workflow logs** — GitHub Actions > Workflow run > Logs
2. **Check Lambda logs** — `aws logs tail /aws/lambda/adr-test-api --follow`
3. **Check CloudFormation** — `aws cloudformation describe-stack-events --stack-name adr-test-api-stack`
4. **See documentation** — TROUBLESHOOTING.md or GITHUB_SECRETS_QUICK_SETUP.md

---

## Advanced: Multiple Deployments

Deploy **different scenarios** to separate endpoints:

```bash
# Deploy stable scenario (default)
gh workflow run deploy.yml -f mock_scenario=stable

# Deploy high volatility (stress test)
gh workflow run deploy.yml -f mock_scenario=high_volatility

# Deploy no crossing (baseline)
gh workflow run deploy.yml -f mock_scenario=no_crossing
```

Each creates a separate CloudFormation stack with the scenario configured.

---

## Final Checklist

Before you start:
- ✅ GitHub secrets configured (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
- ✅ Repository cloned locally
- ✅ Git configured (`git config user.email`, `git config user.name`)
- ✅ AWS credentials have required permissions

---

## Ready? Let's Go! 🚀

**Pick your deployment method above and start now.**

```bash
# Quickest: Push to main
git push origin main
```

---

**Questions?** See GITHUB_SECRETS_QUICK_SETUP.md or TROUBLESHOOTING.md

**Next step after deployment:** See INTEGRATION_GUIDE.md to connect with ADR Scanner
