# 9. Phased Implementation Plan

This is the **primary tracking document** for implementing the production skills application. Each phase includes specific tasks, acceptance criteria, and validation steps.

---

## 9.1 Implementation Overview

### 9.1.1 Phase Summary

| Phase | Name | Dependencies |
|-------|------|--------------|
| 1 | Infrastructure Foundation | AWS account, repository setup |
| 2 | Authentication Setup | Phase 1 complete |
| 3 | Backend API Core | Phase 2 complete |
| 4 | Data Migration | Phase 3 complete |
| 5 | Frontend Unified App | Phase 3 complete |
| 6 | Search Integration | Phases 4, 5 complete |
| 7 | Skill Selector Port | Phase 5 complete |
| 8 | Admin Features | Phase 6 complete |
| 9 | Embeddings Worker | Phase 4 complete |
| 10 | CI/CD Pipeline | All code phases complete |
| 11 | Testing & Validation | Phase 10 complete |
| 12 | Documentation | Phase 11 complete |
| 13 | Production Launch | All phases complete |

---

### 9.1.2 Success Metrics

**Phase Completion Criteria**:
- ✅ All tasks completed
- ✅ Acceptance criteria met
- ✅ Validation steps passed
- ✅ Code reviewed and merged
- ✅ Documentation updated

---

## 9.2 Phase 1: Infrastructure Foundation

**Goal**: Deploy AWS infrastructure using CDK for all three environments (dev, tst, prd)

---

### Tasks

#### 1.1 CDK Project Setup

**Files to Create**:
- `cdk/app.py`
- `cdk/cdk.json`
- `cdk/requirements.txt`
- `cdk/stacks/skills_app_stack.py`
- `cdk/stacks/config.py`
- `cdk/constructs/network.py`
- `cdk/constructs/storage.py`
- `cdk/constructs/compute.py`
- `cdk/constructs/cdn.py`
- `cdk/constructs/auth.py`

**Actions**:
1. Create `cdk/` directory at project root
2. Initialize CDK project: `cdk init app --language python`
3. Install dependencies: `pip install -r cdk/requirements.txt`
4. Implement stack and construct files per Section 5

**Acceptance Criteria**:
- ✅ CDK project structure created
- ✅ All construct files implemented
- ✅ Stack definitions for dev, tst, prd environments
- ✅ Configuration class with environment-specific settings

**Validation**:
```bash
cd cdk
cdk synth SkillsApp-dev
cdk synth SkillsApp-tst
cdk synth SkillsApp-prd
```

---

#### 1.2 Create S3 Vector Bucket

**Manual Step** (using existing script):

```bash
cd skill-embeddings
./skill-embeddings-setup.sh

# Or manually:
python scripts/skill-embeddings.py
# Follow prompts to create vector bucket
```

**Actions**:
1. Run existing embeddings setup script
2. Note the created bucket name (e.g., `skills-vectors-1760324372-ap-southeast-2`)
3. Store bucket name in SSM Parameter Store or hardcode in CDK

**Acceptance Criteria**:
- ✅ S3 Vector bucket created
- ✅ Bucket name documented

**Validation**:
```bash
aws s3 ls | grep skills-vectors
```

---

#### 1.3 Deploy Dev Environment

**Actions**:
1. Update `cdk/app.py` with AWS account ID
2. Bootstrap CDK (first time only):
   ```bash
   cdk bootstrap aws://ACCOUNT_ID/ap-southeast-2
   ```
3. Deploy dev stack:
   ```bash
   cdk deploy SkillsApp-dev
   ```
4. Note CloudFormation outputs (bucket names, distribution ID, etc.)

**Acceptance Criteria**:
- ✅ VPC, subnets, security groups created
- ✅ ECS cluster created
- ✅ DynamoDB tables created (Users, EmbeddingsJobs)
- ✅ S3 buckets created (data, frontend)
- ✅ ECR repository created
- ✅ CloudFront distribution created
- ✅ Cognito User Pool created (basic setup)
- ✅ ALB created with target group

**Validation**:
```bash
# Check stack status
aws cloudformation describe-stacks --stack-name SkillsApp-dev

# List resources
aws dynamodb list-tables | grep skills-app-users-dev
aws s3 ls | grep skills-app-data-dev
aws ecs list-clusters | grep skills-app-dev
aws cloudfront list-distributions
```

---

#### 1.4 Deploy Tst and Prd Environments

**Actions**:
1. Deploy tst stack:
   ```bash
   cdk deploy SkillsApp-tst
   ```
2. Deploy prd stack:
   ```bash
   cdk deploy SkillsApp-prd
   ```
3. Document outputs for each environment

**Acceptance Criteria**:
- ✅ All infrastructure deployed to tst
- ✅ All infrastructure deployed to prd
- ✅ Outputs documented in PRODUCTIONISATION.md

**Validation**:
```bash
aws cloudformation describe-stacks --stack-name SkillsApp-tst
aws cloudformation describe-stacks --stack-name SkillsApp-prd
```

---

#### 1.5 Upload Initial Data Files

**Actions**:
1. Verify CDK deployed initial files to S3 data bucket:
   - `skills/skills-master.json`
   - `config/skill-levels-mapping.json`
   - `config/skill-ratings-mapping.json`

2. If not deployed automatically, upload manually:
   ```bash
   aws s3 cp data/skills-master.json s3://skills-app-data-dev-abc123/skills/
   aws s3 cp data/skill-levels-mapping.json s3://skills-app-data-dev-abc123/config/
   aws s3 cp data/skill-ratings-mapping.json s3://skills-app-data-dev-abc123/config/
   ```

**Acceptance Criteria**:
- ✅ Skills master uploaded to dev, tst, prd data buckets
- ✅ Config files uploaded to all environments

**Validation**:
```bash
aws s3 ls s3://skills-app-data-dev-abc123/skills/
aws s3 ls s3://skills-app-data-dev-abc123/config/
```

---

### Phase 1 Completion Checklist

- [ ] CDK project created
- [ ] Vector bucket created
- [ ] Dev environment deployed
- [ ] Tst environment deployed
- [ ] Prd environment deployed
- [ ] Initial data files uploaded
- [ ] All CloudFormation outputs documented
- [ ] Phase validated and signed off

---

## 9.3 Phase 2: Authentication Setup

**Goal**: Configure Cognito with Azure AD SAML integration

---

### Tasks

#### 2.1 Register Application in Azure AD

**Actions** (Azure AD Admin Portal):
1. Navigate to Azure Active Directory → Enterprise Applications → New application
2. Create new application: "Skills App - Dev"
3. Configure SAML single sign-on
4. Set Reply URL (ACS): `https://skills-app-dev.auth.ap-southeast-2.amazoncognito.com/saml2/idpresponse`
5. Configure user attributes:
   - Email: `http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress`
   - Name: `http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name`
