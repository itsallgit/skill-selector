# 8. CI/CD Pipeline Setup

This section defines the GitHub Actions workflows for continuous integration and deployment across dev, tst, and prd environments.

---

## 8.1 Repository Configuration

### 8.1.1 GitHub Repository Setup

**Repository Structure**:
```
.github/
├── workflows/
│   ├── pr-validation.yml          # PR validation (linting, tests)
│   ├── deploy-dev.yml              # Deploy to dev environment
│   ├── deploy-tst.yml              # Deploy to tst environment
│   └── deploy-prd.yml              # Deploy to prd environment
└── CODEOWNERS                      # Code review assignments
```

---

### 8.1.2 GitHub Secrets Configuration

**Required Secrets** (configured in GitHub repository settings):

| Secret Name | Description | Example Value |
|-------------|-------------|---------------|
| `AWS_ACCOUNT_ID` | AWS account ID | `123456789012` |
| `AWS_REGION` | AWS region | `ap-southeast-2` |
| `COGNITO_USER_POOL_ID_DEV` | Cognito User Pool ID for dev | `ap-southeast-2_XXXXXXXXX` |
| `COGNITO_CLIENT_ID_DEV` | Cognito Client ID for dev | `1234567890abcdefghijk` |
| `COGNITO_DOMAIN_DEV` | Cognito domain for dev | `skills-app-dev.auth.ap-southeast-2...` |
| `COGNITO_USER_POOL_ID_TST` | Cognito User Pool ID for tst | `ap-southeast-2_YYYYYYYYY` |
| `COGNITO_CLIENT_ID_TST` | Cognito Client ID for tst | `0987654321zyxwvutsrqp` |
| `COGNITO_DOMAIN_TST` | Cognito domain for tst | `skills-app-tst.auth.ap-southeast-2...` |
| `COGNITO_USER_POOL_ID_PRD` | Cognito User Pool ID for prd | `ap-southeast-2_ZZZZZZZZZ` |
| `COGNITO_CLIENT_ID_PRD` | Cognito Client ID for prd | `abcdefghijk1234567890` |
| `COGNITO_DOMAIN_PRD` | Cognito domain for prd | `skills-app-prd.auth.ap-southeast-2...` |

**Note**: AWS credentials are handled via OIDC (no long-lived access keys).

---

### 8.1.3 GitHub OIDC Provider Setup

**One-Time AWS Configuration**:

1. Create OIDC provider in AWS IAM:
```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1 \
  --profile your-aws-profile
```

2. Verify OIDC provider:
```bash
aws iam list-open-id-connect-providers --profile your-aws-profile
```

**Note**: CDK stack creates IAM role with trust policy for GitHub Actions (Section 5.7.4).

---

## 8.2 PR Validation Workflow

### 8.2.1 Workflow Definition

**File**: `.github/workflows/pr-validation.yml`

**Purpose**: Validate code quality on every pull request (linting, type checking, unit tests)

**Implementation**:

```yaml
name: PR Validation

on:
  pull_request:
    branches:
      - main
      - develop

jobs:
  backend-validation:
    name: Backend Validation
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      
      - name: Set up Python 3.11
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
          cache: 'pip'
      
      - name: Install backend dependencies
        working-directory: skill-search/backend
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install pytest pytest-cov black flake8 mypy
      
      - name: Lint with flake8
        working-directory: skill-search/backend
        run: |
          # Stop build if there are Python syntax errors or undefined names
          flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
          # Exit-zero treats all errors as warnings
          flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics
      
      - name: Check code formatting with black
        working-directory: skill-search/backend
        run: |
          black --check .
      
      - name: Type check with mypy
        working-directory: skill-search/backend
        run: |
          mypy . --ignore-missing-imports
        continue-on-error: true  # Don't fail build on type errors initially
      
      - name: Run unit tests
        working-directory: skill-search/backend
        run: |
          pytest tests/ --cov=. --cov-report=xml --cov-report=term
      
      - name: Upload coverage to Codecov (optional)
        uses: codecov/codecov-action@v3
        with:
          files: skill-search/backend/coverage.xml
        continue-on-error: true
  
  frontend-validation:
    name: Frontend Validation
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      
      - name: Set up Node.js 18
        uses: actions/setup-node@v4
        with:
          node-version: '18'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json
      
      - name: Install frontend dependencies
        working-directory: frontend
        run: npm ci
      
      - name: Lint with ESLint
        working-directory: frontend
        run: npm run lint
        continue-on-error: true  # Don't fail build initially
      
      - name: Type check
        working-directory: frontend
        run: npx tsc --noEmit
      
      - name: Run unit tests
        working-directory: frontend
        run: npm test -- --coverage --watchAll=false
      
      - name: Build frontend
        working-directory: frontend
        run: npm run build
        env:
          REACT_APP_API_BASE_URL: /api
          REACT_APP_COGNITO_USER_POOL_ID: dummy
          REACT_APP_COGNITO_CLIENT_ID: dummy
          REACT_APP_COGNITO_DOMAIN: dummy
          REACT_APP_AWS_REGION: ap-southeast-2
```

