# 4. API Specification

This section defines all REST API endpoints for the production application, including authentication requirements, request/response models, and OpenAPI documentation.

---

## 4.1 Authentication

### 4.1.1 Cognito Configuration

**User Pool Configuration**:

| Property | Value |
|----------|-------|
| **User Pool Name** | `skills-app-{environment}` |
| **Sign-in Options** | Email |
| **Multi-Factor Authentication** | Optional (not required for Release 1) |
| **Password Policy** | Not used (Azure AD manages passwords) |
| **User Pool Domain** | `skills-app-{environment}` (e.g., `skills-app-prd`) |
| **Identity Providers** | Azure AD (SAML 2.0) |

**User Attributes**:
- `email` (required, verified via Azure AD)
- `name` (optional, derived from email if not provided)

**User Groups**:
1. `users` - Default group, all authenticated users (read/write skills, search)
2. `admins` - Privileged group for skill management and embeddings generation

**App Client Configuration**:

| Property | Value |
|----------|-------|
| **Client Name** | `skills-app-web-client-{environment}` |
| **Client Type** | Public (no client secret) |
| **Auth Flows** | `ALLOW_USER_SRP_AUTH` |
| **OAuth Flows** | Authorization Code Grant, Implicit Grant |
| **OAuth Scopes** | `openid`, `email`, `profile` |
| **Callback URLs** | `https://{cloudfront-domain}/callback`, `http://localhost:3000/callback` |
| **Logout URLs** | `https://{cloudfront-domain}`, `http://localhost:3000` |
| **Identity Providers** | AzureAD (SAML) |

**Azure AD SAML Configuration**:
- **Federation Metadata URL**: `https://login.microsoftonline.com/{tenant-id}/federationmetadata/2007-06/federationmetadata.xml`
- **Attribute Mapping**:
  - SAML `http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress` → Cognito `email`
  - SAML `http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name` → Cognito `name`

---

### 4.1.2 JWT Token Structure

**Access Token Claims** (decoded):

```json
{
  "sub": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "cognito:groups": ["users", "admins"],
  "email_verified": true,
  "iss": "https://cognito-idp.ap-southeast-2.amazonaws.com/ap-southeast-2_ABC123",
  "cognito:username": "AzureAD_user@deloitte.com",
  "origin_jti": "...",
  "aud": "1a2b3c4d5e6f7g8h9i0j",
  "token_use": "access",
  "auth_time": 1697812800,
  "exp": 1697816400,
  "iat": 1697812800,
  "jti": "...",
  "email": "user@deloitte.com"
}
```

**Key Claims Used**:
- `email`: User identifier (matches DynamoDB primary key)
- `cognito:groups`: Array of group memberships for authorization
- `exp`: Token expiry (default 1 hour)

**Token Storage (Frontend)**:
- Location: `sessionStorage` (browser)
- Key: `accessToken`
- Cleared on: Browser tab close, logout, token expiry

---

### 4.1.3 JWT Token Validation Logic

**Backend Middleware** (FastAPI dependency):

**File**: `backend/auth/cognito.py`

**Implementation Requirements**:
1. Extract `Authorization` header from request
2. Validate header format: `Bearer {token}`
3. Decode JWT header to get Key ID (`kid`)
4. Fetch Cognito JWKS (JSON Web Key Set) from `https://cognito-idp.{region}.amazonaws.com/{user-pool-id}/.well-known/jwks.json`
5. Verify JWT signature using public key from JWKS
6. Validate token claims:
   - `iss` matches Cognito issuer URL
   - `aud` matches App Client ID
   - `token_use` is `access`
   - `exp` is not expired
7. Return decoded claims (user context)

**Dependencies to Add**:
- `python-jose[cryptography]==3.3.0` (JWT validation)
- `requests==2.31.0` (JWKS fetching)

