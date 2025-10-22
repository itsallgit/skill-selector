# 3. Data Model Specifications

This section defines all data models, schemas, and storage structures for the production application.

---

## 3.1 DynamoDB Tables

### 3.1.1 Users Table

**Table Name**: `skills-app-users-{environment}`  
(e.g., `skills-app-users-dev`, `skills-app-users-tst`, `skills-app-users-prd`)

**Purpose**: Store user profile and skill selection data

**Primary Key**:
- **Partition Key**: `email` (String)

**Attributes**:

| Attribute | Type | Required | Description | Example |
|-----------|------|----------|-------------|---------|
| `email` | String | Yes | User email (primary identifier) | `"user@deloitte.com"` |
| `name` | String | No | User display name (derived from email) | `"user"` |
| `skills` | List<Map> | Yes | Array of skill objects | See Skills Object structure below |
| `createdAt` | String | Yes | ISO 8601 timestamp of account creation | `"2025-10-20T10:30:00Z"` |
| `updatedAt` | String | Yes | ISO 8601 timestamp of last update | `"2025-10-20T14:45:00Z"` |
| `lastLoginAt` | String | No | ISO 8601 timestamp of last login (optional) | `"2025-10-20T14:00:00Z"` |

**Skills Object Structure** (within `skills` list):

```json
{
  "skillId": "L3B1Q56G",
  "rating": 2,
  "updatedAt": "2025-10-20T10:30:00Z"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `skillId` | String | Yes | Unique skill identifier (from skills-master.json) |
| `rating` | Number | Yes | Skill proficiency rating (1=Beginner, 2=Intermediate, 3=Advanced) |
| `updatedAt` | String | Yes | ISO 8601 timestamp when skill was last modified |

**Full Example Item**:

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

**Capacity Mode**: On-Demand  
**Point-in-Time Recovery**: Enabled  
**Encryption**: AWS-managed keys (SSE-KMS)

---

### 3.1.2 Users Table - Global Secondary Index (GSI): SkillIndex

**Index Name**: `SkillIndex`

**Purpose**: Enable queries to find all users who have a specific skill

**Index Keys**:
- **Partition Key**: `skillId` (String)
- **Sort Key**: `email` (String)

**Projection**: `ALL` (project all attributes for efficient queries)

**Note**: This is a **sparse index**. Items are only added to the index when a user has skills. The GSI is automatically maintained by DynamoDB when skills are added/removed from user items.

**Query Pattern Example**:
```python
# Find all users with skill "L3B1Q56G"
response = table.query(
    IndexName='SkillIndex',
    KeyConditionExpression='skillId = :skillId',
    ExpressionAttributeValues={':skillId': 'L3B1Q56G'}
)
```

**Access Pattern**:
1. Query GSI to get list of emails with the skill
2. Perform in-memory filtering for rating threshold (if needed)
3. Perform in-memory sorting by rating (if needed)

---

### 3.1.3 EmbeddingsJobs Table

**Table Name**: `skills-app-embeddings-jobs-{environment}`

**Purpose**: Track status of async embeddings generation jobs

**Primary Key**:
- **Partition Key**: `jobId` (String) - UUID v4

**Attributes**:

| Attribute | Type | Required | Description | Example |
|-----------|------|----------|-------------|---------|
| `jobId` | String | Yes | Unique job identifier (UUID) | `"a1b2c3d4-e5f6-7890-abcd-ef1234567890"` |
| `status` | String | Yes | Job status | `"RUNNING"`, `"COMPLETED"`, `"FAILED"` |
| `startedBy` | String | Yes | Email of admin who triggered job | `"admin@deloitte.com"` |
| `startedAt` | String | Yes | ISO 8601 timestamp when job started | `"2025-10-20T15:00:00Z"` |
| `completedAt` | String | No | ISO 8601 timestamp when job completed | `"2025-10-20T15:05:30Z"` |
| `skillsProcessed` | Number | Yes | Number of skills processed so far | `42` |
| `totalSkills` | Number | No | Total number of skills to process | `205` |
| `errors` | List<String> | No | Array of error messages (if any) | `["Failed to generate embedding for L3XYZ"]` |
| `ecsTaskArn` | String | No | ARN of ECS task running the job | `"arn:aws:ecs:..."` |

**Full Example Item**:

```json
{
  "jobId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "COMPLETED",
  "startedBy": "admin@deloitte.com",
  "startedAt": "2025-10-20T15:00:00Z",
  "completedAt": "2025-10-20T15:05:30Z",
  "skillsProcessed": 205,
  "totalSkills": 205,
  "errors": [],
  "ecsTaskArn": "arn:aws:ecs:ap-southeast-2:123456789012:task/skills-app-prd/abc123"
}
```

**Capacity Mode**: On-Demand  
**TTL**: 30 days (automatically delete old job records)  
**TTL Attribute**: `expiresAt` (epoch timestamp, calculated as `startedAt + 30 days`)

---

### 3.1.4 Access Patterns & Query Examples

#### Pattern 1: Get User Profile
**Use Case**: User logs in, load their skill selections

```python
response = table.get_item(
    Key={'email': 'user@deloitte.com'}
)
user = response.get('Item')
```

**Expected Latency**: <10ms  
**Consistency**: Strong consistency

---

#### Pattern 2: Update User Skills
**Use Case**: User saves new skill selections

```python
table.update_item(
    Key={'email': 'user@deloitte.com'},
    UpdateExpression='SET skills = :skills, updatedAt = :updatedAt',
    ExpressionAttributeValues={
        ':skills': [
            {'skillId': 'L3B1Q56G', 'rating': 2, 'updatedAt': '2025-10-20T10:30:00Z'},
            {'skillId': 'L430BJSR', 'rating': 3, 'updatedAt': '2025-10-20T10:32:00Z'}
        ],
        ':updatedAt': '2025-10-20T10:32:00Z'
    }
)
```

**Expected Latency**: <10ms  
**Consistency**: Strong consistency

---

#### Pattern 3: Find Users with Specific Skill
**Use Case**: Search finds users who have "AWS Lambda" skill

```python
# Step 1: Query GSI
response = table.query(
    IndexName='SkillIndex',
    KeyConditionExpression='skillId = :skillId',
    ExpressionAttributeValues={':skillId': 'L430BJSR'}
)

