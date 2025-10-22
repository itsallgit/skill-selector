# 2. Architecture Overview

## 2.1 Technology Stack Summary

This section compares the current state technology stack with the production technology stack.

---

### 2.1.1 Frontend Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **Framework** | • Selector: Vanilla JavaScript<br>• Search: React 18.2.0 | React 18.2.0 (unified application) | Selector will be ported to React components |
| **Routing** | • Selector: Multi-page (index.html, users.html)<br>• Search: React Router 6.20.0 | React Router 6.20.0 | SPA with client-side routing |
| **HTTP Client** | • Selector: Fetch API<br>• Search: Axios 1.6.0 | Axios 1.6.0 | Consistent API client across app |
| **State Management** | • Selector: Global objects<br>• Search: React useState/hooks | React Context API + useState/hooks | Centralized auth, skills, user contexts |
| **UI Icons** | • Selector: Unicode emojis<br>• Search: React Icons 5.5.0 | React Icons 5.5.0 | Consistent iconography |
| **Build Tool** | • Selector: None (raw HTML/JS/CSS)<br>• Search: React Scripts 5.0.1 | React Scripts 5.0.1 (Create React App) | Production-optimized builds |
| **Hosting** | • Selector: S3 static website (public)<br>• Search: Docker container (localhost:3000) | S3 + CloudFront CDN | HTTPS, global distribution, caching |
| **Authentication** | None | Amazon Cognito SDK (@aws-sdk/client-cognito-identity-provider) | JWT-based auth with session storage |
| **Security** | • No CSP<br>• No CORS handling<br>• HTTP only | • Content Security Policy headers<br>• CORS configured<br>• HTTPS only | Security hardening |

---

### 2.1.2 Backend Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **Framework** | FastAPI 0.104.1 | FastAPI 0.104.1 | Kept for consistency, proven framework |
| **Web Server** | Uvicorn 0.24.0 (standard) | Uvicorn 0.24.0 (standard) | ASGI server for FastAPI |
| **Python Version** | 3.11+ (implied) | 3.11+ | Specified in Dockerfile |
| **Data Validation** | Pydantic 2.5.0 | Pydantic 2.5.0 | Type-safe request/response models |
| **Configuration** | pydantic-settings 2.1.0 + .env file | pydantic-settings 2.1.0 + environment variables | Environment-based config |
| **AWS SDK** | boto3 >=1.34.0 | boto3 >=1.34.0 | S3, DynamoDB, Bedrock, ECS clients |
| **Authentication** | None | python-jose[cryptography] + requests | JWT validation middleware |
| **Logging** | Basic Python logging | Structured JSON logging to CloudWatch | Production-grade observability |
| **Testing** | Minimal | Pytest + unit/integration tests | Comprehensive test coverage |
| **Hosting** | Docker container (localhost:8000) | ECS Fargate behind Application Load Balancer | HTTPS (port 443), auto-scaling capable |
| **Container Registry** | Local Docker images | Amazon ECR | Versioned image storage |

---

### 2.1.3 Data Storage Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **User Data** | S3 individual JSON files (`users/{email}.json`) | DynamoDB table with email as primary key | Sub-10ms read/write latency |
| **Skills Master** | S3 JSON file (`skills-master.json`) | S3 JSON (versioned) + backend in-memory cache | 5-minute TTL, force refresh capability |
| **Configuration** | S3 JSON files (skill-levels, skill-ratings) | S3 JSON files + backend in-memory cache | Loaded at startup, exposed via API |
| **Embeddings Vectors** | S3 Vector Index | S3 Vector Index (unchanged) | Already in production state |
| **Embeddings JSONL** | Local file (`skill-embeddings.jsonl`) | S3 JSON Lines file (versioned) | For incremental embedding updates |
| **Job Tracking** | Not applicable | DynamoDB table (EmbeddingsJobs) | Track async embeddings generation status |
| **User Repository** | In-memory (loaded from `user_db.json`) | DynamoDB queries (real-time) | Eliminated ingestion script requirement |

---

### 2.1.4 Infrastructure & Deployment Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **Infrastructure as Code** | Manual AWS Console + bash scripts | AWS CDK (Python) | Declarative, version-controlled infra |
| **CI/CD** | None (manual deployment) | GitHub Actions | Automated build, test, deploy |
| **Container Orchestration** | Docker Compose (local) | Amazon ECS Fargate | Managed containers, no EC2 instances |
| **Load Balancing** | None | Application Load Balancer (ALB) | HTTPS termination, health checks |
| **CDN** | None | Amazon CloudFront | Global edge caching for frontend |
| **DNS** | S3 website endpoint | Custom domain (optional) via Route 53 | Professional URLs |
| **SSL/TLS** | None (HTTP) | ACM certificates + HTTPS | Encrypted traffic |
| **Networking** | Public internet | VPC with public/private subnets | Network isolation |
| **Secrets Management** | .env file (local) | Environment variables in ECS task | Secure credential injection |
| **Image Registry** | Local Docker daemon | Amazon Elastic Container Registry (ECR) | Versioned, scanned images |