6. Download Federation Metadata XML or copy Metadata URL
7. Assign test users to application

**Acceptance Criteria**:
- ✅ Azure AD app registered
- ✅ SAML configured
- ✅ Federation metadata obtained
- ✅ Test users assigned

**Validation**:
- Verify metadata URL is accessible

---

#### 2.2 Configure Cognito SAML Provider

**Actions** (AWS Console - Cognito):
1. Open Cognito User Pool for dev environment
2. Navigate to Sign-in experience → Federated identity providers → Add identity provider
3. Select SAML
4. Provider name: `AzureAD`
5. Upload Federation Metadata XML or enter URL
6. Map attributes:
   - Email → `http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress`
   - Name → `http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name`
7. Enable SAML provider in App Client

**Acceptance Criteria**:
- ✅ SAML provider configured
- ✅ Attributes mapped
- ✅ Provider enabled for app client

**Validation**:
- Check provider status in Cognito console

---

#### 2.3 Configure App Client OAuth Settings

**Actions** (AWS Console - Cognito):
1. Open App Client in Cognito User Pool
2. Configure Hosted UI:
   - Domain: `skills-app-dev` (creates `skills-app-dev.auth.ap-southeast-2.amazoncognito.com`)
3. Update App Client settings:
   - Allowed callback URLs: Add CloudFront domain + `/callback`
   - Allowed sign-out URLs: Add CloudFront domain
   - Identity providers: Enable `AzureAD`
4. Note Client ID and User Pool ID

**Acceptance Criteria**:
- ✅ Hosted UI domain configured
- ✅ Callback URLs updated
- ✅ Azure AD provider enabled
- ✅ Client ID and Pool ID documented

**Validation**:
```bash
# Test hosted UI login page
open "https://skills-app-dev.auth.ap-southeast-2.amazoncognito.com/login?client_id=CLIENT_ID&response_type=code&redirect_uri=http://localhost:3000/callback"
```

---

#### 2.4 Create User Groups

**Actions** (AWS Console - Cognito):
1. Navigate to User Pool → Groups
2. Create group: `users` (description: "Default group for all authenticated users")
3. Create group: `admins` (description: "Administrators")

**Acceptance Criteria**:
- ✅ `users` group created
- ✅ `admins` group created

**Validation**:
```bash
aws cognito-idp list-groups --user-pool-id ap-southeast-2_XXXXXXXXX
```

---

#### 2.5 Test Authentication Flow

**Actions**:
1. Create test user in Cognito (manual):
   ```bash
   aws cognito-idp admin-create-user \
     --user-pool-id ap-southeast-2_XXXXXXXXX \
     --username test@example.com \
     --user-attributes Name=email,Value=test@example.com Name=email_verified,Value=true \
     --message-action SUPPRESS
   ```

2. Add user to groups:
   ```bash
   aws cognito-idp admin-add-user-to-group \
     --user-pool-id ap-southeast-2_XXXXXXXXX \
     --username test@example.com \
     --group-name users
   
   aws cognito-idp admin-add-user-to-group \
     --user-pool-id ap-southeast-2_XXXXXXXXX \
     --username test@example.com \
     --group-name admins
   ```

3. Test login via Hosted UI
4. Verify JWT token contains email and groups

**Acceptance Criteria**:
- ✅ Test user created
- ✅ User added to groups
- ✅ Login successful
- ✅ JWT token contains expected claims

**Validation**:
- Decode JWT token at jwt.io
- Verify `cognito:groups` claim contains `["users", "admins"]`

---

#### 2.6 Repeat for Tst and Prd Environments

**Actions**:
1. Repeat steps 2.1-2.5 for tst environment
2. Repeat steps 2.1-2.5 for prd environment
3. Document all Client IDs, Pool IDs, and domains

**Acceptance Criteria**:
- ✅ Azure AD apps created for tst and prd
- ✅ Cognito SAML configured for tst and prd
- ✅ Test users created in all environments
- ✅ All credentials documented

---

### Phase 2 Completion Checklist

- [ ] Azure AD apps registered (dev, tst, prd)
- [ ] Cognito SAML providers configured
- [ ] App clients configured with OAuth
- [ ] User groups created
- [ ] Test users created and verified
- [ ] Authentication flow tested
- [ ] All credentials documented in GitHub Secrets
- [ ] Phase validated and signed off

---

## 9.4 Phase 3: Backend API Core

**Goal**: Implement backend FastAPI application with authentication, core services, and repositories

---

### Tasks

#### 3.1 Backend Project Restructuring

**Actions**:
1. Create new directory structure per Section 6.1.1
2. Move existing code to new structure:
   - `main.py` → update with new structure
   - `config.py` → update with production settings
   - `api/routes.py` → existing, to be enhanced
   - `services/scoring.py` → keep existing
   - `services/vector_search.py` → keep existing

**Files to Create**:
- `middleware/auth.py`
- `middleware/logging.py`
- `services/skills_service.py`
- `services/user_service.py`
- `services/search_service.py`
- `services/embeddings_service.py`
- `repositories/dynamodb_repository.py`
- `repositories/user_repository.py`
- `repositories/embeddings_jobs_repository.py`
- `repositories/s3_repository.py`
- `utils/cache.py`
- `utils/logger.py`
- `utils/exceptions.py`

**Acceptance Criteria**:
- ✅ All files created per Section 6
- ✅ Existing code migrated
- ✅ No breaking changes to current functionality

**Validation**:
- Directory structure matches Section 6.1.1

---

#### 3.2 Implement Authentication Middleware

**Actions**:
1. Implement `middleware/auth.py` per Section 6.4.1
2. Implement JWT validation using Cognito JWKS
3. Implement `get_current_user`, `require_admin`, `get_current_user_optional` dependencies
4. Implement `middleware/logging.py` per Section 6.4.3
5. Register middleware in `main.py`

**Acceptance Criteria**:
- ✅ JWT validation implemented
- ✅ Cognito JWKS fetching implemented
- ✅ User context extraction from token
- ✅ Admin authorization check
- ✅ Logging middleware implemented

**Validation**:
```bash
# Test JWT validation
python -m pytest tests/test_auth_middleware.py
```

---

#### 3.3 Implement Core Repositories

**Actions**:
1. Implement `repositories/dynamodb_repository.py` (base class)
2. Implement `repositories/user_repository.py`
3. Implement `repositories/embeddings_jobs_repository.py`
4. Implement `repositories/s3_repository.py`
5. Write unit tests for each repository

**Acceptance Criteria**:
- ✅ Base DynamoDB repository with CRUD operations
- ✅ User repository with get, create, update, query_by_skill
- ✅ Embeddings jobs repository with job management
- ✅ S3 repository with get, put, list operations
- ✅ Unit tests passing