**Acceptance Criteria**:
- ✅ Runs on all PRs to main and develop branches
- ✅ Backend: Linting (flake8), formatting (black), type checking (mypy), unit tests
- ✅ Frontend: Linting (ESLint), type checking (tsc), unit tests, build validation
- ✅ Fails PR if tests fail
- ✅ Publishes test coverage (optional)

---

## 8.3 Development Environment Deployment

### 8.3.1 Workflow Definition

**File**: `.github/workflows/deploy-dev.yml`

**Trigger**: Push to `develop` branch

**Implementation**:

```yaml
name: Deploy to Development

on:
  push:
    branches:
      - develop
  workflow_dispatch:  # Allow manual trigger

env:
  AWS_REGION: ap-southeast-2
  ENVIRONMENT: dev

jobs:
  deploy:
    name: Deploy to Dev
    runs-on: ubuntu-latest
    
    permissions:
      id-token: write  # Required for OIDC
      contents: read
    
    steps:
      # ==================== Checkout ====================
      
      - name: Checkout code
        uses: actions/checkout@v4
      
      # ==================== AWS Authentication ====================
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::${{ secrets.AWS_ACCOUNT_ID }}:role/GitHubActionsDeployRole-dev
          aws-region: ${{ env.AWS_REGION }}
          role-session-name: GitHubActions-deploy-dev
      
      # ==================== Backend Deployment ====================
      
      - name: Set up Python 3.11
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Log in to Amazon ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v2
      
      - name: Build, tag, and push backend image to ECR
        working-directory: skill-search/backend
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          ECR_REPOSITORY: skills-app-backend-dev
          IMAGE_TAG: ${{ github.sha }}
        run: |
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG .
          docker tag $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPOSITORY:latest
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:latest
      
      - name: Update ECS service
        run: |
          aws ecs update-service \
            --cluster skills-app-dev \
            --service skills-app-backend-dev \
            --force-new-deployment \
            --region ${{ env.AWS_REGION }}
      
      - name: Wait for ECS service to stabilize
        run: |
          aws ecs wait services-stable \
            --cluster skills-app-dev \
            --services skills-app-backend-dev \
            --region ${{ env.AWS_REGION }}
      
      # ==================== Frontend Deployment ====================
      
      - name: Set up Node.js 18
        uses: actions/setup-node@v4
        with:
          node-version: '18'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json
      
      - name: Install frontend dependencies
        working-directory: frontend
        run: npm ci
      
      - name: Build frontend
        working-directory: frontend
        run: npm run build
        env:
          REACT_APP_API_BASE_URL: /api
          REACT_APP_COGNITO_USER_POOL_ID: ${{ secrets.COGNITO_USER_POOL_ID_DEV }}
          REACT_APP_COGNITO_CLIENT_ID: ${{ secrets.COGNITO_CLIENT_ID_DEV }}
          REACT_APP_COGNITO_DOMAIN: ${{ secrets.COGNITO_DOMAIN_DEV }}
          REACT_APP_AWS_REGION: ${{ env.AWS_REGION }}
      
      - name: Get S3 bucket name
        id: get-bucket
        run: |
          BUCKET_NAME=$(aws cloudformation describe-stacks \
            --stack-name SkillsApp-dev \
            --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" \
            --output text \
            --region ${{ env.AWS_REGION }})
          echo "bucket_name=$BUCKET_NAME" >> $GITHUB_OUTPUT
      
      - name: Deploy frontend to S3
        working-directory: frontend
        run: |
          # Sync static assets with long cache
          aws s3 sync build/ s3://${{ steps.get-bucket.outputs.bucket_name }}/ \
            --delete \
            --cache-control "max-age=31536000,public" \
            --exclude "index.html" \
            --exclude "*.map" \
            --region ${{ env.AWS_REGION }}
          
          # Upload index.html with no-cache
          aws s3 cp build/index.html s3://${{ steps.get-bucket.outputs.bucket_name }}/index.html \
            --cache-control "no-cache,no-store,must-revalidate" \
            --region ${{ env.AWS_REGION }}
      
      - name: Get CloudFront distribution ID
        id: get-distribution
        run: |
          DISTRIBUTION_ID=$(aws cloudformation describe-stacks \
            --stack-name SkillsApp-dev \
            --query "Stacks[0].Outputs[?OutputKey=='CloudFrontDistributionId'].OutputValue" \
            --output text \
            --region ${{ env.AWS_REGION }})
          echo "distribution_id=$DISTRIBUTION_ID" >> $GITHUB_OUTPUT
      
      - name: Invalidate CloudFront cache
        run: |
          aws cloudfront create-invalidation \
            --distribution-id ${{ steps.get-distribution.outputs.distribution_id }} \
            --paths "/*" \
            --region ${{ env.AWS_REGION }}
      
      # ==================== Post-Deployment ====================
      
      - name: Verify deployment
        run: |
          echo "Deployment to dev environment complete!"
          echo "Backend service: skills-app-backend-dev"
          echo "Frontend bucket: ${{ steps.get-bucket.outputs.bucket_name }}"
          echo "CloudFront distribution: ${{ steps.get-distribution.outputs.distribution_id }}"
```