**Error Responses**:
- Missing/invalid header → `401 Unauthorized`
- Expired token → `401 Unauthorized, {"detail": "Token expired"}`
- Invalid signature → `401 Unauthorized, {"detail": "Invalid token"}`
- Missing required claims → `401 Unauthorized, {"detail": "Invalid token claims"}`

**Usage in Routes**:
```python
from auth.cognito import get_current_user, require_admin

@router.get("/api/users/me")
async def get_my_profile(user: dict = Depends(get_current_user)):
    # user = {"email": "...", "cognito:groups": [...], ...}
    ...

@router.post("/api/admin/skills")
async def update_skills(user: dict = Depends(require_admin)):
    # Automatically validates admin group membership
    ...
```

---

## 4.2 API Endpoints

### Base URL

| Environment | Base URL |
|-------------|----------|
| **Development** | `https://api-dev.skills-app.internal` (via ALB DNS) |
| **Test** | `https://api-tst.skills-app.internal` |
| **Production** | `https://api-prd.skills-app.internal` |

**Note**: Custom domain names optional; can use ALB DNS names directly.

---

### 4.2.1 Skills Endpoints

#### **GET /api/skills**

**Purpose**: Retrieve full hierarchical skills master for Skill Selector UI

**Authentication**: Required (any authenticated user)

**Query Parameters**:

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `force_refresh` | boolean | No | `false` | Force reload from S3, bypass cache |

**Request Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "skills": [
    {
      "id": "L1VX34BJ",
      "level": 1,
      "title": "Technology",
      "description": "Expertise in technology strategy...",
      "skills": [
        {
          "id": "L2ZG2HTE",
          "level": 2,
          "title": "Digital Strategy",
          "description": "Strategic planning...",
          "skills": [...]
        }
      ]
    }
  ],
  "count": 205,
  "lastUpdated": "2025-10-20T10:00:00Z",
  "cached": true
}
```

**Response Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `skills` | Array | Full hierarchical skills array |
| `count` | Number | Total number of skills (flattened count) |
| `lastUpdated` | String | ISO 8601 timestamp of last S3 update |
| `cached` | Boolean | Whether response was from cache (false if force_refresh=true) |

**Error Responses**:
- `401 Unauthorized`: Missing or invalid token
- `500 Internal Server Error`: Failed to load skills from S3

**Cache Behavior**:
- If cache valid (< 5 min old) and `force_refresh=false`: Return cached data
- If cache expired or `force_refresh=true`: Reload from S3, update cache, return fresh data

---

#### **GET /api/skills/{skillId}**

**Purpose**: Retrieve single skill metadata by ID (used during search/scoring)

**Authentication**: Required (any authenticated user)

**Path Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `skillId` | String | Unique skill identifier (e.g., "L3B1Q56G") |

**Request Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "id": "L3B1Q56G",
  "level": 3,
  "title": "Digital Transformation Planning",
  "description": "Developing comprehensive strategies for organizational digital transformation including technology roadmaps, change management, and ROI analysis.",
  "ancestorIds": ["L1VX34BJ", "L2ZG2HTE"]
}
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid token
- `404 Not Found`: Skill ID not found in skills master

---

#### **POST /api/admin/skills**

**Purpose**: Update skills master (admin only)

**Authentication**: Required (admin group only)

**Request Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body**:
```json
{
  "skills": [
    {
      "id": "L1VX34BJ",
      "level": 1,
      "title": "Technology",
      "description": "...",
      "skills": [...]
    }
  ]
}
```

**Request Body Validation**:
- `skills` array must be present and non-empty
- Each skill must have: `id`, `level`, `title`
- Skill IDs must be unique across entire hierarchy
- Levels must be 1, 2, 3, or 4
- Level hierarchy must be valid (L2 under L1, L3 under L2, L4 under L3)

**Process**:
1. Validate JSON structure
2. Save versioned copy to S3: `skills/versions/skills-master-{timestamp}.json`
3. Update latest version: `skills/skills-master.json`
4. Flatten hierarchy and store in backend cache
5. Return success response

**Response** (200 OK):
```json
{
  "success": true,
  "version": "2025-10-20T15:30:00Z",
  "skillsCount": 205,
  "updatedBy": "admin@deloitte.com",
  "cacheReloaded": true
}
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid token
- `403 Forbidden`: User not in admins group
- `400 Bad Request`: Invalid JSON structure, validation errors
- `500 Internal Server Error`: Failed to save to S3