---

### 2.1.5 Authentication & Authorization Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **Identity Provider** | None | Azure Active Directory (SAML 2.0) | Corporate SSO |
| **Auth Service** | None | Amazon Cognito User Pool | User management, token issuance |
| **Auth Protocol** | None | OAuth 2.0 / OpenID Connect | Industry-standard auth flow |
| **Token Format** | None | JWT (JSON Web Tokens) | Stateless authentication |
| **Token Storage** | None | Session Storage (frontend) | Browser-based, cleared on tab close |
| **Authorization** | None | Cognito User Groups (users, admins) | Role-based access control |
| **Session Management** | None | Cognito (1-hour default) | Configurable token expiry |

---

### 2.1.6 AI/ML Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **Embedding Model** | AWS Bedrock Titan v2 | AWS Bedrock Titan v2 (unchanged) | amazon.titan-embed-text-v2:0 |
| **Vector Index** | S3 Vector Index | S3 Vector Index (unchanged) | Semantic search capability |
| **Embedding Generation** | Manual Python script execution | Async ECS Fargate task (on-demand) | Triggered from admin UI |
| **Vector Dimensions** | 1024 | 1024 (unchanged) | Titan v2 embedding size |

---

### 2.1.7 Monitoring & Logging Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **Application Logs** | Console output (Docker logs) | AWS CloudWatch Logs | Centralized, searchable |
| **Log Format** | Unstructured text | Structured JSON | Machine-parseable |
| **Log Retention** | Not managed | 7-30 days (environment-dependent) | Cost-optimized retention |
| **Metrics** | None | CloudWatch default metrics (ECS, ALB, DynamoDB) | Basic operational visibility |
| **Dashboards** | None | Not implemented (Release 1) | Future enhancement |
| **Alerts** | None | Not implemented (Release 1) | Future enhancement |
| **Tracing** | None | Not implemented (Release 1) | Future enhancement |

---

### 2.1.8 Development & Testing Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **Version Control** | Git + GitHub | Git + GitHub (unchanged) | Source code management |
| **Branching Strategy** | Ad-hoc | Gitflow (main, develop, feature/*) | Structured releases |
| **Code Review** | None | Required PR reviews | Quality gate |
| **Linting** | None | ESLint (frontend), Black/Flake8 (backend) | Code quality enforcement |
| **Unit Testing** | None | Pytest (backend), Jest (frontend) | Automated testing |
| **Integration Testing** | Manual API testing | Automated API tests | CI pipeline validation |
| **Local Development** | Docker Compose | Docker Compose + AWS SAM (optional) | Consistent dev environment |
| **Environment Management** | Single environment (local) | Three environments (dev, tst, prd) | Staged releases |

---

### 2.1.9 Security Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **Network Security** | None | Security Groups, NACLs | VPC-level firewalling |
| **Encryption in Transit** | None (HTTP) | TLS 1.2+ (HTTPS) | ALB termination |
| **Encryption at Rest** | S3 server-side | S3 + DynamoDB server-side encryption | AWS-managed keys |
| **Secrets Storage** | .env file | ECS environment variables | Runtime injection |
| **API Security** | None | JWT validation, CORS, CSP headers | Multi-layer protection |
| **IAM** | Manual access keys | IAM roles with least-privilege policies | No long-lived credentials |
| **Vulnerability Scanning** | None | ECR image scanning (basic) | Container security |

---

### 2.1.10 Cost Management Technologies

| Technology | Current State | Production State | Notes |
|------------|---------------|------------------|-------|
| **Compute Pricing** | Local hardware | Fargate on-demand (single task per env) | Pay-per-use |
| **Storage Pricing** | S3 standard | S3 standard + DynamoDB on-demand | Pay-per-request |
| **Data Transfer** | Local network | CloudFront + ALB | CDN edge caching reduces costs |
| **Cost Monitoring** | None | AWS Cost Explorer (manual) | Monthly cost tracking |
| **Cost Optimization** | Not applicable | Fargate Spot (optional for dev/tst) | 70% savings on compute |

---

[← Back to Executive Summary](./01-executive-summary.md) | [Next: Data Model Specifications →](./03-data-model-specifications.md)