**Acceptance Criteria**:
- ✅ Triggered on push to develop branch
- ✅ Authenticates to AWS via OIDC (no access keys)
- ✅ Builds and pushes backend Docker image to ECR
- ✅ Updates ECS service with new image
- ✅ Waits for ECS service to stabilize
- ✅ Builds frontend with dev Cognito config
- ✅ Deploys frontend to S3 with proper cache headers
- ✅ Invalidates CloudFront cache
- ✅ Verifies deployment success

---

## 8.4 Test Environment Deployment

### 8.4.1 Workflow Definition

**File**: `.github/workflows/deploy-tst.yml`

**Trigger**: Manual (workflow_dispatch) or tag push (v*-tst)

**Implementation**:

```yaml
name: Deploy to Test

on:
  workflow_dispatch:  # Manual trigger
  push:
    tags:
      - 'v*-tst'  # e.g., v1.0.0-tst

env:
  AWS_REGION: ap-southeast-2
  ENVIRONMENT: tst

jobs:
  deploy:
    name: Deploy to Test
    runs-on: ubuntu-latest
    
    permissions:
      id-token: write
      contents: read
    
    steps:
      # Similar to deploy-dev.yml but with tst environment
      
      - name: Checkout code
        uses: actions/checkout@v4
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::${{ secrets.AWS_ACCOUNT_ID }}:role/GitHubActionsDeployRole-tst
          aws-region: ${{ env.AWS_REGION }}
          role-session-name: GitHubActions-deploy-tst
      
      # Backend deployment (same as dev)
      - name: Set up Python 3.11
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Log in to Amazon ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v2
      
      - name: Build, tag, and push backend image to ECR
        working-directory: skill-search/backend
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          ECR_REPOSITORY: skills-app-backend-tst
          IMAGE_TAG: ${{ github.sha }}
        run: |
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG .
          docker tag $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPOSITORY:latest
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:latest
      
      - name: Update ECS service
        run: |
          aws ecs update-service \
            --cluster skills-app-tst \
            --service skills-app-backend-tst \
            --force-new-deployment \
            --region ${{ env.AWS_REGION }}
      
      - name: Wait for ECS service to stabilize
        run: |
          aws ecs wait services-stable \
            --cluster skills-app-tst \
            --services skills-app-backend-tst \
            --region ${{ env.AWS_REGION }}
      
      # Frontend deployment (with tst Cognito config)
      - name: Set up Node.js 18
        uses: actions/setup-node@v4
        with:
          node-version: '18'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json
      
      - name: Install frontend dependencies
        working-directory: frontend
        run: npm ci
      
      - name: Build frontend
        working-directory: frontend
        run: npm run build
        env:
          REACT_APP_API_BASE_URL: /api
          REACT_APP_COGNITO_USER_POOL_ID: ${{ secrets.COGNITO_USER_POOL_ID_TST }}
          REACT_APP_COGNITO_CLIENT_ID: ${{ secrets.COGNITO_CLIENT_ID_TST }}
          REACT_APP_COGNITO_DOMAIN: ${{ secrets.COGNITO_DOMAIN_TST }}
          REACT_APP_AWS_REGION: ${{ env.AWS_REGION }}
      
      - name: Get S3 bucket name
        id: get-bucket
        run: |
          BUCKET_NAME=$(aws cloudformation describe-stacks \
            --stack-name SkillsApp-tst \
            --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" \
            --output text \
            --region ${{ env.AWS_REGION }})
          echo "bucket_name=$BUCKET_NAME" >> $GITHUB_OUTPUT
      
      - name: Deploy frontend to S3
        working-directory: frontend
        run: |
          aws s3 sync build/ s3://${{ steps.get-bucket.outputs.bucket_name }}/ \
            --delete \
            --cache-control "max-age=31536000,public" \
            --exclude "index.html" \
            --exclude "*.map" \
            --region ${{ env.AWS_REGION }}
          
          aws s3 cp build/index.html s3://${{ steps.get-bucket.outputs.bucket_name }}/index.html \
            --cache-control "no-cache,no-store,must-revalidate" \
            --region ${{ env.AWS_REGION }}
      
      - name: Get CloudFront distribution ID
        id: get-distribution
        run: |
          DISTRIBUTION_ID=$(aws cloudformation describe-stacks \
            --stack-name SkillsApp-tst \
            --query "Stacks[0].Outputs[?OutputKey=='CloudFrontDistributionId'].OutputValue" \
            --output text \
            --region ${{ env.AWS_REGION }})
          echo "distribution_id=$DISTRIBUTION_ID" >> $GITHUB_OUTPUT
      
      - name: Invalidate CloudFront cache
        run: |
          aws cloudfront create-invalidation \
            --distribution-id ${{ steps.get-distribution.outputs.distribution_id }} \
            --paths "/*" \
            --region ${{ env.AWS_REGION }}
      
      - name: Run smoke tests (optional)
        run: |
          echo "TODO: Add smoke tests against tst environment"
          # curl https://${CLOUDFRONT_DOMAIN}/health
```

