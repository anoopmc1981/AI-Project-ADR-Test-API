# GitHub Secrets Quick Setup (IAM Credentials Method)

You've chosen to use **IAM user credentials** instead of OIDC. This guide shows how to set them up.

## ✅ You Already Have

```
GitHub Secrets Created:
✅ AWS_ACCESS_KEY_ID
✅ AWS_SECRET_ACCESS_KEY
```

Perfect! You're ready to deploy.

## Verification

To verify your secrets are set up correctly:

```bash
# List secrets (doesn't show values)
gh secret list
```

**Expected output:**
```
AWS_ACCESS_KEY_ID     actions
AWS_SECRET_ACCESS_KEY actions
```

## How the Workflow Uses Your Secrets

The GitHub Actions workflow (`deploy.yml`) now uses your credentials like this:

```yaml
- name: Configure AWS credentials
  uses: aws-actions/configure-aws-credentials@v4
  with:
    aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
    aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
    aws-region: ap-south-1
```

This means:
1. GitHub reads your secrets from repository settings
2. Passes them securely to the workflow
3. AWS CLI/SDK uses them to deploy
4. Secrets are never exposed in logs

## Deployment Options

### Option 1: Automatic Deployment (Push to Main)

```bash
# Commits and pushes trigger automatic deployment
git commit -m "Update test API"
git push origin main

# Check workflow status
gh workflow list
gh run list --workflow deploy.yml
```

### Option 2: Manual Deployment (Choose Scenario)

Via GitHub CLI:
```bash
# Deploy with stable scenario (default)
gh workflow run deploy.yml

# Deploy with high volatility scenario
gh workflow run deploy.yml -f mock_scenario=high_volatility

# Deploy with no crossing scenario
gh workflow run deploy.yml -f mock_scenario=no_crossing
```

Via GitHub UI:
1. Go to **Actions** tab
2. Select **Deploy Test API to AWS** workflow
3. Click **Run workflow**
4. Choose branch and scenario
5. Click **Run workflow**

### Option 3: Manual Deployment (AWS CLI)

If you prefer to deploy locally:

```bash
# Set environment
export AWS_ACCESS_KEY_ID=your_key_here
export AWS_SECRET_ACCESS_KEY=your_secret_here
export AWS_REGION=ap-south-1

# Deploy
./deploy.sh
```

## Monitor Deployment

### Via GitHub

```bash
# Watch workflow run
gh workflow run deploy.yml --watch

# View recent runs
gh run list --workflow deploy.yml

# Check status of specific run
gh run view <RUN_ID>

# View logs
gh run view <RUN_ID> --log
```

### Via GitHub UI

1. Go to **Actions** tab
2. Click on the running workflow
3. See real-time logs

### Via AWS

```bash
# Check CloudFormation stack status
aws cloudformation describe-stacks \
  --stack-name adr-test-api-stack \
  --region ap-south-1 \
  --query 'Stacks[0].StackStatus'

# View Lambda logs
aws logs tail /aws/lambda/adr-test-api --follow --region ap-south-1
```

## Security Notes

Your setup is secure when:

✅ **Secrets are protected:**
- Only visible to you in GitHub Settings
- Not printed in workflow logs
- Encrypted at rest

⚠️ **Best practices:**
- Never commit secrets to git
- Rotate keys periodically (AWS best practice: every 90 days)
- Use IAM user with minimal permissions (not root account)
- Consider OIDC in future (more secure, see `GITHUB_ACTIONS_SETUP.md`)

## Troubleshooting

### "Credentials could not be resolved"

**Cause:** Secrets not found or misnamed

**Solution:**
```bash
# Verify secrets exist
gh secret list

# If missing, add them
gh secret set AWS_ACCESS_KEY_ID --body "your_key"
gh secret set AWS_SECRET_ACCESS_KEY --body "your_secret"

# Check secret names exactly match (case-sensitive):
# AWS_ACCESS_KEY_ID (not aws_access_key_id)
# AWS_SECRET_ACCESS_KEY (not aws_secret_access_key)
```