**Note**: This is a synchronous operation. Response may take 3-10 seconds for large skill sets.

---

#### **POST /api/admin/skills/reload**

**Purpose**: Manually reload skills cache from S3 (admin only)

**Authentication**: Required (admin group only)

**Request Headers**:
```
Authorization: Bearer {access_token}
```

**Request Body**: None

**Response** (200 OK):
```json
{
  "success": true,
  "skillsCount": 205,
  "reloadedBy": "admin@deloitte.com",
  "reloadedAt": "2025-10-20T15:35:00Z"
}
```

**Use Case**: If S3 was updated externally (e.g., manual upload), admin can trigger cache reload without waiting for TTL expiry.

---

### 4.2.2 User Endpoints

#### **GET /api/users/me**

**Purpose**: Get current user's profile and skill selections

**Authentication**: Required (any authenticated user)

**Request Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "email": "user@deloitte.com",
  "name": "user",
  "skills": [
    {
      "skillId": "L3B1Q56G",
      "rating": 2,
      "updatedAt": "2025-10-20T10:30:00Z"
    },
    {
      "skillId": "L430BJSR",
      "rating": 3,
      "updatedAt": "2025-10-20T10:32:00Z"
    }
  ],
  "createdAt": "2025-10-15T09:00:00Z",
  "updatedAt": "2025-10-20T10:32:00Z",
  "lastLoginAt": "2025-10-20T09:55:00Z"
}
```

**Response** (404 Not Found) - First-time user:
```json
{
  "detail": "User profile not found. Please select your skills to create profile."
}
```

**Process**:
1. Extract email from JWT token
2. Query DynamoDB Users table with email as key
3. If user exists, return profile
4. If user doesn't exist, return 404 (frontend creates profile on first skill save)

---

#### **PUT /api/users/me/skills**

**Purpose**: Update current user's skill selections

**Authentication**: Required (any authenticated user)

**Request Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body**:
```json
{
  "skills": [
    {
      "skillId": "L3B1Q56G",
      "rating": 2
    },
    {
      "skillId": "L430BJSR",
      "rating": 3
    }
  ]
}
```

**Request Body Validation**:
- `skills` must be an array (can be empty)
- Each skill must have `skillId` (string) and `rating` (1, 2, or 3)
- Skill IDs must exist in skills master (validated against cache)
- No duplicate skill IDs allowed

**Process**:
1. Extract email from JWT token
2. Validate all skill IDs exist in skills master
3. Add `updatedAt` timestamp to each skill
4. Upsert DynamoDB Users table:
   - If user exists: Update skills list and `updatedAt`
   - If new user: Create user item with skills, set `createdAt` and `updatedAt`
5. Update `lastLoginAt` timestamp
6. Return updated profile

**Response** (200 OK):
```json
{
  "email": "user@deloitte.com",
  "name": "user",
  "skills": [
    {
      "skillId": "L3B1Q56G",
      "rating": 2,
      "updatedAt": "2025-10-20T15:40:00Z"
    },
    {
      "skillId": "L430BJSR",
      "rating": 3,
      "updatedAt": "2025-10-20T15:40:00Z"
    }
  ],
  "createdAt": "2025-10-15T09:00:00Z",
  "updatedAt": "2025-10-20T15:40:00Z",
  "lastLoginAt": "2025-10-20T15:39:00Z"
}
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid token
- `400 Bad Request`: Invalid skill IDs, invalid ratings, validation errors
- `500 Internal Server Error`: DynamoDB write failure