**Validation**:
```bash
python -m pytest tests/test_repositories.py
```

---

#### 3.4 Implement Skills Service with Cache

**Actions**:
1. Implement `utils/cache.py` (TTL cache)
2. Implement `services/skills_service.py` per Section 6.5.1
3. Add cache preloading in app lifespan
4. Write unit tests

**Acceptance Criteria**:
- ✅ TTL cache implemented
- ✅ Skills service loads from S3
- ✅ Skills cached for 5 minutes
- ✅ Force refresh method implemented
- ✅ Flattening algorithm implemented
- ✅ Config methods (levels, ratings) implemented

**Validation**:
```bash
python -m pytest tests/test_skills_service.py
```

---

#### 3.5 Implement User Service

**Actions**:
1. Implement `services/user_service.py` per Section 6.5.2
2. Implement get, create, update methods
3. Implement skills update with GSI handling
4. Write unit tests

**Acceptance Criteria**:
- ✅ Get user profile
- ✅ Create user profile
- ✅ Update user skills
- ✅ Add/remove individual skills
- ✅ Search users by skill (GSI)
- ✅ Unit tests passing

**Validation**:
```bash
python -m pytest tests/test_user_service.py
```

---

#### 3.6 Implement Search Service

**Actions**:
1. Implement `services/search_service.py` per Section 6.5.3
2. Integrate existing vector search and scoring
3. Write unit tests

**Acceptance Criteria**:
- ✅ Search orchestration implemented
- ✅ Vector search integration
- ✅ Scoring algorithm integration
- ✅ Result filtering (100% required coverage)
- ✅ Result ranking by score

**Validation**:
```bash
python -m pytest tests/test_search_service.py
```

---

#### 3.7 Update API Routes

**Actions**:
1. Update `api/models.py` with all request/response models from Section 4
2. Update `api/routes.py` with all endpoints from Section 4
3. Apply authentication dependencies
4. Test all endpoints manually

**Endpoints to Implement**:
- `GET /api/skills` ✅
- `GET /api/skills/flat` ✅
- `GET /api/users/me` ✅
- `PUT /api/users/me/skills` ✅
- `POST /api/search` ✅
- `GET /api/config/skill-levels` ✅
- `GET /api/config/skill-ratings` ✅
- `POST /api/admin/skills` ✅
- `POST /api/admin/cache/refresh` ✅
- `POST /api/admin/embeddings/trigger` (placeholder)
- `GET /api/admin/embeddings/jobs/{jobId}` (placeholder)

**Acceptance Criteria**:
- ✅ All endpoints implemented
- ✅ Request/response models defined
- ✅ Authentication applied correctly
- ✅ Admin endpoints require admin role
- ✅ OpenAPI docs auto-generated

**Validation**:
```bash
# Start dev server
uvicorn main:app --reload

# Test endpoints
curl http://localhost:8000/docs
curl http://localhost:8000/health
```

---

#### 3.8 Docker Image Creation

**Actions**:
1. Update `Dockerfile` per Section 6.10.1
2. Build Docker image locally
3. Test Docker container locally
4. Push to ECR dev repository (manual, before CI/CD)

**Acceptance Criteria**:
- ✅ Dockerfile uses multi-stage build
- ✅ Runs as non-root user
- ✅ Image builds successfully
- ✅ Container starts and serves API

**Validation**:
```bash
# Build
docker build -t skills-app-backend:dev skill-search/backend/

# Run locally
docker run -p 8000:8000 \
  -e ENVIRONMENT=dev \
  -e AWS_REGION=ap-southeast-2 \
  -e DATA_BUCKET=skills-app-data-dev-abc123 \
  ... \
  skills-app-backend:dev

# Test
curl http://localhost:8000/health
```

---

#### 3.9 Deploy to Dev ECS

**Actions**:
1. Push Docker image to ECR:
   ```bash
   aws ecr get-login-password --region ap-southeast-2 | docker login --username AWS --password-stdin ACCOUNT_ID.dkr.ecr.ap-southeast-2.amazonaws.com
   
   docker tag skills-app-backend:dev ACCOUNT_ID.dkr.ecr.ap-southeast-2.amazonaws.com/skills-app-backend-dev:latest
   
   docker push ACCOUNT_ID.dkr.ecr.ap-southeast-2.amazonaws.com/skills-app-backend-dev:latest
   ```

2. Force ECS service update:
   ```bash
   aws ecs update-service \
     --cluster skills-app-dev \
     --service skills-app-backend-dev \
     --force-new-deployment
   ```

3. Wait for deployment:
   ```bash
   aws ecs wait services-stable \
     --cluster skills-app-dev \
     --services skills-app-backend-dev
   ```

**Acceptance Criteria**:
- ✅ Docker image in ECR
- ✅ ECS service running
- ✅ Health checks passing

**Validation**:
```bash
# Get ALB DNS
ALB_DNS=$(aws elbv2 describe-load-balancers --query "LoadBalancers[?contains(LoadBalancerName, 'skills-app-alb-dev')].DNSName" --output text)

# Test API
curl https://$ALB_DNS/api/health
curl https://$ALB_DNS/api/docs
```

---

### Phase 3 Completion Checklist

- [ ] Backend project restructured
- [ ] Authentication middleware implemented
- [ ] Repositories implemented
- [ ] Services implemented (skills, user, search)
- [ ] API routes updated
- [ ] Docker image created
- [ ] Deployed to dev ECS
- [ ] All endpoints tested
- [ ] Unit tests passing
- [ ] Phase validated and signed off

---

## 9.5 Phase 4: Data Migration

**Goal**: Migrate existing user data from individual JSON files to DynamoDB

---

### Tasks

#### 4.1 Create Migration Script

**File**: `scripts/migrate-users-to-dynamodb.py`

**Actions**:
1. Create script to read all user JSON files from S3
2. Transform to DynamoDB format
3. Batch write to DynamoDB Users table
4. Handle errors and logging