emails = [item['email'] for item in response['Items']]

# Step 2: Batch get full user records
keys = [{'email': email} for email in emails]
response = dynamodb_client.batch_get_item(
    RequestItems={
        'skills-app-users-prd': {'Keys': keys}
    }
)

users = response['Responses']['skills-app-users-prd']

# Step 3: In-memory filtering by rating (if needed)
users_with_rating_3 = [
    user for user in users
    if any(skill['skillId'] == 'L430BJSR' and skill['rating'] >= 3 for skill in user['skills'])
]
```

**Expected Latency**: <100ms (for hundreds of users)  
**Consistency**: Eventual consistency (GSI)

---

#### Pattern 4: Track Embeddings Job Status
**Use Case**: Admin polls for job completion

```python
# Get job status
response = embeddings_jobs_table.get_item(
    Key={'jobId': 'a1b2c3d4-e5f6-7890-abcd-ef1234567890'}
)
job = response.get('Item')

print(f"Status: {job['status']}")
print(f"Progress: {job['skillsProcessed']}/{job.get('totalSkills', '?')}")
```

**Expected Latency**: <10ms

---

## 3.2 S3 Bucket Structure

### 3.2.1 General Purpose Data Bucket

**Bucket Name**: `skills-app-data-{environment}-{random-suffix}`  
(e.g., `skills-app-data-prd-a1b2c3d4`)

**Purpose**: Store skills master, configuration files, embeddings JSONL, and application data

**Versioning**: Enabled  
**Encryption**: AES-256 (SSE-S3)  
**Public Access**: Blocked (all access via backend API)

**Directory Structure**:

```
skills-app-data-{env}-{suffix}/
├── skills/
│   ├── skills-master.json                    # Latest skills master (hierarchical JSON)
│   └── versions/
│       ├── skills-master-2025-10-20T10:00:00Z.json
│       ├── skills-master-2025-11-15T14:30:00Z.json
│       └── ...
│
├── embeddings/
│   ├── skill-embeddings.jsonl                # Latest embeddings JSONL
│   └── versions/
│       ├── skill-embeddings-2025-10-20T10:05:00Z.jsonl
│       ├── skill-embeddings-2025-11-15T14:35:00Z.jsonl
│       └── ...
│
└── config/
    ├── skill-levels-mapping.json             # Skill level definitions
    └── skill-ratings-mapping.json            # Skill rating definitions