---

### 4.2.3 Search Endpoints

#### **POST /api/search**

**Purpose**: Semantic search for users by skill query

**Authentication**: Required (any authenticated user)

**Request Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body**:
```json
{
  "query": "AWS Lambda and serverless architecture",
  "top_k_skills": 10,
  "top_n_users": 5
}
```

**Request Body Fields**:

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `query` | String | Yes | - | Natural language skill query |
| `top_k_skills` | Number | No | 20 | Number of skills to retrieve from vector search |
| `top_n_users` | Number | No | 5 | Number of top users to return in summary |

**Process** (as per current implementation):
1. Generate embedding for query using AWS Bedrock Titan v2
2. Search S3 Vector Index for top K matching skills
3. Query DynamoDB Users table via GSI to find users with those skills
4. Score and rank users using current scoring algorithm (coverage + expertise)
5. Organize users into score buckets
6. Return matched skills, top users, and bucket distribution

**Response** (200 OK):
```json
{
  "matched_skills": [
    {
      "skill_id": "L430BJSR",
      "title": "AWS Lambda",
      "level": 4,
      "parent_titles": ["Technology", "Cloud Solutions", "Serverless Architecture"],
      "similarity": 0.89,
      "color": "🟦"
    }
  ],
  "top_users": [
    {
      "email": "user1@deloitte.com",
      "name": "user1",
      "score": 8.5,
      "coverage_score": 4.2,
      "expertise_score": 4.3,
      "matched_skills": [
        {
          "skill_id": "L430BJSR",
          "title": "AWS Lambda",
          "rating": 3,
          "similarity": 0.89
        }
      ]
    }
  ],
  "buckets": [
    {
      "range": "8-10",
      "count": 2,
      "users": [...]
    }
  ],
  "total_matched_users": 15,
  "query": "AWS Lambda and serverless architecture"
}
```

**Response** (200 OK) - No results:
```json
{
  "matched_skills": [],
  "top_users": [],
  "buckets": [],
  "total_matched_users": 0,
  "query": "nonexistent skill query"
}
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid token
- `400 Bad Request`: Empty query, invalid parameters
- `500 Internal Server Error`: Bedrock failure, vector search failure, DynamoDB query failure

**Current Implementation Files** (to be adapted):
- `skill-search/backend/services/vector_search.py` - Vector search logic
- `skill-search/backend/services/scoring.py` - Scoring algorithm
- `skill-search/backend/api/routes.py` (lines 28-155) - Search endpoint

---

### 4.2.4 Configuration Endpoints

#### **GET /api/config/skill-levels**

**Purpose**: Get skill level definitions (L1-L4 names)

**Authentication**: Required (any authenticated user)

**Request Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "skillNames": [
    {"level": 1, "name": "Level 1 Capabilities"},
    {"level": 2, "name": "Level 2 Capabilities"},
    {"level": 3, "name": "Generic Skills"},
    {"level": 4, "name": "Technologies"}
  ]
}
```

**Cache**: Loaded at backend startup from `config/skill-levels-mapping.json`

---

#### **GET /api/config/skill-ratings**

**Purpose**: Get skill rating definitions (1-3 proficiency levels)

**Authentication**: Required (any authenticated user)

