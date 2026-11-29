# GitHub Actions Setup Guide

Configure GitHub Secrets for automated deployment of Test API to AWS using OIDC (no hardcoded credentials).

## Overview

This setup uses **OIDC (OpenID Connect)** to authenticate GitHub Actions with AWS, avoiding the need to store long-lived AWS credentials in GitHub Secrets.

## Prerequisites

- AWS Account with admin or sufficient permissions
- GitHub repository cloned locally
- AWS CLI installed (`aws --version`)

## Step 1: Create OIDC Provider (One-Time)

This step only needs to be done once per AWS account.

### Via AWS Console

1. Go to **IAM** → **Identity Providers**
2. Click **Add Provider**
3. Select **OpenID Connect**
4. **Provider URL:** `https://token.actions.githubusercontent.com`
5. **Audience:** `sts.amazonaws.com`
6. Click **Add Provider**

### Via AWS CLI

```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

**Expected output:**
```json
{
  "OpenIDConnectProviderArn": "arn:aws:iam::471533886200:oidc-provider/token.actions.githubusercontent.com"
}
```

## Step 2: Create IAM Role for GitHub Actions

### Save Trust Policy

Create `trust-policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::YOUR_ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:YOUR_GITHUB_ORG/AI-Project-ADR-Test-API:*"
        }
      }
    }
  ]
}
```

**Replace:**
- `YOUR_ACCOUNT_ID` — Your AWS Account ID (get it via `aws sts get-caller-identity --query Account`)
- `YOUR_GITHUB_ORG` — Your GitHub organization or username

### Create Role

```bash
aws iam create-role \
  --role-name github-actions-adr-test-api \
  --assume-role-policy-document file://trust-policy.json
```

**Expected output:**
```json
{
  "Role": {
    "Arn": "arn:aws:iam::471533886200:role/github-actions-adr-test-api",
    "RoleName": "github-actions-adr-test-api"
  }
}
```

**Save the Role ARN** — you'll need it in Step 4.

## Step 3: Attach Permissions Policy

Create `policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "cloudformation:CreateStack",
        "cloudformation:DescribeStacks",
        "cloudformation:DescribeStackEvents",
        "cloudformation:DescribeStackResource",
        "cloudformation:DescribeStackResources",
        "cloudformation:GetTemplate",
        "cloudformation:ListStackResources",
        "cloudformation:UpdateStack",
        "cloudformation:DeleteStack"
      ],
      "Resource": "arn:aws:cloudformation:ap-south-1:471533886200:stack/adr-test-api-stack/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:CreateBucket",
        "s3:ListBucket",
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:GetBucketVersioning",
        "s3:PutBucketVersioning",
        "s3:GetBucketPublicAccessBlock",
        "s3:PutBucketPublicAccessBlock",
        "s3:ListBucketVersions"
      ],
      "Resource": [
        "arn:aws:s3:::adr-test-api-code-471533886200",
        "arn:aws:s3:::adr-test-api-code-471533886200/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "lambda:CreateFunction",
        "lambda:DeleteFunction",
        "lambda:GetFunction",
        "lambda:UpdateFunctionCode",
        "lambda:UpdateFunction",
        "lambda:AddPermission",
        "lambda:RemovePermission",
        "lambda:GetPolicy",
        "lambda:InvokeFunction"
      ],
      "Resource": "arn:aws:lambda:ap-south-1:471533886200:function/adr-test-api*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "apigateway:*"
      ],
      "Resource": "arn:aws:apigateway:ap-south-1::/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole",
        "iam:DeleteRole",
        "iam:GetRole",
        "iam:PutRolePolicy",
        "iam:DeleteRolePolicy",
        "iam:AttachRolePolicy",
        "iam:DetachRolePolicy",
        "iam:PassRole",
        "iam:ListRolePolicies",
        "iam:GetRolePolicy"
      ],
      "Resource": [
        "arn:aws:iam::471533886200:role/adr-test-api*",
        "arn:aws:iam::471533886200:role/TestAPILambdaRole*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:DeleteLogGroup",
        "logs:DescribeLogGroups",
        "logs:PutRetentionPolicy"
      ],
      "Resource": "arn:aws:logs:ap-south-1:471533886200:log-group:/aws/lambda/adr-test-api*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "cloudwatch:PutMetricAlarm",
        "cloudwatch:DeleteAlarms",
        "cloudwatch:DescribeAlarms"
      ],
      "Resource": "arn:aws:cloudwatch:ap-south-1:471533886200:alarm:adr-test-api*"
    }
  ]
}
```

**Replace:**
- `471533886200` with your AWS Account ID
- `ap-south-1` if using different region

### Attach Policy to Role

```bash
aws iam put-role-policy \
  --role-name github-actions-adr-test-api \
  --policy-name adr-test-api-deployment \
  --policy-document file://policy.json
```

Verify:

```bash
aws iam get-role-policy \
  --role-name github-actions-adr-test-api \
  --policy-name adr-test-api-deployment