**Script Structure**:
```python
import boto3
import json
from typing import List, Dict

def list_user_files(s3_client, bucket: str) -> List[str]:
    """List all user JSON files in S3."""
    response = s3_client.list_objects_v2(Bucket=bucket, Prefix="users/")
    return [obj["Key"] for obj in response.get("Contents", []) if obj["Key"].endswith(".json")]

def read_user_file(s3_client, bucket: str, key: str) -> Dict:
    """Read user JSON file from S3."""
    response = s3_client.get_object(Bucket=bucket, Key=key)
    return json.loads(response["Body"].read().decode("utf-8"))

def transform_user_data(user_data: Dict) -> Dict:
    """Transform MVP format to production format."""
    return {
        "email": user_data["email"],
        "name": user_data.get("name", user_data["email"].split("@")[0]),
        "skills": user_data.get("skills", []),
        "createdAt": user_data.get("createdAt", ""),
        "updatedAt": user_data.get("updatedAt", ""),
    }

def migrate_users(source_bucket: str, target_table: str):
    """Main migration function."""
    s3 = boto3.client("s3")
    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table(target_table)
    
    user_files = list_user_files(s3, source_bucket)
    print(f"Found {len(user_files)} user files")
    
    for key in user_files:
        user_data = read_user_file(s3, source_bucket, key)
        transformed = transform_user_data(user_data)
        
        table.put_item(Item=transformed)
        print(f"Migrated: {transformed['email']}")
    
    print("Migration complete!")

if __name__ == "__main__":
    migrate_users(
        source_bucket="skill-selector-data-abc123",  # Old MVP bucket
        target_table="skills-app-users-dev"
    )
```

**Acceptance Criteria**:
- ✅ Script reads all user files from S3
- ✅ Data transformed to production format
- ✅ Users written to DynamoDB
- ✅ Error handling implemented
- ✅ Dry-run mode available

**Validation**:
```bash
python scripts/migrate-users-to-dynamodb.py --dry-run
```

---

#### 4.2 Run Migration for Dev

**Actions**:
1. Backup existing DynamoDB table (point-in-time recovery enabled)
2. Run migration script for dev:
   ```bash
   python scripts/migrate-users-to-dynamodb.py \
     --source-bucket skill-selector-data-abc123 \
     --target-table skills-app-users-dev \
     --environment dev
   ```
3. Verify data in DynamoDB

**Acceptance Criteria**:
- ✅ All users migrated
- ✅ Skills data preserved
- ✅ No data loss

**Validation**:
```bash
# Count users
aws dynamodb scan --table-name skills-app-users-dev --select COUNT

# Sample user
aws dynamodb get-item \
  --table-name skills-app-users-dev \
  --key '{"email":{"S":"test@example.com"}}'
```

---

#### 4.3 Validate GSI Population

**Actions**:
1. Verify SkillIndex GSI is populated
2. Test query by skill ID
3. Verify sparse index (only users with skills)

**Acceptance Criteria**:
- ✅ GSI contains correct data
- ✅ Query by skill ID returns correct users
- ✅ Users without skills not in GSI

**Validation**:
```bash
# Query GSI
aws dynamodb query \
  --table-name skills-app-users-dev \
  --index-name SkillIndex \
  --key-condition-expression "skillId = :skillId" \
  --expression-attribute-values '{":skillId":{"S":"skill-python"}}'
```

---

#### 4.4 Run Migration for Tst and Prd

**Actions**:
1. Repeat migration for tst environment
2. Repeat migration for prd environment (use production user data)

**Acceptance Criteria**:
- ✅ Tst data migrated
- ✅ Prd data migrated
- ✅ All environments validated

---

### Phase 4 Completion Checklist

- [ ] Migration script created
- [ ] Dev data migrated
- [ ] Tst data migrated
- [ ] Prd data migrated
- [ ] GSI validated
- [ ] Data integrity verified
- [ ] Phase validated and signed off

---

## 9.6 Phase 5: Frontend Unified App

**Goal**: Create unified React SPA with authentication, home page, and core layout

---

### Tasks

#### 5.1 Create React App Structure

**Actions**:
1. Initialize React app in `skill-search/frontend/`:
   ```bash
   cd skill-search/frontend
   # Already exists - verify structure
   ```

2. Install AWS Amplify and additional dependencies:
   ```bash
   npm install aws-amplify @aws-amplify/ui-react react-router-dom axios
   npm install -D @types/react-router-dom
   ```

3. Create directory structure per Section 7.1.1:
   ```
   src/
     components/
     pages/
     services/
     contexts/
     hooks/
     utils/
   ```

**Acceptance Criteria**:
- ✅ React app structure created
- ✅ Dependencies installed
- ✅ Directory structure created

**Validation**:
```bash
npm run build
```

---

#### 5.2 Implement Authentication Integration

**Actions**:
1. Create `src/config/amplify-config.ts` per Section 7.2.1
2. Configure Amplify in `src/main.tsx`
3. Create `src/contexts/AuthContext.tsx` per Section 7.2.2
4. Create `src/hooks/useAuth.ts`
5. Create `src/components/ProtectedRoute.tsx`

**Acceptance Criteria**:
- ✅ Amplify configured with Cognito settings
- ✅ AuthContext provides user state
- ✅ Login/logout functionality
- ✅ Protected routes implemented
- ✅ Token auto-refresh implemented

**Validation**:
```bash
# Test login flow locally
npm run dev
# Navigate to /login and verify redirect to Cognito
```

---

#### 5.3 Implement Home Page

**Actions**:
1. Create `src/pages/HomePage.tsx` per Section 7.3.1
2. Implement navigation cards
3. Implement role-based visibility
4. Add styling

**Features**:
- Welcome message with user name
- Navigation cards:
  - "My Skills" → `/profile`
  - "Skill Selector" → `/selector`
  - "Search Experts" → `/search`
  - "Admin Dashboard" → `/admin` (admins only)

**Acceptance Criteria**:
- ✅ Home page displays user name
- ✅ Navigation cards functional
- ✅ Admin card visible only to admins
- ✅ Responsive layout

**Validation**:
- Login and verify home page renders
- Click each navigation card

---

#### 5.4 Implement Layout Components

**Actions**:
1. Create `src/components/Layout.tsx`
2. Create `src/components/Header.tsx`
3. Create `src/components/Navigation.tsx`
4. Create `src/components/Footer.tsx`

**Acceptance Criteria**:
- ✅ Layout with header, nav, content, footer
- ✅ Header shows user name and logout button
- ✅ Navigation highlights active page
- ✅ Responsive design

**Validation**:
- Navigate between pages
- Verify layout consistency

---

#### 5.5 Implement API Service Layer

**Actions**:
1. Create `src/services/api-client.ts` per Section 7.4.1
2. Create `src/services/skills-service.ts`
3. Create `src/services/user-service.ts`
4. Create `src/services/search-service.ts`
5. Implement JWT token injection

**Acceptance Criteria**:
- ✅ Axios client configured
- ✅ Authorization header injection
- ✅ Error handling
- ✅ Service methods for all API endpoints

**Validation**:
```typescript
// Test in browser console
import { skillsService } from './services/skills-service';
const skills = await skillsService.getSkills();
console.log(skills);
```

---

#### 5.6 Configure Build and Deployment

**Actions**:
1. Update `vite.config.ts` per Section 7.10.1
2. Create `.env.development`, `.env.test`, `.env.production`
3. Update `package.json` scripts
4. Configure CloudFront deployment in build script