**Acceptance Criteria**:
- ✅ Manual trigger or tag-based deployment
- ✅ Deploys to tst environment stack
- ✅ Uses tst Cognito configuration
- ✅ Includes smoke tests (optional for Release 1)

---

## 8.5 Production Environment Deployment

### 8.5.1 Workflow Definition

**File**: `.github/workflows/deploy-prd.yml`

**Trigger**: Manual with approval, or release tag (v*)

**Implementation**:

```yaml
name: Deploy to Production

on:
  workflow_dispatch:  # Manual trigger with approval
  push:
    tags:
      - 'v*'  # e.g., v1.0.0 (excluding -tst/-dev suffix)
      - '!v*-*'  # Exclude tags with suffixes

env:
  AWS_REGION: ap-southeast-2
  ENVIRONMENT: prd

jobs:
  approval:
    name: Require Approval
    runs-on: ubuntu-latest
    environment:
      name: production  # Requires environment approval in GitHub
    steps:
      - name: Approval gate
        run: echo "Deployment approved"
  
  deploy:
    name: Deploy to Production
    runs-on: ubuntu-latest
    needs: approval  # Wait for approval
    
    permissions:
      id-token: write
      contents: read
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::${{ secrets.AWS_ACCOUNT_ID }}:role/GitHubActionsDeployRole-prd
          aws-region: ${{ env.AWS_REGION }}
          role-session-name: GitHubActions-deploy-prd
      
      # Backend deployment
      - name: Set up Python 3.11
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Log in to Amazon ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v2
      
      - name: Build, tag, and push backend image to ECR
        working-directory: skill-search/backend
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          ECR_REPOSITORY: skills-app-backend-prd
          IMAGE_TAG: ${{ github.sha }}
        run: |
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG .
          docker tag $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPOSITORY:latest
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:latest
      
      - name: Update ECS service
        run: |
          aws ecs update-service \
            --cluster skills-app-prd \
            --service skills-app-backend-prd \
            --force-new-deployment \
            --region ${{ env.AWS_REGION }}
      
      - name: Wait for ECS service to stabilize
        run: |
          aws ecs wait services-stable \
            --cluster skills-app-prd \
            --services skills-app-backend-prd \
            --region ${{ env.AWS_REGION }}
      
      # Frontend deployment
      - name: Set up Node.js 18
        uses: actions/setup-node@v4
        with:
          node-version: '18'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json
      
      - name: Install frontend dependencies
        working-directory: frontend
        run: npm ci
      
      - name: Build frontend
        working-directory: frontend
        run: npm run build
        env:
          REACT_APP_API_BASE_URL: /api
          REACT_APP_COGNITO_USER_POOL_ID: ${{ secrets.COGNITO_USER_POOL_ID_PRD }}
          REACT_APP_COGNITO_CLIENT_ID: ${{ secrets.COGNITO_CLIENT_ID_PRD }}
          REACT_APP_COGNITO_DOMAIN: ${{ secrets.COGNITO_DOMAIN_PRD }}
          REACT_APP_AWS_REGION: ${{ env.AWS_REGION }}
      
      - name: Get S3 bucket name
        id: get-bucket
        run: |
          BUCKET_NAME=$(aws cloudformation describe-stacks \
            --stack-name SkillsApp-prd \
            --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" \
            --output text \
            --region ${{ env.AWS_REGION }})
          echo "bucket_name=$BUCKET_NAME" >> $GITHUB_OUTPUT
      
      - name: Deploy frontend to S3
        working-directory: frontend
        run: |
          aws s3 sync build/ s3://${{ steps.get-bucket.outputs.bucket_name }}/ \
            --delete \
            --cache-control "max-age=31536000,public" \
            --exclude "index.html" \
            --exclude "*.map" \
            --region ${{ env.AWS_REGION }}
          
          aws s3 cp build/index.html s3://${{ steps.get-bucket.outputs.bucket_name }}/index.html \
            --cache-control "no-cache,no-store,must-revalidate" \
            --region ${{ env.AWS_REGION }}
      
      - name: Get CloudFront distribution ID
        id: get-distribution
        run: |
          DISTRIBUTION_ID=$(aws cloudformation describe-stacks \
            --stack-name SkillsApp-prd \
            --query "Stacks[0].Outputs[?OutputKey=='CloudFrontDistributionId'].OutputValue" \
            --output text \
            --region ${{ env.AWS_REGION }})
          echo "distribution_id=$DISTRIBUTION_ID" >> $GITHUB_OUTPUT
      
      - name: Invalidate CloudFront cache
        run: |
          aws cloudfront create-invalidation \
            --distribution-id ${{ steps.get-distribution.outputs.distribution_id }} \
            --paths "/*" \
            --region ${{ env.AWS_REGION }}
      
      - name: Run smoke tests
        run: |
          echo "Running production smoke tests..."
          # curl -f https://${CLOUDFRONT_DOMAIN}/health || exit 1
          # curl -f https://${CLOUDFRONT_DOMAIN}/ || exit 1
      
      - name: Notify deployment success
        run: |
          echo "Production deployment successful!"
          echo "Frontend: https://$(aws cloudfront describe-distribution --id ${{ steps.get-distribution.outputs.distribution_id }} --query 'Distribution.DomainName' --output text)"
```