```

**File Specifications**:

#### `skills/skills-master.json`
- **Format**: JSON (hierarchical structure)
- **Size**: ~30-50 KB
- **Update Frequency**: Monthly or less
- **Content**: Full skills taxonomy (4 levels)
- **Example Structure**:
```json
[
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
        "skills": [
          {
            "id": "L3B1Q56G",
            "level": 3,
            "title": "Digital Transformation Planning",
            "description": "Developing comprehensive strategies..."
          }
        ]
      }
    ]
  }
]
```

#### `embeddings/skill-embeddings.jsonl`
- **Format**: JSON Lines (one JSON object per line)
- **Size**: ~500 KB - 2 MB (depends on skill count)
- **Update Frequency**: When skills master changes
- **Content**: Flattened skills with embeddings
- **Example Lines**:
```jsonl
{"skill_id":"L3B1Q56G","text":"Digital Transformation Planning: Developing comprehensive strategies for organizational digital transformation including technology roadmaps, change management, and ROI analysis.","embedding":[0.023,-0.145,...,0.089],"hierarchy":["Technology","Digital Strategy"],"level":3,"timestamp":"2025-10-20T10:05:00Z"}
{"skill_id":"L3RN0LZY","text":"Technology Architecture Design: Designing scalable technology architectures that support business objectives and enable future growth and innovation.","embedding":[0.031,-0.092,...,0.076],"hierarchy":["Technology","Digital Strategy"],"level":3,"timestamp":"2025-10-20T10:05:01Z"}
```

#### `config/skill-levels-mapping.json`
- **Format**: JSON
- **Size**: <1 KB
- **Update Frequency**: Rarely (structure changes)
- **Content**:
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

#### `config/skill-ratings-mapping.json`
- **Format**: JSON
- **Size**: <1 KB
- **Update Frequency**: Rarely
- **Content**:
```json
{
  "ratings": [
    {"value": 1, "name": "Beginner", "description": "Learning the fundamentals", "color": "#E3F2FD"},
    {"value": 2, "name": "Intermediate", "description": "Comfortable with core concepts", "color": "#64B5F6"},
    {"value": 3, "name": "Advanced", "description": "Deep expertise and mastery", "color": "#1976D2"}
  ]
}
```

---

### 3.2.2 S3 Vector Bucket

**Bucket Name**: Created automatically by S3 Vector service  
(e.g., `skills-vectors-1760324372-ap-southeast-2`)

**Purpose**: Store vector embeddings for semantic search

**Vector Index Name**: `skills-index`

**Bucket Type**: S3 Vector-enabled bucket

**Access**: Via S3 Vector API only (not standard S3 API)

**Content**: Managed entirely by S3 Vector service, not directly accessible

**Configuration**:
- **Dimension**: 1024 (Titan v2 embedding size)
- **Distance Metric**: Cosine similarity
- **Index Type**: Approximate Nearest Neighbor (ANN)

**Note**: This bucket is created via the existing `skill-embeddings.py` script and requires no changes for production.

---

### 3.2.3 Frontend Static Assets Bucket

**Bucket Name**: `skills-app-frontend-{environment}-{random-suffix}`

**Purpose**: Store React build artifacts (HTML, JS, CSS, assets)

**Versioning**: Disabled (not needed, controlled by CI/CD)  
**Encryption**: AES-256 (SSE-S3)  
**Public Access**: Via CloudFront only (OAI/OAC)

**Directory Structure** (after `npm run build`):

```
skills-app-frontend-{env}-{suffix}/
├── index.html
├── favicon.ico
├── manifest.json
├── robots.txt
├── static/
│   ├── css/
│   │   └── main.{hash}.css
│   ├── js/
│   │   ├── main.{hash}.js
│   │   └── {chunk}.{hash}.js
│   └── media/
│       └── ... (images, fonts)
└── asset-manifest.json
```

**Object Metadata**:
- `Content-Type`: Set appropriately (text/html, application/javascript, text/css, etc.)
- `Cache-Control`: 
  - `index.html`: `no-cache` (always check for updates)
  - Static assets: `public, max-age=31536000` (1 year, immutable)

---

### 3.2.4 S3 Versioning Strategy

#### Skills Master Versioning

**Versioning Method**: Manual timestamped copies + S3 versioning

**When Version is Created**:
- Admin saves updated skills via UI
- Backend stores both:
  1. Latest version at `skills/skills-master.json` (overwrites)
  2. Timestamped copy at `skills/versions/skills-master-{ISO8601}.json`

**Version Naming**:
- Format: `skills-master-YYYY-MM-DDTHH:MM:SSZ.json`
- Example: `skills-master-2025-10-20T10:00:00Z.json`

**Rollback Procedure**:
1. List versions: `aws s3 ls s3://bucket/skills/versions/`
2. Copy desired version to latest: `aws s3 cp s3://bucket/skills/versions/skills-master-{timestamp}.json s3://bucket/skills/skills-master.json`
3. Trigger backend cache reload via API: `POST /api/admin/skills/reload`

