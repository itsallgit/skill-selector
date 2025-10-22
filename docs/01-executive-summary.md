# 1. Executive Summary

## Key Changes: Current State → Production

This section outlines the major changes required to productionise the Skills Selector and Search application.

---

### 1.1 User-Facing Changes

| Change | Current State | Production State |
|--------|---------------|------------------|
| **Authentication** | No authentication - public S3 website | Azure AD SSO via Amazon Cognito - login required for all access |
| **Application Structure** | Two separate applications:<br>• Skill Selector (vanilla JS, S3 hosted)<br>• Skill Search (React + FastAPI, Docker local) | Unified React SPA with integrated Selector and Search capabilities |
| **User Interface** | Two different UIs with separate navigation | Single unified UI with home page, selector, search, and admin sections |
| **Skill Selection** | Direct S3 file read/write for user data | Authenticated API calls to backend, data stored in DynamoDB |
| **Skill Search** | Local Docker deployment only | Production-hosted with CloudFront CDN for global access |
| **Admin Capabilities** | Manual script execution for embeddings, manual S3 uploads | Web-based admin UI for skill management and embeddings generation |
| **Data Access** | Users can view raw JSON files in S3 | Secure API-based access with authentication and authorization |

---

### 1.2 Solution Architecture Changes

| Component | Current State | Production State |
|-----------|---------------|------------------|
| **Frontend Hosting** | • Selector: S3 static website (public)<br>• Search: Docker container (localhost) | Unified React SPA on S3 + CloudFront (authenticated) |
| **Backend API** | FastAPI in Docker (local only, port 8000) | FastAPI on ECS Fargate behind ALB with public HTTPS endpoint |
| **Authentication** | None | Amazon Cognito User Pool with Azure AD SAML federation |
| **User Data Storage** | Individual JSON files in S3 bucket | DynamoDB table with GSI for skill-based queries |
| **Skills Master Storage** | S3 JSON file (manually uploaded) | S3 JSON with versioning + backend in-memory cache (TTL-based) |
| **Configuration Storage** | S3 JSON files (manually uploaded) | S3 JSON files loaded at backend startup, exposed via API |
| **Embeddings Storage** | Local JSONL file, vectors in S3 Vector Index | JSONL in S3 (versioned), vectors in S3 Vector Index |
| **Embeddings Generation** | Manual Python script execution locally | Async ECS Fargate task triggered from admin UI |
| **Infrastructure** | Manual AWS resource creation | AWS CDK (Python) - single deployment for all infrastructure |
| **Deployment** | Manual Docker commands, manual S3 uploads | GitHub Actions CI/CD with automated deployments |
| **Environments** | Single local development environment | Three environments: dev, tst, prd (all in AWS) |
| **Networking** | Local network only | VPC with public/private subnets, ALB, NAT Gateway |
| **Security** | No access control, HTTP only | JWT-based authentication, HTTPS only, CORS, CSP headers |
| **Monitoring** | No centralized logging | CloudWatch Logs with structured JSON logging |
| **Scalability** | Single Docker container on localhost | Horizontal scaling capability (ECS service auto-scaling) |
| **Data Consistency** | File-based, eventual consistency | Strong consistency (DynamoDB), TTL-based cache refresh |
| **API Contract** | Informal, backend-only | OpenAPI 3.0 specification, documented endpoints |

---

### 1.3 Data Migration

| Data Type | Current State | Migration Required |
|-----------|---------------|-------------------|
| **Users** | Individual JSON files in S3 `users/` folder | **No migration** - fresh start, users will re-enter skills |
| **Skills Master** | `data/skills-master.json` (local + S3) | Deploy via CDK to production S3 bucket |
| **Configuration** | `data/skill-levels-mapping.json`<br>`data/skill-ratings-mapping.json` | Deploy via CDK to production S3 bucket |
| **Embeddings** | Local `skill-embeddings.jsonl` file | Regenerate in production environment |

---

### 1.4 New Capabilities in Production

| Capability | Description |
|------------|-------------|
| **Unified Home Page** | Landing page with navigation to Selector and Search |
| **Admin Dashboard** | Web-based interface for skill management and embeddings generation |
| **Skill Management UI** | Admin ability to edit skills master via web UI instead of manual file updates |
| **Async Embeddings** | Background job processing with status tracking and progress updates |
| **Force Refresh** | User ability to force reload skills master from S3 |
| **Version History** | S3 versioning for skills master and embeddings JSONL for rollback capability |
| **Role-Based Access** | Admin group for privileged operations |
| **Multi-Environment** | Separate dev, tst, prd environments for safe testing and staged releases |

---

### 1.5 Technology Additions

| Technology | Purpose |
|-----------|---------|
| **Amazon Cognito** | User authentication and authorization |
| **DynamoDB** | User data persistence with fast queries |
| **ECS Fargate** | Containerized backend hosting |
| **Application Load Balancer** | HTTPS termination and traffic routing |
| **CloudFront** | CDN for frontend assets with global distribution |
| **AWS CDK (Python)** | Infrastructure as Code for repeatable deployments |
| **GitHub Actions** | CI/CD automation |
| **Amazon ECR** | Docker image registry |

---

[← Back to Main Document](../PRODUCTIONISATION.md) | [Next: Architecture Overview →](./02-architecture-overview.md)