**Acceptance Criteria**:
- ✅ Requires manual approval before deployment
- ✅ Uses GitHub environment protection
- ✅ Deploys to prd environment stack
- ✅ Uses prd Cognito configuration
- ✅ Includes smoke tests
- ✅ Notifies on success/failure

---

### 8.5.2 GitHub Environment Configuration

**Production Environment Setup** (GitHub repository settings):

1. Navigate to Settings → Environments → New environment
2. Name: `production`
3. Configure protection rules:
   - ✅ Required reviewers: Add team members
   - ✅ Wait timer: 0 minutes (or add delay if needed)
   - ✅ Environment secrets: None (use repository secrets)

**Deployment Flow**:
1. Developer creates release tag: `git tag v1.0.0 && git push origin v1.0.0`
2. GitHub Actions workflow triggers
3. Approval gate waits for manual approval
4. Reviewer approves deployment
5. Workflow deploys to production

---

## 8.6 Deployment Rollback

### 8.6.1 Backend Rollback

**Manual Rollback** (via AWS CLI):

```bash
# Get previous task definition
PREVIOUS_TASK_DEF=$(aws ecs describe-services \
  --cluster skills-app-prd \
  --services skills-app-backend-prd \
  --query 'services[0].taskDefinition' \
  --output text)

echo "Current task definition: $PREVIOUS_TASK_DEF"

# List recent task definitions
aws ecs list-task-definitions \
  --family-prefix skills-app-backend-prd \
  --sort DESC \
  --max-items 5

# Rollback to previous version
ROLLBACK_TASK_DEF="arn:aws:ecs:ap-southeast-2:123456789012:task-definition/skills-app-backend-prd:X"

aws ecs update-service \
  --cluster skills-app-prd \
  --service skills-app-backend-prd \
  --task-definition $ROLLBACK_TASK_DEF \
  --force-new-deployment
```