#### Embeddings Versioning

**Versioning Method**: Manual timestamped copies

**When Version is Created**:
- Admin triggers embeddings generation
- Backend creates new JSONL with all skills (including unchanged)
- Backend stores both:
  1. Latest version at `embeddings/skill-embeddings.jsonl`
  2. Timestamped copy at `embeddings/versions/skill-embeddings-{ISO8601}.jsonl`

**Version Naming**:
- Format: `skill-embeddings-YYYY-MM-DDTHH:MM:SSZ.jsonl`
- Example: `skill-embeddings-2025-10-20T10:05:00Z.jsonl`

---

## 3.3 In-Memory Data Structures (Backend)

### 3.3.1 Skills Cache

**Purpose**: Fast O(1) lookups for skill metadata during search/scoring

**Storage Location**: Backend FastAPI application memory (per ECS task)

**Cache Structure**:

```python
{
    "hierarchical": [  # Full hierarchical structure (for GET /api/skills)
        {
            "id": "L1VX34BJ",
            "level": 1,
            "title": "Technology",
            "skills": [...]
        }
    ],
    "flat": {  # Flattened for O(1) lookups
        "L3B1Q56G": {
            "id": "L3B1Q56G",
            "level": 3,
            "title": "Digital Transformation Planning",
            "description": "...",
            "ancestorIds": ["L1VX34BJ", "L2ZG2HTE"]
        },
        "L430BJSR": {
            "id": "L430BJSR",
            "level": 4,
            "title": "AWS Lambda",
            "description": "...",
            "ancestorIds": ["L1VX34BJ", "L2B5980F", "L31C0VU2"]
        }
    },
    "cached_at": "2025-10-20T10:00:00Z",  # Timestamp of cache load
    "ttl": 300  # TTL in seconds (5 minutes)
}
```

**Cache Invalidation**: 5-minute TTL + force refresh capability

**Refresh Triggers**:
1. TTL expiry (automatic)
2. Admin saves skills (immediate reload)
3. Admin calls `/api/admin/skills/reload` (manual)

---

### 3.3.2 Configuration Cache

**Purpose**: Fast access to skill levels and ratings configuration

**Storage Location**: Backend FastAPI application memory (loaded at startup)

**Cache Structure**:

```python
{
    "skill_levels": {
        1: "Level 1 Capabilities",
        2: "Level 2 Capabilities",
        3: "Generic Skills",
        4: "Technologies"
    },
    "skill_ratings": {
        1: {"name": "Beginner", "description": "...", "color": "#E3F2FD"},
        2: {"name": "Intermediate", "description": "...", "color": "#64B5F6"},
        3: {"name": "Advanced", "description": "...", "color": "#1976D2"}
    }
}
```

**Cache Invalidation**: None (loaded at startup, requires container restart to update)

---

## 3.4 Data Migration Summary

| Data Type | Current Location | Production Location | Migration Method |
|-----------|------------------|---------------------|------------------|
| **User Skill Selections** | S3: `users/{email}.json` | DynamoDB: `Users` table | No migration (fresh start) |
| **Skills Master** | Local + S3 (manual upload) | S3 (CDK deployed) | Copy from `data/skills-master.json` |
| **Configuration Files** | Local + S3 (manual upload) | S3 (CDK deployed) | Copy from `data/*.json` |
| **Embeddings JSONL** | Local filesystem | S3 (generated in production) | Regenerate via admin UI |
| **Vector Index** | S3 Vector bucket | S3 Vector bucket | Regenerate via admin UI |

**Migration Steps** (detailed in Phase 1 of implementation plan):
1. CDK deployment copies initial `skills-master.json`, `skill-levels-mapping.json`, `skill-ratings-mapping.json` to S3
2. After deployment, admin logs in and triggers embeddings generation
3. Users log in and re-select their skills (fresh start)

---

[← Back to Architecture Overview](./02-architecture-overview.md) | [Next: API Specification →](./04-api-specification.md)