**Request Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "ratings": [
    {"value": 1, "name": "Beginner", "description": "Learning the fundamentals", "color": "#E3F2FD"},
    {"value": 2, "name": "Intermediate", "description": "Comfortable with core concepts", "color": "#64B5F6"},
    {"value": 3, "name": "Advanced", "description": "Deep expertise and mastery", "color": "#1976D2"}
  ]
}
```

**Cache**: Loaded at backend startup from `config/skill-ratings-mapping.json`

---

### 4.2.5 Admin Endpoints

#### **POST /api/admin/embeddings/generate**

**Purpose**: Trigger async embeddings generation (admin only)

**Authentication**: Required (admin group only)

**Request Headers**:
```
Authorization: Bearer {access_token}
```

**Request Body**: None

**Process**:
1. Validate user is in admins group
2. Generate unique job ID (UUID)
3. Create job record in DynamoDB EmbeddingsJobs table (status: RUNNING)
4. Trigger ECS Fargate task to run embeddings worker
5. Return job ID and status

**Response** (202 Accepted):
```json
{
  "jobId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "RUNNING",
  "message": "Embeddings generation started. Check status at /api/admin/embeddings/status/{jobId}",
  "estimatedDuration": "2-5 minutes"
}
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid token
- `403 Forbidden`: User not in admins group
- `500 Internal Server Error`: Failed to start ECS task

---

#### **GET /api/admin/embeddings/status/{jobId}**

**Purpose**: Get status of embeddings generation job

**Authentication**: Required (any authenticated user can check job status)

**Path Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `jobId` | String | UUID of embeddings job |

**Request Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK) - Running:
```json
{
  "jobId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "RUNNING",
  "startedBy": "admin@deloitte.com",
  "startedAt": "2025-10-20T15:00:00Z",
  "skillsProcessed": 42,
  "totalSkills": 205,
  "progress": 20.5
}
```

**Response** (200 OK) - Completed:
```json
{
  "jobId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "COMPLETED",
  "startedBy": "admin@deloitte.com",
  "startedAt": "2025-10-20T15:00:00Z",
  "completedAt": "2025-10-20T15:05:30Z",
  "skillsProcessed": 205,
  "totalSkills": 205,
  "duration": "5m 30s",
  "errors": []
}
```

**Response** (200 OK) - Failed:
```json
{
  "jobId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "FAILED",
  "startedBy": "admin@deloitte.com",
  "startedAt": "2025-10-20T15:00:00Z",
  "completedAt": "2025-10-20T15:02:15Z",
  "skillsProcessed": 50,
  "totalSkills": 205,
  "errors": [
    "Bedrock API rate limit exceeded",
    "Failed to generate embedding for skill L3XYZ: timeout"
  ]
}
```

**Error Responses**:
- `401 Unauthorized`: Missing or invalid token
- `404 Not Found`: Job ID not found

---

## 4.3 Request/Response Models

### 4.3.1 Pydantic Model Definitions

**File**: `backend/api/models.py`

**Models to Define**:

```python
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from datetime import datetime

# Skills Models
class SkillInput(BaseModel):
    skillId: str = Field(..., min_length=1)
    rating: int = Field(..., ge=1, le=3)

class SkillOutput(BaseModel):
    skillId: str
    rating: int
    updatedAt: str

# User Models
class UserProfile(BaseModel):
    email: str
    name: str
    skills: List[SkillOutput]
    createdAt: str
    updatedAt: str
    lastLoginAt: Optional[str] = None

class UpdateSkillsRequest(BaseModel):
    skills: List[SkillInput]
    
    @field_validator('skills')
    def validate_skills(cls, v):
        # Check for duplicate skill IDs
        skill_ids = [skill.skillId for skill in v]
        if len(skill_ids) != len(set(skill_ids)):
            raise ValueError('Duplicate skill IDs not allowed')
        return v

# Search Models
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k_skills: int = Field(20, ge=1, le=50)
    top_n_users: int = Field(5, ge=1, le=20)

class MatchedSkill(BaseModel):
    skill_id: str
    title: str
    level: int
    parent_titles: List[str]
    similarity: float
    color: str

class UserResult(BaseModel):
    email: str
    name: str
    score: float
    coverage_score: float
    expertise_score: float
    matched_skills: List[dict]

class ScoreBucket(BaseModel):
    range: str
    count: int
    users: List[UserResult]

class SearchResponse(BaseModel):
    matched_skills: List[MatchedSkill]
    top_users: List[UserResult]
    buckets: List[ScoreBucket]
    total_matched_users: int
    query: str

# Admin Models
class SkillsMasterRequest(BaseModel):
    skills: List[dict]

class SkillsMasterResponse(BaseModel):
    success: bool
    version: str
    skillsCount: int
    updatedBy: str
    cacheReloaded: bool

class EmbeddingsJobResponse(BaseModel):
    jobId: str
    status: str
    message: Optional[str] = None
    estimatedDuration: Optional[str] = None

class EmbeddingsJobStatus(BaseModel):
    jobId: str
    status: str
    startedBy: str
    startedAt: str
    completedAt: Optional[str] = None
    skillsProcessed: int
    totalSkills: Optional[int] = None
    progress: Optional[float] = None
    duration: Optional[str] = None
    errors: List[str] = []

# Health Check
class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
```