```

## Step 4: Add GitHub Secrets

In your GitHub repository:

1. Go to **Settings** → **Secrets and variables** → **Actions**
2. Click **New repository secret**

Add these secrets:

### Secret 1: AWS_ACCOUNT_ID

| Field | Value |
|-------|-------|
| **Name** | `AWS_ACCOUNT_ID` |
| **Value** | `471533886200` (your AWS Account ID) |

Get it via:
```bash
aws sts get-caller-identity --query Account --output text
```

### Secret 2: AWS_ROLE_ARN

| Field | Value |
|-------|-------|
| **Name** | `AWS_ROLE_ARN` |
| **Value** | `arn:aws:iam::471533886200:role/github-actions-adr-test-api` |

This is from Step 2 output.

### Secret 3: SLACK_WEBHOOK_URL (Optional)

| Field | Value |
|-------|-------|
| **Name** | `SLACK_WEBHOOK_URL` |
| **Value** | Your Slack webhook URL |

**To get Slack webhook:**
1. Go to https://api.slack.com/apps
2. Create New App or Select Existing
3. Navigate to **Incoming Webhooks**
4. Click **Add New Webhook to Workspace**
5. Select channel and authorize
6. Copy Webhook URL

### Via GitHub CLI

```bash
# Get Account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Get Role ARN
ROLE_ARN=$(aws iam get-role --role-name github-actions-adr-test-api --query Role.Arn --output text)

# Add secrets
gh secret set AWS_ACCOUNT_ID --body "$ACCOUNT_ID"
gh secret set AWS_ROLE_ARN --body "$ROLE_ARN"
gh secret set SLACK_WEBHOOK_URL --body "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
```

Verify:

```bash
gh secret list
```

## Step 5: Test GitHub Actions Workflow

### Via GitHub UI

1. Go to your repository
2. Click **Actions** tab
3. Select **Deploy Test API to AWS** workflow
4. Click **Run workflow**
5. Choose branch and mock scenario
6. Click **Run workflow**

### Manual Trigger

```bash
gh workflow run deploy.yml -f mock_scenario=stable
```

### Monitor Execution

1. Go to **Actions** tab
2. Click the running workflow
3. View logs for each step

**Expected output (last step):**
```
Test API Endpoint: https://k4lkh87k36.execute-api.ap-south-1.amazonaws.com/dev

✓ All endpoints working
```

## Troubleshooting

### "Invalid request" / "AccessDenied" in GitHub Actions

**Problem:** Role ARN is incorrect or permissions missing.

**Solution:**
1. Verify role name: `aws iam get-role --role-name github-actions-adr-test-api`
2. Check policy: `aws iam get-role-policy --role-name github-actions-adr-test-api --policy-name adr-test-api-deployment`
3. Update secrets if needed

### "OIDC provider not found"

**Problem:** OIDC provider wasn't created in Step 1.

**Solution:**
```bash
aws iam list-open-id-connect-providers
```

If empty, create it:
```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

### CloudFormation Stack Already Exists

**Problem:** Previous deployment left stack in failed state.

**Solution:**
```bash
# Delete old stack
aws cloudformation delete-stack --stack-name adr-test-api-stack

# Wait for deletion
aws cloudformation wait stack-delete-complete --stack-name adr-test-api-stack

# Re-run workflow
```

### Secrets Not Visible in Workflow

**Problem:** Secrets added after forking.

**Solution:**
1. Refresh GitHub page
2. Check repository settings again
3. Verify secret name matches exactly (case-sensitive)

## Verification Checklist

- [ ] OIDC provider created in AWS
- [ ] IAM role created with correct trust policy
- [ ] Permissions policy attached to role
- [ ] AWS_ACCOUNT_ID secret added
- [ ] AWS_ROLE_ARN secret added
- [ ] GitHub Actions workflow file exists
- [ ] Workflow triggered successfully
- [ ] Deployment logs show success
- [ ] API endpoint is accessible

## Security Best Practices

1. **Rotate credentials periodically** — Even with OIDC, AWS keys can be compromised
2. **Restrict role to specific repositories** — `StringLike` condition in trust policy
3. **Use least privilege** — Only grant permissions needed for deployment
4. **Monitor IAM activity** — Set up CloudTrail logging
5. **Audit GitHub Actions runs** — Check workflow logs regularly
6. **Review role policies quarterly** — Remove unused permissions

## Next Steps

1. ✅ Secrets configured
2. ✅ Workflow tested
3. → Deploy to AWS: Workflow will run automatically on push to `main` branch
4. → Monitor deployments: Check Actions tab for status
5. → Update ADR Lambda: Point to test API endpoint

## References

- [GitHub OIDC Documentation](https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/about-security-hardening-with-openid-connect)
- [AWS IAM OIDC](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html)
- [CloudFormation User Guide](https://docs.aws.amazon.com/cloudformation/)