**Environment Variables**:
```env
# .env.development
VITE_API_BASE_URL=https://dev-alb-abc123.ap-southeast-2.elb.amazonaws.com/api
VITE_COGNITO_USER_POOL_ID=ap-southeast-2_XXXXXXXXX
VITE_COGNITO_CLIENT_ID=abcdefghijklmnopqrstuvwxyz
VITE_COGNITO_DOMAIN=skills-app-dev.auth.ap-southeast-2.amazoncognito.com
VITE_COGNITO_REDIRECT_SIGNIN=https://d123456abcdef.cloudfront.net/callback
VITE_COGNITO_REDIRECT_SIGNOUT=https://d123456abcdef.cloudfront.net/
```

**Acceptance Criteria**:
- ✅ Environment-specific configs
- ✅ Build optimization enabled
- ✅ Code splitting configured

**Validation**:
```bash
npm run build
# Verify dist/ folder created
```

---

#### 5.7 Deploy to Dev S3/CloudFront

**Actions**:
1. Build production bundle:
   ```bash
   npm run build
   ```

2. Upload to S3 frontend bucket:
   ```bash
   aws s3 sync dist/ s3://skills-app-frontend-dev-abc123/ --delete
   ```

3. Invalidate CloudFront cache:
   ```bash
   aws cloudfront create-invalidation \
     --distribution-id E123456789ABCD \
     --paths "/*"
   ```

**Acceptance Criteria**:
- ✅ Build successful
- ✅ Files uploaded to S3
- ✅ CloudFront serving new version

**Validation**:
```bash
# Open CloudFront URL
open "https://d123456abcdef.cloudfront.net"
```

---

### Phase 5 Completion Checklist

- [ ] React app structure created
- [ ] Authentication implemented
- [ ] Home page implemented
- [ ] Layout components implemented
- [ ] API service layer implemented
- [ ] Build configuration completed
- [ ] Deployed to dev CloudFront
- [ ] Login/logout tested
- [ ] Phase validated and signed off

---

## 9.7 Phase 6: Search Integration

**Goal**: Implement search functionality in React frontend

---

### Tasks

#### 6.1 Port Search Page from Existing

**Actions**:
1. Review existing `skill-search/frontend/src/pages/SearchPage.tsx`
2. Create new `src/pages/SearchPage.tsx` per Section 7.3.3
3. Integrate authentication
4. Update API calls to use service layer

**Features**:
- Skills multi-select with hierarchy
- Required skills checkbox
- Search button
- Results table with sorting
- Loading and error states

**Acceptance Criteria**:
- ✅ Search form renders
- ✅ Skills loaded from API
- ✅ Search triggers API call
- ✅ Results displayed
- ✅ Error handling implemented

**Validation**:
- Search for skills and verify results
- Test required skills filter

---

#### 6.2 Implement Skills Autocomplete Component

**Actions**:
1. Create `src/components/SkillsAutocomplete.tsx`
2. Implement hierarchical dropdown
3. Implement search/filter functionality
4. Add keyboard navigation

**Acceptance Criteria**:
- ✅ Autocomplete shows skill categories
- ✅ Search filters skills
- ✅ Multi-select works
- ✅ Keyboard accessible

**Validation**:
- Type to filter skills
- Select multiple skills
- Navigate with keyboard

---

#### 6.3 Implement Results Table Component

**Actions**:
1. Create `src/components/SearchResults.tsx`
2. Implement sorting by score, name, email
3. Implement column highlighting
4. Add pagination (if needed)

**Acceptance Criteria**:
- ✅ Results display correctly
- ✅ Sorting works
- ✅ Responsive table
- ✅ Shows match score and skills

**Validation**:
- Click column headers to sort
- Verify score display

---

#### 6.4 Add Loading and Error States

**Actions**:
1. Create `src/components/LoadingSpinner.tsx`
2. Create `src/components/ErrorAlert.tsx`
3. Integrate into SearchPage

**Acceptance Criteria**:
- ✅ Loading spinner during search
- ✅ Error message on API failure
- ✅ Empty state message

**Validation**:
- Trigger API error (invalid token)
- Verify error message displays

---

#### 6.5 Test Search Flow End-to-End

**Actions**:
1. Deploy updated frontend to dev
2. Test complete search workflow
3. Verify scoring algorithm
4. Test edge cases

**Test Cases**:
- Search with single skill
- Search with multiple skills
- Search with required skills filter
- No results scenario
- API error scenario

**Acceptance Criteria**:
- ✅ All test cases pass
- ✅ No console errors
- ✅ Performance acceptable

**Validation**:
- Manual testing by QA
- User acceptance testing

---

### Phase 6 Completion Checklist

- [ ] Search page implemented
- [ ] Skills autocomplete component created
- [ ] Results table component created
- [ ] Loading/error states implemented
- [ ] End-to-end testing completed
- [ ] Deployed to dev
- [ ] Phase validated and signed off

---

## 9.8 Phase 7: Skill Selector Port

**Goal**: Port vanilla JavaScript Skill Selector to React

---

### Tasks

#### 7.1 Analyze Existing Selector Logic

**Actions**:
1. Review `skill-selector/frontend/app.js`
2. Document existing features:
   - Category expansion/collapse
   - Search/filter
   - Skill level selection (1-5 stars)
   - Save functionality
3. Identify reusable logic

**Acceptance Criteria**:
- ✅ Existing features documented
- ✅ Component breakdown defined

---

#### 7.2 Create Selector Page Component

**Actions**:
1. Create `src/pages/SelectorPage.tsx` per Section 7.3.2
2. Implement category-based layout
3. Implement expand/collapse functionality
4. Add search filter

**Acceptance Criteria**:
- ✅ Categories render from skills master
- ✅ Expand/collapse works
- ✅ Search filters skills
- ✅ Responsive layout

**Validation**:
- Expand categories
- Search for skills
- Verify hierarchy preserved

---

#### 7.3 Create Skill Item Component

**Actions**:
1. Create `src/components/SkillItem.tsx`
2. Implement 5-star rating selector
3. Implement visual feedback (selected state)
4. Add skill description tooltip

**Acceptance Criteria**:
- ✅ Star rating displays
- ✅ Click star to select level
- ✅ Visual highlight when selected
- ✅ Tooltip shows description

**Validation**:
- Click stars to set levels
- Verify selected skills highlighted

---

#### 7.4 Implement Save Functionality

**Actions**:
1. Create save handler in SelectorPage
2. Call `userService.updateMySkills()`
3. Show success/error messages
4. Implement unsaved changes warning

**Acceptance Criteria**:
- ✅ Save button enabled when changes made
- ✅ Skills saved to backend
- ✅ Success message displayed
- ✅ Unsaved changes prompt on navigation