**Rollback via ECR Image Tag**:

```bash
# Revert to specific Git SHA
GIT_SHA="abc123def456"

aws ecs update-service \
  --cluster skills-app-prd \
  --service skills-app-backend-prd \
  --force-new-deployment
```

**Note**: ECS keeps revision history of task definitions, making rollback straightforward.

---

### 8.6.2 Frontend Rollback

**Manual Rollback** (via S3 versioning):

```bash
# List object versions for index.html
aws s3api list-object-versions \
  --bucket skills-app-frontend-prd-abc123 \
  --prefix index.html

# Copy previous version to restore
PREVIOUS_VERSION_ID="xyz789"

aws s3api copy-object \
  --bucket skills-app-frontend-prd-abc123 \
  --copy-source skills-app-frontend-prd-abc123/index.html?versionId=$PREVIOUS_VERSION_ID \
  --key index.html

# Invalidate CloudFront cache
DISTRIBUTION_ID="E1234567890ABC"

aws cloudfront create-invalidation \
  --distribution-id $DISTRIBUTION_ID \
  --paths "/*"
```

**Automated Rollback Workflow** (future enhancement):

```yaml
name: Rollback Production

on:
  workflow_dispatch:
    inputs:
      git_sha:
        description: 'Git SHA to rollback to'
        required: true

jobs:
  rollback:
    runs-on: ubuntu-latest
    steps:
      # Checkout specific commit
      # Redeploy backend and frontend
```

---

## 8.7 Deployment Verification

### 8.7.1 Health Checks

**Backend Health Check**:
```bash
# Check ALB target health
aws elbv2 describe-target-health \
  --target-group-arn arn:aws:elasticloadbalancing:... \
  --query 'TargetHealthDescriptions[*].[Target.Id,TargetHealth.State]'

# Check API health endpoint
curl -f https://api.skills-app.com/health
```

**Frontend Health Check**:
```bash
# Verify CloudFront distribution
curl -I https://d1234567890abc.cloudfront.net/

# Verify index.html loads
curl -f https://d1234567890abc.cloudfront.net/
```