---

### 4.3.2 Error Response Format

**Standard Error Response**:

```json
{
  "detail": "Error message describing what went wrong",
  "error_code": "OPTIONAL_ERROR_CODE",
  "timestamp": "2025-10-20T15:00:00Z"
}
```

**HTTP Status Codes Used**:

| Code | Status | Usage |
|------|--------|-------|
| 200 | OK | Successful request |
| 201 | Created | Resource created (not used in Release 1) |
| 202 | Accepted | Async job accepted |
| 400 | Bad Request | Invalid input, validation errors |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Insufficient permissions (not admin) |
| 404 | Not Found | Resource not found (user, skill, job) |
| 500 | Internal Server Error | Unexpected server error |

**Validation Error Response** (400):
```json
{
  "detail": [
    {
      "loc": ["body", "skills", 0, "rating"],
      "msg": "ensure this value is less than or equal to 3",
      "type": "value_error.number.not_le"
    }
  ]
}
```

---

### 4.3.3 Validation Rules

**Skill ID Validation**:
- Pattern: `L[1-4][A-Z0-9]{6,8}` (e.g., "L3B1Q56G", "L430BJSR")
- Must exist in skills master when saving user skills

**Rating Validation**:
- Must be integer: 1, 2, or 3
- 1 = Beginner, 2 = Intermediate, 3 = Advanced

**Email Validation**:
- Extracted from JWT token (no manual input)
- Must match Cognito-verified email

**Query String Validation**:
- Minimum length: 1 character
- Maximum length: 500 characters
- No validation on content (semantic search handles natural language)

---

## 4.4 OpenAPI Specification

### 4.4.1 Auto-Generation Setup

**FastAPI Configuration** (in `backend/main.py`):

```python
app = FastAPI(
    title="Skills App API",
    description="API for skill selection, search, and management",
    version="1.0.0",
    docs_url="/api/docs",  # Swagger UI
    redoc_url="/api/redoc",  # ReDoc alternative
    openapi_url="/api/openapi.json",
    contact={
        "name": "Skills App Team",
        "email": "skills-app@deloitte.com"
    },
    license_info={
        "name": "Internal Use Only"
    }
)
```

**Security Scheme Configuration**:

```python
from fastapi.openapi.utils import get_openapi

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    openapi_schema["components"]["securitySchemes"] = {
        "CognitoAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT token from Amazon Cognito"
        }
    }
    
    openapi_schema["security"] = [{"CognitoAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
```

---

### 4.4.2 Documentation Access

**Swagger UI**: `https://{api-base-url}/api/docs`  
**ReDoc**: `https://{api-base-url}/api/redoc`  
**OpenAPI JSON**: `https://{api-base-url}/api/openapi.json`

**Access Control**:
- Documentation endpoints require authentication (same as API)
- Swagger UI allows testing endpoints with Bearer token input

**Usage**:
1. Navigate to Swagger UI
2. Click "Authorize" button
3. Enter JWT token in format: `Bearer {token}`
4. Test endpoints interactively

---

[← Back to Data Model Specifications](./03-data-model-specifications.md) | [Next: Infrastructure Specifications →](./05-infrastructure-specifications.md)