**Validation**:
- Select skills and save
- Verify saved in profile
- Navigate away without saving

---

#### 7.5 Implement Load Existing Skills

**Actions**:
1. Fetch current user skills on page load
2. Pre-select skills in selector
3. Set correct rating levels
4. Handle loading state

**Acceptance Criteria**:
- ✅ User skills loaded on mount
- ✅ Skills pre-selected in UI
- ✅ Correct levels displayed
- ✅ Loading spinner during fetch

**Validation**:
- Save skills, refresh page
- Verify skills still selected

---

#### 7.6 Add Search and Filter

**Actions**:
1. Implement search input
2. Filter skills by name/description
3. Highlight matching categories
4. Show "no results" message

**Acceptance Criteria**:
- ✅ Search input filters skills
- ✅ Categories with matches auto-expand
- ✅ No results message displays

**Validation**:
- Search for various terms
- Verify correct filtering

---

### Phase 7 Completion Checklist

- [ ] Existing selector analyzed
- [ ] Selector page component created
- [ ] Skill item component created
- [ ] Save functionality implemented
- [ ] Load existing skills implemented
- [ ] Search/filter implemented
- [ ] Deployed to dev
- [ ] User testing completed
- [ ] Phase validated and signed off

---

## 9.9 Phase 8: Admin Features

**Goal**: Implement admin dashboard with skills management and embeddings control

---

### Tasks

#### 8.1 Create Admin Dashboard Page

**Actions**:
1. Create `src/pages/AdminDashboard.tsx` per Section 7.3.5
2. Implement admin-only route guard
3. Create navigation tabs (Users, Skills, Embeddings)
4. Implement basic layout

**Acceptance Criteria**:
- ✅ Dashboard accessible only to admins
- ✅ Tabs switch between sections
- ✅ Clean layout

**Validation**:
- Login as non-admin, verify redirect
- Login as admin, verify access

---

#### 8.2 Implement User Management Tab

**Actions**:
1. Create `src/components/admin/UserManagement.tsx`
2. Fetch all users from backend
3. Display table with search
4. Implement view user skills (read-only)

**Features**:
- User list with email, name, skill count
- Search/filter users
- Click to view skills detail

**Acceptance Criteria**:
- ✅ Users list displayed
- ✅ Search works
- ✅ Skills detail modal

**Validation**:
- View all users
- Search for specific user
- View user skills

---

#### 8.3 Implement Skills Management Tab

**Actions**:
1. Create `src/components/admin/SkillsManagement.tsx`
2. Display skills master (hierarchical)
3. Implement upload new skills master
4. Implement cache refresh trigger

**Features**:
- Tree view of skills
- Upload JSON file button
- Refresh cache button

**Acceptance Criteria**:
- ✅ Skills displayed in tree
- ✅ Upload updates S3
- ✅ Cache refresh works

**Validation**:
- Upload modified skills-master.json
- Trigger cache refresh
- Verify changes appear

---

#### 8.4 Implement Embeddings Management Tab

**Actions**:
1. Create `src/components/admin/EmbeddingsManagement.tsx`
2. Display embeddings job status
3. Implement trigger regeneration button
4. Poll job status until complete

**Features**:
- Current job status display
- Trigger regeneration button
- Progress indicator
- Last updated timestamp

**Acceptance Criteria**:
- ✅ Job status fetched
- ✅ Trigger API call works
- ✅ Status updates automatically
- ✅ Success/failure messages

**Validation**:
- Trigger embeddings job
- Watch status updates
- Verify completion

---

#### 8.5 Add Admin Authorization Checks

**Actions**:
1. Verify all admin routes use `ProtectedRoute` with admin check
2. Hide admin nav links for non-admins
3. Test unauthorized access attempts

**Acceptance Criteria**:
- ✅ Admin routes require admin role
- ✅ Non-admins see 403 error
- ✅ Admin links hidden for users

**Validation**:
- Login as user, verify no admin access
- Login as admin, verify full access

---

### Phase 8 Completion Checklist

- [ ] Admin dashboard created
- [ ] User management implemented
- [ ] Skills management implemented
- [ ] Embeddings management implemented
- [ ] Authorization checks added
- [ ] Deployed to dev
- [ ] Admin testing completed
- [ ] Phase validated and signed off

---

## 9.10 Phase 9: Embeddings Worker

**Goal**: Implement background worker for embeddings regeneration

---

### Tasks

#### 9.1 Refactor Existing Embeddings Script

**Actions**:
1. Review `skill-embeddings/scripts/skill-embeddings.py`
2. Extract core logic into reusable functions
3. Create `skill-search/backend/workers/embeddings_worker.py` per Section 6.7.1

**Acceptance Criteria**:
- ✅ Core embeddings logic extracted
- ✅ Worker accepts job parameters
- ✅ Progress tracking implemented

---

#### 9.2 Implement Embeddings Service

**Actions**:
1. Complete `services/embeddings_service.py` per Section 6.5.4
2. Implement job creation
3. Implement job status tracking
4. Implement trigger worker method

**Acceptance Criteria**:
- ✅ Create job in DynamoDB
- ✅ Update job status
- ✅ Retrieve job by ID

**Validation**:
```bash
python -m pytest tests/test_embeddings_service.py
```

---

#### 9.3 Implement Background Job Execution

**Actions**:
1. Create ECS task definition for worker (separate from API)
2. Implement RunTask trigger from API
3. Handle job completion callback
4. Implement error handling and retries

**Acceptance Criteria**:
- ✅ Worker runs as ECS task
- ✅ Job triggered from API
- ✅ Status updated on completion
- ✅ Errors logged

**Validation**:
```bash
# Trigger job via API
curl -X POST https://ALB_DNS/api/admin/embeddings/trigger \
  -H "Authorization: Bearer $TOKEN"

# Check job status
curl https://ALB_DNS/api/admin/embeddings/jobs/JOB_ID \
  -H "Authorization: Bearer $TOKEN"
```

---

#### 9.4 Implement Admin API Endpoints

**Actions**:
1. Implement `POST /api/admin/embeddings/trigger` in `api/routes.py`
2. Implement `GET /api/admin/embeddings/jobs/{jobId}`
3. Add admin authorization

**Acceptance Criteria**:
- ✅ Trigger endpoint creates job and starts worker
- ✅ Status endpoint returns job details
- ✅ Admin-only access

**Validation**:
```bash
# Test endpoints
python scripts/test_api.py --endpoint embeddings
```

---

#### 9.5 Test End-to-End Workflow

**Actions**:
1. Trigger job from admin dashboard
2. Monitor job progress
3. Verify embeddings updated in S3 vector bucket
4. Test search with new embeddings