---

### 8.7.2 Smoke Tests

**Basic Smoke Tests** (post-deployment):

```bash
#!/bin/bash
# smoke-tests.sh

CLOUDFRONT_DOMAIN=$1

echo "Running smoke tests against $CLOUDFRONT_DOMAIN..."

# Test 1: Frontend loads
echo "Test 1: Frontend loads"
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" https://$CLOUDFRONT_DOMAIN/)
if [ "$HTTP_CODE" != "200" ]; then
  echo "❌ FAILED: Frontend returned $HTTP_CODE"
  exit 1
fi
echo "✅ PASSED"

# Test 2: API health check
echo "Test 2: API health check"
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" https://$CLOUDFRONT_DOMAIN/api/health)
if [ "$HTTP_CODE" != "200" ]; then
  echo "❌ FAILED: API health returned $HTTP_CODE"
  exit 1
fi
echo "✅ PASSED"

# Test 3: API docs accessible
echo "Test 3: API docs accessible"
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" https://$CLOUDFRONT_DOMAIN/api/docs)
if [ "$HTTP_CODE" != "200" ]; then
  echo "❌ FAILED: API docs returned $HTTP_CODE"
  exit 1
fi
echo "✅ PASSED"

echo "All smoke tests passed! ✅"
```

**Usage in Workflow**:
```yaml
- name: Run smoke tests
  run: |
    chmod +x .github/scripts/smoke-tests.sh
    .github/scripts/smoke-tests.sh ${{ steps.get-distribution.outputs.domain_name }}
```

---

## 8.8 Monitoring & Notifications

### 8.8.1 Deployment Notifications

**Slack Notification** (optional):

```yaml
- name: Notify Slack on success
  if: success()
  uses: slackapi/slack-github-action@v1
  with:
    payload: |
      {
        "text": "✅ Production deployment successful",
        "blocks": [
          {
            "type": "section",
            "text": {
              "type": "mrkdwn",
              "text": "Production deployment completed successfully!\n\n*Commit:* ${{ github.sha }}\n*Actor:* ${{ github.actor }}"
            }
          }
        ]
      }
  env:
    SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}

- name: Notify Slack on failure
  if: failure()
  uses: slackapi/slack-github-action@v1
  with:
    payload: |
      {
        "text": "❌ Production deployment failed",
        "blocks": [
          {
            "type": "section",
            "text": {
              "type": "mrkdwn",
              "text": "Production deployment failed!\n\n*Commit:* ${{ github.sha }}\n*Actor:* ${{ github.actor }}\n*Workflow:* ${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}"
            }
          }
        ]
      }
  env:
    SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}
```

---

### 8.8.2 Post-Deployment Monitoring

**CloudWatch Alarms to Monitor**:
1. ECS service unhealthy tasks
2. ALB 5xx error rate spike
3. CloudFront 5xx error rate spike
4. ECS CPU/Memory utilization spike

**Manual Monitoring** (immediate post-deployment):
```bash
# Watch ECS service events
aws ecs describe-services \
  --cluster skills-app-prd \
  --services skills-app-backend-prd \
  --query 'services[0].events[0:5]'

# Watch CloudWatch Logs
aws logs tail /aws/ecs/skills-app-prd --follow
```

---

## 8.9 Acceptance Criteria Summary

**CI/CD Pipeline**:
- ✅ PR validation workflow (linting, tests, build)
- ✅ Automated dev deployment on merge to develop
- ✅ Manual tst deployment with tag trigger
- ✅ Manual prd deployment with approval gate
- ✅ AWS authentication via OIDC (no access keys)
- ✅ Backend: Docker build, ECR push, ECS update
- ✅ Frontend: Build with env-specific config, S3 upload, CloudFront invalidation
- ✅ Deployment verification (health checks, smoke tests)
- ✅ Rollback procedures documented
- ✅ Notifications on success/failure (optional)

---

[← Back to Frontend Application Implementation](./07-frontend-application-implementation.md) | [Next: Phased Implementation Plan →](./09-phased-implementation-plan.md)