### "AccessDenied" / "UnauthorizedOperation"

**Cause:** IAM user doesn't have required permissions

**Solution:**
Attach this policy to your IAM user (least privilege):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "cloudformation:*",
        "lambda:*",
        "apigateway:*",
        "s3:*",
        "iam:CreateRole",
        "iam:DeleteRole",
        "iam:GetRole",
        "iam:PutRolePolicy",
        "iam:DeleteRolePolicy",
        "iam:PassRole",
        "logs:*",
        "cloudwatch:*"
      ],
      "Resource": "*"
    }
  ]
}
```

### "Failed to upload to S3"

**Cause:** S3 bucket already exists or permissions issue

**Solution:**
```bash
# Check if bucket exists
aws s3 ls s3://adr-test-api-code-${AWS_ACCOUNT_ID}/

# If exists, delete old code
aws s3 rm s3://adr-test-api-code-${AWS_ACCOUNT_ID}/adr-test-api-code.zip

# Or workflow will skip bucket creation and reuse
```

## First Deployment Walkthrough

### Step 1: Push to Main

```bash
cd AI-Project-ADR-Test-API
git add .
git commit -m "Ready to deploy test API"
git push origin main
```

### Step 2: Monitor Workflow

```bash
# Option A: GitHub CLI
gh workflow run deploy.yml --watch

# Option B: GitHub UI
# Go to Actions tab, watch the workflow
```

### Step 3: Get Endpoint

Once deployment completes:

```bash
# Via AWS CLI
aws cloudformation describe-stacks \
  --stack-name adr-test-api-stack \
  --query 'Stacks[0].Outputs[?OutputKey==`APIEndpoint`].OutputValue' \
  --output text

# Or check workflow logs for endpoint URL
```

### Step 4: Test API

```bash
# Replace with your endpoint
API_ENDPOINT="https://your-endpoint.execute-api.ap-south-1.amazonaws.com/dev"

# Test health
curl $API_ENDPOINT/health

# Test quotes
curl "$API_ENDPOINT/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ"
```

### Step 5: Integrate with ADR Scanner

```bash
# Update your ADR Lambda environment variable
aws lambda update-function-configuration \
  --function-name adr-calculation-dev \
  --environment Variables={FYERS_API_BASE=$API_ENDPOINT} \
  --region ap-south-1

# Run ADR calculation
aws lambda invoke \
  --function-name adr-calculation-dev \
  --payload '{}' \
  response.json \
  --region ap-south-1
```

## Command Reference

| Task | Command |
|------|---------|
| Deploy automatically | `git push origin main` |
| Deploy manually | `gh workflow run deploy.yml` |
| Deploy with scenario | `gh workflow run deploy.yml -f mock_scenario=high_volatility` |
| Monitor deployment | `gh workflow run deploy.yml --watch` |
| View logs | `gh run view <RUN_ID> --log` |
| List past runs | `gh run list --workflow deploy.yml` |

## Comparison: IAM vs OIDC

| Feature | IAM Credentials | OIDC |
|---------|-----------------|------|
| Setup time | 5 minutes | 15 minutes |
| Credentials | Long-lived | Short-lived (1 hour) |
| Stored in GitHub | Yes (encrypted) | No |
| Rotation needed | Yes (every 90 days) | No (automatic) |
| Security | Good | Better |
| Complexity | Simple | More complex |

Your choice (IAM) is fine for testing. For production, consider upgrading to OIDC (see `GITHUB_ACTIONS_SETUP.md`).

## Next Steps

1. ✅ Secrets configured
2. → Push to main or manually trigger workflow
3. → Monitor deployment
4. → Get API endpoint
5. → Integrate with ADR Scanner
6. → Run end-to-end test

## Support

**Still have questions?**
- See `QUICKSTART.md` for overview
- See `LOCAL_TESTING.md` for local deployment
- See `TROUBLESHOOTING.md` for common issues
- See `INTEGRATION_GUIDE.md` for ADR Scanner integration

---

**Happy Deploying!** 🚀