**Test Cases**:
- Successful job completion
- Job failure handling
- Concurrent job prevention

**Acceptance Criteria**:
- ✅ All test cases pass
- ✅ New embeddings generated
- ✅ Search uses new embeddings

**Validation**:
- Manual testing
- Integration tests

---

### Phase 9 Completion Checklist

- [ ] Embeddings script refactored
- [ ] Embeddings service implemented
- [ ] Background job execution implemented
- [ ] Admin API endpoints implemented
- [ ] End-to-end workflow tested
- [ ] Deployed to dev
- [ ] Phase validated and signed off

---

## 9.11 Phase 10: CI/CD Pipeline

**Goal**: Implement automated CI/CD using GitHub Actions

---

### Tasks

#### 10.1 Configure GitHub Repository

**Actions**:
1. Enable branch protection on `main`:
   - Require pull request reviews (1 approval)
   - Require status checks to pass
   - Require branches to be up to date
2. Create environment branches: `develop`, `test`
3. Configure GitHub Secrets per Section 8.1.2

**Secrets to Add**:
- `AWS_ACCOUNT_ID`
- `AWS_REGION`
- `COGNITO_USER_POOL_ID_DEV/TST/PRD`
- `COGNITO_CLIENT_ID_DEV/TST/PRD`
- CloudFront distribution IDs

**Acceptance Criteria**:
- ✅ Branch protection enabled
- ✅ All secrets configured
- ✅ Environment variables set

**Validation**:
- Attempt to push to main directly (should fail)

---

#### 10.2 Implement PR Validation Workflow

**Actions**:
1. Create `.github/workflows/pr-validation.yml` per Section 8.2.1
2. Implement linting for backend and frontend
3. Implement unit tests
4. Implement security scanning
5. Implement CDK diff

**Acceptance Criteria**:
- ✅ Workflow triggers on PR
- ✅ Linting runs
- ✅ Tests run
- ✅ Security scan runs
- ✅ CDK diff displayed

**Validation**:
- Create PR and verify workflow runs

---

#### 10.3 Configure AWS OIDC Federation

**Actions**:
1. Create IAM identity provider per Section 8.3.1
2. Create IAM role for GitHub Actions
3. Configure trust policy
4. Add permissions for deployment

**Acceptance Criteria**:
- ✅ OIDC provider created
- ✅ IAM role created with correct trust policy
- ✅ Role has deployment permissions

**Validation**:
```bash
# Verify OIDC provider
aws iam list-open-id-connect-providers

# Verify role
aws iam get-role --role-name GitHubActionsDeployRole
```

---

#### 10.4 Implement Dev Deployment Workflow

**Actions**:
1. Create `.github/workflows/deploy-dev.yml` per Section 8.2.2
2. Implement backend build and push
3. Implement frontend build and deploy
4. Implement CDK deployment
5. Add smoke tests

**Acceptance Criteria**:
- ✅ Workflow triggers on push to main
- ✅ Backend Docker image built and pushed
- ✅ Frontend built and uploaded to S3
- ✅ CloudFront invalidated
- ✅ Smoke tests pass

**Validation**:
- Merge PR to main
- Verify deployment succeeds

---

#### 10.5 Implement Tst and Prd Deployment Workflows

**Actions**:
1. Create `.github/workflows/deploy-tst.yml` per Section 8.2.3
2. Create `.github/workflows/deploy-prd.yml` per Section 8.2.4
3. Add manual approval gates
4. Add post-deployment verification

**Acceptance Criteria**:
- ✅ Tst workflow requires manual approval
- ✅ Prd workflow requires manual approval
- ✅ Both workflows deploy successfully
- ✅ Verification steps pass

**Validation**:
- Manually trigger tst deployment
- Manually trigger prd deployment

---

#### 10.6 Test Complete CI/CD Flow

**Actions**:
1. Create feature branch
2. Make code change
3. Open PR
4. Verify PR validation runs
5. Merge to main
6. Verify dev deployment
7. Promote to tst
8. Promote to prd

**Acceptance Criteria**:
- ✅ PR validation works
- ✅ Dev auto-deploys
- ✅ Tst manual deploy works
- ✅ Prd manual deploy works

**Validation**:
- Full workflow test

---

### Phase 10 Completion Checklist

- [ ] GitHub repository configured
- [ ] PR validation workflow implemented
- [ ] AWS OIDC federation configured
- [ ] Dev deployment workflow implemented
- [ ] Tst deployment workflow implemented
- [ ] Prd deployment workflow implemented
- [ ] Complete CI/CD flow tested
- [ ] Phase validated and signed off

---

## 9.12 Phase 11: Testing & Validation

**Goal**: Comprehensive testing across all environments

---

### Tasks

#### 11.1 Backend Unit Tests

**Actions**:
1. Write tests for all services
2. Write tests for all repositories
3. Write tests for authentication middleware
4. Achieve >80% code coverage

**Test Files**:
- `tests/test_skills_service.py`
- `tests/test_user_service.py`
- `tests/test_search_service.py`
- `tests/test_embeddings_service.py`
- `tests/test_user_repository.py`
- `tests/test_auth_middleware.py`

**Acceptance Criteria**:
- ✅ All tests pass
- ✅ >80% code coverage
- ✅ No critical issues

**Validation**:
```bash
pytest --cov=skill-search/backend --cov-report=html
```

---

#### 11.2 Frontend Unit Tests

**Actions**:
1. Write tests for components
2. Write tests for hooks
3. Write tests for services
4. Achieve >70% code coverage

**Test Files**:
- `src/__tests__/HomePage.test.tsx`
- `src/__tests__/SelectorPage.test.tsx`
- `src/__tests__/SearchPage.test.tsx`
- `src/__tests__/useAuth.test.ts`
- `src/__tests__/api-client.test.ts`

**Acceptance Criteria**:
- ✅ All tests pass
- ✅ >70% code coverage
- ✅ No critical issues

**Validation**:
```bash
npm run test -- --coverage
```

---

#### 11.3 Integration Tests

**Actions**:
1. Create integration test suite
2. Test API endpoints end-to-end
3. Test authentication flow
4. Test data persistence

**Test Scenarios**:
- User registration and login
- Skills CRUD operations
- Search functionality
- Admin operations
- Embeddings job workflow

**Acceptance Criteria**:
- ✅ All integration tests pass
- ✅ Tests run against dev environment

**Validation**:
```bash
python scripts/test_api.py --environment dev
```

---

#### 11.4 Performance Testing

**Actions**:
1. Load test API endpoints
2. Test search performance with large datasets
3. Test caching effectiveness
4. Identify bottlenecks

**Tools**:
- Apache JMeter or Locust
- CloudWatch metrics

**Acceptance Criteria**:
- ✅ API handles 100 concurrent users
- ✅ Search response time <2s
- ✅ Cache hit rate >80%

**Validation**:
- Review CloudWatch metrics

---

#### 11.5 Security Testing

**Actions**:
1. Run OWASP ZAP scan
2. Test authentication bypass attempts
3. Test authorization checks
4. Test input validation

**Acceptance Criteria**:
- ✅ No critical vulnerabilities
- ✅ All auth checks working
- ✅ Input validation effective

**Validation**:
- Security scan report

---

#### 11.6 User Acceptance Testing (UAT)

**Actions**:
1. Recruit test users
2. Create UAT test plan
3. Conduct guided testing sessions
4. Collect feedback
5. Prioritize issues

**Test Scenarios**:
- Complete user workflows
- Mobile responsiveness
- Browser compatibility
- Accessibility

**Acceptance Criteria**:
- ✅ All critical issues resolved
- ✅ User feedback positive
- ✅ UAT sign-off obtained

**Validation**:
- UAT report

---

### Phase 11 Completion Checklist

- [ ] Backend unit tests completed
- [ ] Frontend unit tests completed
- [ ] Integration tests completed
- [ ] Performance testing completed
- [ ] Security testing completed
- [ ] UAT completed
- [ ] All issues resolved or triaged
- [ ] Phase validated and signed off

---

## 9.13 Phase 12: Documentation

**Goal**: Complete all documentation for handoff

---

### Tasks

#### 12.1 Update README Files

**Actions**:
1. Update main `README.md`
2. Update `skill-search/README-skill-search.md`
3. Update `skill-selector/README-skill-selector.md`
4. Update `skill-embeddings/README-skill-embeddings.md`

**Acceptance Criteria**:
- ✅ Architecture documented
- ✅ Setup instructions updated
- ✅ Usage examples provided
- ✅ Links to detailed docs

---

#### 12.2 API Documentation

**Actions**:
1. Generate OpenAPI spec from FastAPI
2. Host Swagger UI
3. Document authentication
4. Document error codes

**Acceptance Criteria**:
- ✅ OpenAPI spec available at `/docs`
- ✅ All endpoints documented
- ✅ Request/response examples

---

#### 12.3 Operational Runbooks

**Actions**:
1. Create Section 10 runbooks (see below)
2. Document common operations
3. Document troubleshooting

**Acceptance Criteria**:
- ✅ 5 runbooks created
- ✅ Step-by-step procedures
- ✅ Troubleshooting guides

---

#### 12.4 Architecture Diagrams

**Actions**:
1. Create infrastructure diagram
2. Create application flow diagram
3. Create data flow diagram
4. Create authentication flow diagram

**Acceptance Criteria**:
- ✅ All diagrams created
- ✅ Diagrams in PRODUCTIONISATION.md

---

### Phase 12 Completion Checklist

- [ ] README files updated
- [ ] API documentation generated
- [ ] Operational runbooks created
- [ ] Architecture diagrams created
- [ ] Phase validated and signed off

---

## 9.14 Phase 13: Production Launch

**Goal**: Final production deployment and go-live

---

### Tasks

#### 13.1 Pre-Launch Checklist

**Actions**:
1. Verify all previous phases complete
2. Review all documentation
3. Verify backups configured
4. Verify monitoring configured
5. Verify security best practices

**Acceptance Criteria**:
- ✅ All phases signed off
- ✅ Documentation complete
- ✅ Backups enabled
- ✅ Monitoring active
- ✅ Security reviewed

---

#### 13.2 Production Deployment

**Actions**:
1. Deploy backend to prd ECS
2. Deploy frontend to prd CloudFront
3. Deploy infrastructure with CDK
4. Verify all services healthy

**Acceptance Criteria**:
- ✅ All services deployed
- ✅ Health checks passing
- ✅ Smoke tests passing

**Validation**:
```bash
# Health check
curl https://skills-app.example.com/api/health

# Frontend
open https://skills-app.example.com
```

---

#### 13.3 Data Migration to Production

**Actions**:
1. Run production data migration
2. Verify data integrity
3. Test with production users

**Acceptance Criteria**:
- ✅ All users migrated
- ✅ All skills data current
- ✅ No data loss

---

#### 13.4 Post-Launch Monitoring

**Actions**:
1. Monitor CloudWatch logs
2. Monitor CloudWatch metrics
3. Monitor user feedback
4. Monitor error rates

**Acceptance Criteria**:
- ✅ No critical errors
- ✅ Performance acceptable
- ✅ User feedback positive

---

#### 13.5 Handoff and Training

**Actions**:
1. Conduct admin training session
2. Conduct user training session
3. Hand off to support team
4. Schedule post-launch review

**Acceptance Criteria**:
- ✅ Training completed
- ✅ Support team ready
- ✅ Post-launch review scheduled

---

### Phase 13 Completion Checklist

- [ ] Pre-launch checklist complete
- [ ] Production deployment successful
- [ ] Data migration complete
- [ ] 24-hour monitoring complete
- [ ] Training completed
- [ ] Handoff complete
- [ ] Project complete! 🎉

---

## 9.15 Rollback Procedures

### Emergency Rollback

**Scenario**: Critical issue in production requiring immediate rollback

**Actions**:
1. Identify failing component (frontend, backend, infrastructure)
2. Execute rollback:

**Backend Rollback**:
```bash
# Revert to previous Docker image
aws ecs update-service \
  --cluster skills-app-prd \
  --service skills-app-backend-prd \
  --task-definition skills-app-backend-prd:PREVIOUS_REVISION
```

**Frontend Rollback**:
```bash
# Restore previous S3 version
aws s3 sync s3://skills-app-frontend-prd-abc123/ s3://skills-app-frontend-prd-abc123-backup/
# Invalidate CloudFront
aws cloudfront create-invalidation --distribution-id EXYZ --paths "/*"
```

**Infrastructure Rollback**:
```bash
# Rollback CDK stack
cdk deploy SkillsApp-prd --rollback
```

3. Verify rollback successful
4. Investigate root cause
5. Create incident report

---

## 9.16 Risk Mitigation

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Azure AD SAML misconfiguration | High | Medium | Test thoroughly in dev/tst before prd |
| Data migration failure | High | Low | Test migration script multiple times, maintain backups |
| Performance degradation | Medium | Medium | Load test before launch, monitor closely |
| Cost overrun | Medium | Low | Monitor AWS costs daily, set billing alarms |
| Third-party API rate limits | Low | Low | Implement retry logic, monitor quotas |
| Security vulnerability | High | Low | Security scanning in CI/CD, regular audits |

---

[← Back to CI/CD Pipeline Setup](./08-cicd-pipeline-setup.md) | [Next: Operational Runbooks →](./10-operational-runbooks.md)
