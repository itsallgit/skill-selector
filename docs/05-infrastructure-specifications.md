# 5. Infrastructure Specifications

This section defines all AWS infrastructure components, CDK project structure, and configuration for the production application.

---

## 5.1 CDK Project Structure

### 5.1.1 Directory Layout

Create new directory: `cdk/` at project root

```
skill-selector-and-search/
├── cdk/
│   ├── app.py                      # CDK app entry point
│   ├── cdk.json                    # CDK configuration
│   ├── requirements.txt            # Python dependencies
│   ├── README.md                   # CDK-specific documentation
│   ├── stacks/
│   │   ├── __init__.py
│   │   ├── skills_app_stack.py    # Main application stack
│   │   └── config.py               # Stack configuration dataclass
│   ├── constructs/
│   │   ├── __init__.py
│   │   ├── network.py              # VPC, subnets, security groups
│   │   ├── storage.py              # S3, DynamoDB
│   │   ├── compute.py              # ECS, Fargate, ALB
│   │   ├── cdn.py                  # CloudFront
│   │   └── auth.py                 # Cognito
│   └── tests/
│       └── unit/
│           └── test_stack.py
```

---

### 5.1.2 Stack Definitions

**File**: `cdk/app.py`

```python
#!/usr/bin/env python3
import aws_cdk as cdk
from stacks.skills_app_stack import SkillsAppStack
from stacks.config import StackConfig

app = cdk.App()

# Development Environment
SkillsAppStack(
    app,
    "SkillsApp-dev",
    config=StackConfig(
        environment="dev",
        fargate_cpu=256,
        fargate_memory=512,
        fargate_desired_count=1,
        fargate_use_spot=True,
        log_retention_days=7,
        frontend_domain=None,  # Use CloudFront default domain
    ),
    env=cdk.Environment(
        account="YOUR_AWS_ACCOUNT_ID",
        region="ap-southeast-2"
    ),
    description="Skills App - Development Environment"
)

# Test Environment
SkillsAppStack(
    app,
    "SkillsApp-tst",
    config=StackConfig(
        environment="tst",
        fargate_cpu=256,
        fargate_memory=512,
        fargate_desired_count=1,
        fargate_use_spot=True,
        log_retention_days=14,
        frontend_domain=None,
    ),
    env=cdk.Environment(
        account="YOUR_AWS_ACCOUNT_ID",
        region="ap-southeast-2"
    ),
    description="Skills App - Test Environment"
)

# Production Environment
SkillsAppStack(
    app,
    "SkillsApp-prd",
    config=StackConfig(
        environment="prd",
        fargate_cpu=256,
        fargate_memory=512,
        fargate_desired_count=1,
        fargate_use_spot=False,  # On-Demand for reliability
        log_retention_days=30,
        frontend_domain=None,  # Can add custom domain later
    ),
    env=cdk.Environment(
        account="YOUR_AWS_ACCOUNT_ID",
        region="ap-southeast-2"
    ),
    description="Skills App - Production Environment"
)

app.synth()
```

**Dependencies** (`cdk/requirements.txt`):
```
aws-cdk-lib==2.100.0
constructs>=10.0.0,<11.0.0
```

---

### 5.1.3 Construct Organization

**File**: `cdk/stacks/config.py`

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class StackConfig:
    """Configuration for a single environment stack."""
    environment: str  # 'dev', 'tst', 'prd'
    fargate_cpu: int  # 256, 512, 1024, 2048, 4096
    fargate_memory: int  # 512, 1024, 2048, etc.
    fargate_desired_count: int  # 1 for Release 1
    fargate_use_spot: bool  # True for dev/tst, False for prd
    log_retention_days: int  # 7, 14, 30
    frontend_domain: Optional[str]  # Custom domain (optional)
```

**File**: `cdk/stacks/skills_app_stack.py` (high-level structure):

```python
from aws_cdk import Stack
from constructs import Construct
from stacks.config import StackConfig
from constructs.network import NetworkConstruct
from constructs.storage import StorageConstruct
from constructs.auth import AuthConstruct
from constructs.compute import ComputeConstruct
from constructs.cdn import CdnConstruct

class SkillsAppStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, config: StackConfig, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        
        self.config = config
        
        # 1. Networking
        self.network = NetworkConstruct(self, "Network", config=config)
        
        # 2. Storage (S3, DynamoDB)
        self.storage = StorageConstruct(self, "Storage", config=config)
        
        # 3. Authentication (Cognito)
        self.auth = AuthConstruct(self, "Auth", config=config)
        
        # 4. Compute (ECS, ALB)
        self.compute = ComputeConstruct(
            self, "Compute",
            config=config,
            vpc=self.network.vpc,
            data_bucket=self.storage.data_bucket,
            vector_bucket_name=self.storage.vector_bucket_name,
            users_table=self.storage.users_table,
            embeddings_jobs_table=self.storage.embeddings_jobs_table,
            user_pool=self.auth.user_pool,
        )
        
        # 5. CDN (CloudFront for frontend)
        self.cdn = CdnConstruct(
            self, "CDN",
            config=config,
            frontend_bucket=self.storage.frontend_bucket,
            alb=self.compute.alb,
        )
        
        # Outputs
        self._create_outputs()
    
    def _create_outputs(self):
        # Output key values for reference
        ...
```

---

## 5.2 Networking

### 5.2.1 VPC Configuration

**File**: `cdk/constructs/network.py`

**VPC Specifications**:

| Property | Value |
|----------|-------|
| **CIDR Block** | `10.0.0.0/16` |
| **Availability Zones** | 2 (ap-southeast-2a, ap-southeast-2b) |
| **Public Subnets** | 2 (one per AZ) |
| **Private Subnets** | 2 (one per AZ) |
| **NAT Gateways** | 1 (cost optimization, single AZ) |
| **Internet Gateway** | 1 (for public subnets) |

**Implementation**:
```python
from aws_cdk import aws_ec2 as ec2

vpc = ec2.Vpc(
    self, "VPC",
    max_azs=2,
    cidr="10.0.0.0/16",
    nat_gateways=1,  # Single NAT for cost savings
    subnet_configuration=[
        ec2.SubnetConfiguration(
            name="Public",
            subnet_type=ec2.SubnetType.PUBLIC,
            cidr_mask=24
        ),
        ec2.SubnetConfiguration(
            name="Private",
            subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
            cidr_mask=24
        )
    ],
    enable_dns_hostnames=True,
    enable_dns_support=True,
)
```

---

### 5.2.2 Subnets

**Public Subnets** (for ALB):

| Subnet | CIDR | AZ | Purpose |
|--------|------|----|---------| 
| Public-1 | `10.0.0.0/24` | ap-southeast-2a | ALB, NAT Gateway |
| Public-2 | `10.0.1.0/24` | ap-southeast-2b | ALB (HA) |

**Private Subnets** (for ECS Fargate):

| Subnet | CIDR | AZ | Purpose |
|--------|------|----|---------| 
| Private-1 | `10.0.100.0/24` | ap-southeast-2a | ECS Tasks |
| Private-2 | `10.0.101.0/24` | ap-southeast-2b | ECS Tasks (HA) |

**Routing**:
- Public subnets route to Internet Gateway
- Private subnets route to NAT Gateway (for outbound internet access to AWS services)

---

### 5.2.3 Security Groups

#### ALB Security Group

**Name**: `skills-app-alb-sg-{environment}`

**Inbound Rules**:

| Port | Protocol | Source | Description |
|------|----------|--------|-------------|
| 443 | TCP | 0.0.0.0/0 | HTTPS from internet |
| 80 | TCP | 0.0.0.0/0 | HTTP (redirect to HTTPS) |

**Outbound Rules**:

| Port | Protocol | Destination | Description |
|------|----------|-------------|-------------|
| 8000 | TCP | ECS Security Group | Backend API |

**Implementation**:
```python
alb_sg = ec2.SecurityGroup(
    self, "ALBSecurityGroup",
    vpc=vpc,
    description="Security group for Application Load Balancer",
    allow_all_outbound=False,
)

alb_sg.add_ingress_rule(
    ec2.Peer.any_ipv4(),
    ec2.Port.tcp(443),
    "Allow HTTPS from internet"
)

alb_sg.add_ingress_rule(
    ec2.Peer.any_ipv4(),
    ec2.Port.tcp(80),
    "Allow HTTP (redirect to HTTPS)"
)
```

---

#### ECS Security Group

**Name**: `skills-app-ecs-sg-{environment}`

**Inbound Rules**:

| Port | Protocol | Source | Description |
|------|----------|--------|-------------|
| 8000 | TCP | ALB Security Group | Backend API from ALB |

**Outbound Rules**:

| Port | Protocol | Destination | Description |
|------|----------|-------------|-------------|
| 443 | TCP | 0.0.0.0/0 | HTTPS to AWS services (S3, DynamoDB, Bedrock, etc.) |

**Implementation**:
```python
ecs_sg = ec2.SecurityGroup(
    self, "ECSSecurityGroup",
    vpc=vpc,
    description="Security group for ECS Fargate tasks",
    allow_all_outbound=True,  # Simplified for AWS service access
)

ecs_sg.add_ingress_rule(
    alb_sg,
    ec2.Port.tcp(8000),
    "Allow traffic from ALB"
)
```

---

### 5.2.4 NAT Gateway Strategy

**NAT Gateway Configuration**:
- **Count**: 1 (single NAT for cost optimization)
- **Location**: Public subnet in AZ ap-southeast-2a
- **Elastic IP**: Automatically allocated

**Cost Consideration**:
- Single NAT Gateway: ~$33/month + data transfer
- High Availability (2 NAT Gateways): ~$66/month + data transfer
- For Release 1, single NAT is acceptable (ECS tasks in both AZs can route through single NAT)

**Trade-off**:
- ✅ Cost savings (~$33/month)
- ⚠️ Single point of failure (if NAT Gateway fails, ECS tasks lose internet access)
- ✅ For Release 1 with 1 ECS task, this is acceptable

**Future Enhancement** (if HA required):
```python
vpc = ec2.Vpc(
    self, "VPC",
    nat_gateways=2,  # One per AZ
    ...
)
```

---

## 5.3 Compute

### 5.3.1 ECS Cluster

**File**: `cdk/constructs/compute.py`

**Cluster Specifications**:

| Property | Value |
|----------|-------|
| **Cluster Name** | `skills-app-{environment}` |
| **Capacity Provider** | AWS Fargate / Fargate Spot |
| **Container Insights** | Disabled (Release 1, can enable later) |

**Implementation**:
```python
from aws_cdk import aws_ecs as ecs

cluster = ecs.Cluster(
    self, "Cluster",
    cluster_name=f"skills-app-{config.environment}",
    vpc=vpc,
    enable_fargate_capacity_providers=True,
)
```

---

### 5.3.2 Fargate Task Definition (Backend)

**Task Definition Specifications**:

| Property | Value |
|----------|-------|
| **Family** | `skills-app-backend-{environment}` |
| **CPU** | 256 (.25 vCPU) |
| **Memory** | 512 MB |
| **Network Mode** | awsvpc |
| **Launch Type** | Fargate / Fargate Spot |

**Container Definition**:

| Property | Value |
|----------|-------|
| **Container Name** | `backend` |
| **Image** | `{account}.dkr.ecr.{region}.amazonaws.com/skills-app-backend-{env}:latest` |
| **Port Mappings** | 8000 (TCP) |
| **Logging** | CloudWatch Logs |
| **Log Group** | `/aws/ecs/skills-app-{environment}` |
| **Environment Variables** | See table below |

**Environment Variables**:

| Variable | Value | Source |
|----------|-------|--------|
| `ENVIRONMENT` | dev/tst/prd | CDK config |
| `AWS_PROFILE` | Not set (use IAM role) | - |
| `AWS_REGION` | ap-southeast-2 | CDK config |
| `DATA_BUCKET` | skills-app-data-{env}-{suffix} | CDK reference |
| `VECTOR_BUCKET` | skills-vectors-{suffix} | CDK reference |
| `USERS_TABLE` | skills-app-users-{env} | CDK reference |
| `EMBEDDINGS_JOBS_TABLE` | skills-app-embeddings-jobs-{env} | CDK reference |
| `COGNITO_USER_POOL_ID` | {user-pool-id} | CDK reference |
| `COGNITO_CLIENT_ID` | {client-id} | CDK reference |
| `COGNITO_REGION` | ap-southeast-2 | CDK config |
| `CORS_ORIGINS` | https://{cloudfront-domain},http://localhost:3000 | CDK reference |

**Implementation**:
```python
task_definition = ecs.FargateTaskDefinition(
    self, "BackendTaskDef",
    family=f"skills-app-backend-{config.environment}",
    cpu=config.fargate_cpu,
    memory_limit_mib=config.fargate_memory,
    execution_role=execution_role,  # For pulling ECR image, writing logs
    task_role=task_role,  # For accessing AWS services (S3, DynamoDB, etc.)
)

container = task_definition.add_container(
    "backend",
    image=ecs.ContainerImage.from_ecr_repository(
        repository=ecr_repository,
        tag="latest"
    ),
    logging=ecs.LogDrivers.aws_logs(
        stream_prefix="backend",
        log_group=log_group,
    ),
    environment={
        "ENVIRONMENT": config.environment,
        "AWS_REGION": self.region,
        "DATA_BUCKET": data_bucket.bucket_name,
        "VECTOR_BUCKET": vector_bucket_name,
        "USERS_TABLE": users_table.table_name,
        "EMBEDDINGS_JOBS_TABLE": embeddings_jobs_table.table_name,
        "COGNITO_USER_POOL_ID": user_pool.user_pool_id,
        "COGNITO_CLIENT_ID": user_pool_client.user_pool_client_id,
        "COGNITO_REGION": self.region,
        "CORS_ORIGINS": cors_origins,
    },
    port_mappings=[
        ecs.PortMapping(container_port=8000, protocol=ecs.Protocol.TCP)
    ],
)
```

---

### 5.3.3 Fargate Task Definition (Embeddings Worker)

**Task Definition Specifications**:

| Property | Value |
|----------|-------|
| **Family** | `skills-app-embeddings-worker-{environment}` |
| **CPU** | 512 (.5 vCPU) |
| **Memory** | 1024 MB |
| **Network Mode** | awsvpc |
| **Launch Type** | Fargate |

**Container Definition**:

| Property | Value |
|----------|-------|
| **Container Name** | `embeddings-worker` |
| **Image** | Same as backend (includes embeddings script) |
| **Command** | `["python", "workers/embeddings_worker.py"]` |
| **Environment Variables** | Similar to backend + JOB_ID (passed at runtime) |

**Differences from Backend**:
- Higher CPU/memory for embeddings generation
- Different entry point (worker script instead of FastAPI)
- Run on-demand (not as a service)

**Implementation**:
```python
embeddings_task_def = ecs.FargateTaskDefinition(
    self, "EmbeddingsWorkerTaskDef",
    family=f"skills-app-embeddings-worker-{config.environment}",
    cpu=512,
    memory_limit_mib=1024,
    execution_role=execution_role,
    task_role=task_role,  # Same permissions as backend
)

embeddings_container = embeddings_task_def.add_container(
    "embeddings-worker",
    image=ecs.ContainerImage.from_ecr_repository(
        repository=ecr_repository,
        tag="latest"
    ),
    command=["python", "workers/embeddings_worker.py"],
    logging=ecs.LogDrivers.aws_logs(
        stream_prefix="embeddings-worker",
        log_group=log_group,
    ),
    environment={
        # Same as backend
    },
)
```

**Runtime Invocation** (from backend API):
```python
# When admin triggers embeddings generation
ecs_client.run_task(
    cluster=cluster_name,
    taskDefinition=f"skills-app-embeddings-worker-{environment}",
    launchType="FARGATE",
    networkConfiguration={
        "awsvpcConfiguration": {
            "subnets": [private_subnet_ids],
            "securityGroups": [ecs_sg_id],
            "assignPublicIp": "DISABLED",
        }
    },
    overrides={
        "containerOverrides": [{
            "name": "embeddings-worker",
            "environment": [
                {"name": "JOB_ID", "value": job_id},
            ]
        }]
    }
)
```

---

### 5.3.4 Application Load Balancer

**ALB Specifications**:

| Property | Value |
|----------|-------|
| **Name** | `skills-app-alb-{environment}` |
| **Scheme** | Internet-facing |
| **IP Address Type** | IPv4 |
| **Subnets** | Public subnets (both AZs) |
| **Security Group** | ALB Security Group |

**Listeners**:

| Listener | Port | Protocol | Action |
|----------|------|----------|--------|
| HTTP | 80 | HTTP | Redirect to HTTPS (443) |
| HTTPS | 443 | HTTPS | Forward to target group |

**SSL/TLS Certificate**:
- **Option 1 (Release 1)**: Self-signed certificate (for testing)
- **Option 2 (Production)**: ACM certificate (if custom domain configured)

**Implementation**:
```python
from aws_cdk import aws_elasticloadbalancingv2 as elbv2

alb = elbv2.ApplicationLoadBalancer(
    self, "ALB",
    vpc=vpc,
    internet_facing=True,
    load_balancer_name=f"skills-app-alb-{config.environment}",
    security_group=alb_sg,
)

# HTTPS Listener
https_listener = alb.add_listener(
    "HTTPSListener",
    port=443,
    protocol=elbv2.ApplicationProtocol.HTTPS,
    certificates=[certificate],  # ACM or self-signed
)

# HTTP Listener (redirect to HTTPS)
http_listener = alb.add_listener(
    "HTTPListener",
    port=80,
    protocol=elbv2.ApplicationProtocol.HTTP,
    default_action=elbv2.ListenerAction.redirect(
        protocol="HTTPS",
        port="443",
        permanent=True,
    )
)
```

---

### 5.3.5 Target Groups & Health Checks

**Target Group Specifications**:

| Property | Value |
|----------|-------|
| **Name** | `skills-app-backend-{environment}` |
| **Protocol** | HTTP |
| **Port** | 8000 |
| **Target Type** | IP (for Fargate) |
| **VPC** | Application VPC |

**Health Check Configuration**:

| Property | Value |
|----------|-------|
| **Path** | `/api/health` or `/docs` |
| **Protocol** | HTTP |
| **Port** | 8000 |
| **Healthy Threshold** | 2 consecutive successes |
| **Unhealthy Threshold** | 3 consecutive failures |
| **Interval** | 30 seconds |
| **Timeout** | 5 seconds |
| **Success Codes** | 200 |

**Implementation**:
```python
target_group = elbv2.ApplicationTargetGroup(
    self, "BackendTargetGroup",
    vpc=vpc,
    port=8000,
    protocol=elbv2.ApplicationProtocol.HTTP,
    target_type=elbv2.TargetType.IP,
    health_check=elbv2.HealthCheck(
        path="/docs",  # FastAPI docs page as health check
        protocol=elbv2.Protocol.HTTP,
        port="8000",
        healthy_threshold_count=2,
        unhealthy_threshold_count=3,
        interval=cdk.Duration.seconds(30),
        timeout=cdk.Duration.seconds(5),
    ),
    deregistration_delay=cdk.Duration.seconds(30),
)

https_listener.add_target_groups(
    "BackendTarget",
    target_groups=[target_group]
)
```

**ECS Service Configuration**:
```python
service = ecs.FargateService(
    self, "BackendService",
    cluster=cluster,
    task_definition=task_definition,
    desired_count=config.fargate_desired_count,
    capacity_provider_strategies=[
        ecs.CapacityProviderStrategy(
            capacity_provider="FARGATE_SPOT" if config.fargate_use_spot else "FARGATE",
            weight=1,
        )
    ],
    assign_public_ip=False,  # Private subnet
    security_groups=[ecs_sg],
    vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
)

# Attach to target group
service.attach_to_application_target_group(target_group)
```

---

## 5.4 Storage

### 5.4.1 S3 Buckets

**File**: `cdk/constructs/storage.py`

#### Data Bucket

**Bucket Name**: Auto-generated with suffix  
**Naming**: `skills-app-data-{environment}-{random-suffix}`

**Configuration**:

| Property | Value |
|----------|-------|
| **Versioning** | Enabled |
| **Encryption** | S3-managed (SSE-S3) |
| **Public Access** | Blocked |
| **Lifecycle Rules** | None (manual version management) |

**Initial Objects** (deployed via CDK):
- `skills/skills-master.json` (from `data/skills-master.json`)
- `config/skill-levels-mapping.json` (from `data/skill-levels-mapping.json`)
- `config/skill-ratings-mapping.json` (from `data/skill-ratings-mapping.json`)

**Implementation**:
```python
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy

data_bucket = s3.Bucket(
    self, "DataBucket",
    bucket_name=None,  # Auto-generate with suffix
    versioned=True,
    encryption=s3.BucketEncryption.S3_MANAGED,
    block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
    removal_policy=cdk.RemovalPolicy.RETAIN,  # Don't delete on stack delete
)

# Deploy initial data files
s3deploy.BucketDeployment(
    self, "DeployDataFiles",
    sources=[s3deploy.Source.asset("../data")],  # From project root/data
    destination_bucket=data_bucket,
    destination_key_prefix="",
    prune=False,  # Don't delete existing files
)
```

---

#### Frontend Bucket

**Bucket Name**: Auto-generated with suffix  
**Naming**: `skills-app-frontend-{environment}-{random-suffix}`

**Configuration**:

| Property | Value |
|----------|-------|
| **Versioning** | Disabled (controlled by CI/CD) |
| **Encryption** | S3-managed (SSE-S3) |
| **Public Access** | Blocked (accessed via CloudFront OAC) |

**Implementation**:
```python
frontend_bucket = s3.Bucket(
    self, "FrontendBucket",
    bucket_name=None,
    versioned=False,
    encryption=s3.BucketEncryption.S3_MANAGED,
    block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
    removal_policy=cdk.RemovalPolicy.DESTROY,  # Can recreate
)
```

---

#### Vector Bucket

**Bucket Name**: Externally created (not managed by CDK)  
**Reference**: Store bucket name in SSM Parameter or hardcode

**CDK Approach**:
```python
# Vector bucket is created by skill-embeddings.py script
# CDK just references the bucket name
vector_bucket_name = "skills-vectors-1760324372-ap-southeast-2"

# Or retrieve from SSM Parameter
vector_bucket_name = ssm.StringParameter.value_from_lookup(
    self,
    parameter_name=f"/skills-app/{config.environment}/vector-bucket-name"
)
```

**Note**: Vector bucket creation remains manual via existing `skill-embeddings.py` script. CDK deployment instructions should include creating vector bucket first.

---

### 5.4.2 DynamoDB Tables

**File**: `cdk/constructs/storage.py`

#### Users Table

**Table Name**: `skills-app-users-{environment}`

**Implementation**:
```python
from aws_cdk import aws_dynamodb as dynamodb

users_table = dynamodb.Table(
    self, "UsersTable",
    table_name=f"skills-app-users-{config.environment}",
    partition_key=dynamodb.Attribute(
        name="email",
        type=dynamodb.AttributeType.STRING
    ),
    billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,  # On-demand
    encryption=dynamodb.TableEncryption.AWS_MANAGED,
    point_in_time_recovery=True,
    removal_policy=cdk.RemovalPolicy.RETAIN,  # Don't delete user data
)

# Global Secondary Index: SkillIndex
users_table.add_global_secondary_index(
    index_name="SkillIndex",
    partition_key=dynamodb.Attribute(
        name="skillId",
        type=dynamodb.AttributeType.STRING
    ),
    sort_key=dynamodb.Attribute(
        name="email",
        type=dynamodb.AttributeType.STRING
    ),
    projection_type=dynamodb.ProjectionType.ALL,
)
```

**Note**: GSI is sparse (only items with skills are indexed). DynamoDB automatically handles this.

---

#### Embeddings Jobs Table

**Table Name**: `skills-app-embeddings-jobs-{environment}`

**Implementation**:
```python
embeddings_jobs_table = dynamodb.Table(
    self, "EmbeddingsJobsTable",
    table_name=f"skills-app-embeddings-jobs-{config.environment}",
    partition_key=dynamodb.Attribute(
        name="jobId",
        type=dynamodb.AttributeType.STRING
    ),
    billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
    encryption=dynamodb.TableEncryption.AWS_MANAGED,
    time_to_live_attribute="expiresAt",  # TTL for auto-deletion
    removal_policy=cdk.RemovalPolicy.DESTROY,  # Can recreate
)
```

**TTL Configuration**:
- Attribute: `expiresAt` (Unix timestamp)
- Calculation: `startedAt + 30 days`
- Automatic deletion of old job records

---

### 5.4.3 ECR Repositories

**File**: `cdk/constructs/storage.py`

**Repository Specifications**:

| Property | Value |
|----------|-------|
| **Repository Name** | `skills-app-backend-{environment}` |
| **Image Scanning** | On push (basic) |
| **Image Tag Mutability** | Mutable (allow `latest` tag updates) |
| **Lifecycle Policy** | Keep last 10 images |

**Implementation**:
```python
from aws_cdk import aws_ecr as ecr

backend_repository = ecr.Repository(
    self, "BackendRepository",
    repository_name=f"skills-app-backend-{config.environment}",
    image_scan_on_push=True,
    image_tag_mutability=ecr.TagMutability.MUTABLE,
    lifecycle_rules=[
        ecr.LifecycleRule(
            max_image_count=10,  # Keep last 10 images
            description="Keep last 10 images"
        )
    ],
    removal_policy=cdk.RemovalPolicy.DESTROY,
)
```

**Note**: Same repository used for both backend service and embeddings worker (different container commands).

---

## 5.5 CDN & Frontend Hosting

### 5.5.1 CloudFront Distribution

**File**: `cdk/constructs/cdn.py`

**Distribution Specifications**:

| Property | Value |
|----------|-------|
| **Price Class** | PriceClass.PRICE_CLASS_ALL (global distribution) |
| **Default Root Object** | `index.html` |
| **HTTP Version** | HTTP/2 |
| **Enable IPv6** | True |

**Origins**:

1. **Frontend Origin** (S3 bucket via OAC)
2. **Backend Origin** (ALB)

**Implementation**:
```python
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_cloudfront_origins as origins

# Create Origin Access Control for S3
oac = cloudfront.S3OriginAccessControl(
    self, "OAC",
    signing=cloudfront.Signing.SIGV4_NO_OVERRIDE,
)

# Frontend origin (S3)
frontend_origin = origins.S3BucketOrigin.with_origin_access_control(
    frontend_bucket,
    origin_access_control=oac,
)

# Backend origin (ALB)
backend_origin = origins.LoadBalancerV2Origin(
    alb,
    protocol_policy=cloudfront.OriginProtocolPolicy.HTTPS_ONLY,
    http_port=80,
    https_port=443,
)

# CloudFront distribution
distribution = cloudfront.Distribution(
    self, "Distribution",
    default_behavior=cloudfront.BehaviorOptions(
        origin=frontend_origin,
        viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
        cache_policy=cloudfront.CachePolicy.CACHING_OPTIMIZED,
        origin_request_policy=cloudfront.OriginRequestPolicy.CORS_S3_ORIGIN,
    ),
    additional_behaviors={
        "/api/*": cloudfront.BehaviorOptions(
            origin=backend_origin,
            viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.HTTPS_ONLY,
            cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,  # No caching for API
            allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
            origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER,
        )
    },
    default_root_object="index.html",
    error_responses=[
        cloudfront.ErrorResponse(
            http_status=403,
            response_http_status=200,
            response_page_path="/index.html",  # SPA routing
            ttl=cdk.Duration.seconds(0),
        ),
        cloudfront.ErrorResponse(
            http_status=404,
            response_http_status=200,
            response_page_path="/index.html",  # SPA routing
            ttl=cdk.Duration.seconds(0),
        )
    ],
    enable_logging=True,
    price_class=cloudfront.PriceClass.PRICE_CLASS_ALL,
)
```

---

### 5.5.2 Origin Configuration

**Frontend Origin (S3)**:
- **Access**: Origin Access Control (OAC) - modern replacement for OAI
- **Protocol**: HTTPS only
- **Caching**: Optimized (long TTL for static assets)

**Backend Origin (ALB)**:
- **Path Pattern**: `/api/*`
- **Access**: Public ALB (CloudFront-to-ALB over HTTPS)
- **Protocol**: HTTPS only
- **Caching**: Disabled (API responses are dynamic)

---

### 5.5.3 Cache Behaviors

**Default Behavior** (Frontend):

| Setting | Value |
|---------|-------|
| **Path Pattern** | Default (/*) |
| **Origin** | S3 frontend bucket |
| **Viewer Protocol** | Redirect HTTP to HTTPS |
| **Allowed Methods** | GET, HEAD, OPTIONS |
| **Cache Policy** | CachingOptimized |
| **TTL** | Max: 31536000 seconds (1 year) for static assets |

**API Behavior** (`/api/*`):

| Setting | Value |
|---------|-------|
| **Path Pattern** | `/api/*` |
| **Origin** | ALB |
| **Viewer Protocol** | HTTPS only |
| **Allowed Methods** | All (GET, HEAD, OPTIONS, PUT, POST, PATCH, DELETE) |
| **Cache Policy** | CachingDisabled |
| **Origin Request Policy** | AllViewerExceptHostHeader (forward headers, query strings) |

**Custom Response Headers** (for security):
```python
response_headers_policy = cloudfront.ResponseHeadersPolicy(
    self, "SecurityHeaders",
    security_headers_behavior=cloudfront.ResponseSecurityHeadersBehavior(
        strict_transport_security=cloudfront.ResponseHeadersStrictTransportSecurity(
            access_control_max_age=cdk.Duration.seconds(31536000),
            include_subdomains=True,
            override=True,
        ),
        content_type_options=cloudfront.ResponseHeadersContentTypeOptions(
            override=True
        ),
        frame_options=cloudfront.ResponseHeadersFrameOptions(
            frame_option=cloudfront.HeadersFrameOption.DENY,
            override=True,
        ),
        xss_protection=cloudfront.ResponseHeadersXSSProtection(
            protection=True,
            mode_block=True,
            override=True,
        ),
    ),
)

# Apply to default behavior
distribution = cloudfront.Distribution(
    ...
    default_behavior=cloudfront.BehaviorOptions(
        ...
        response_headers_policy=response_headers_policy,
    ),
)
```

---

### 5.5.4 SSL/TLS Certificates

**Option 1: CloudFront Default Certificate** (Release 1)
- Domain: `{random}.cloudfront.net`
- Certificate: Managed by CloudFront
- Cost: Free

**Option 2: Custom Domain with ACM Certificate** (Future)
- Domain: `skills.yourcompany.com`
- Certificate: AWS Certificate Manager (ACM) in `us-east-1` (required for CloudFront)
- Cost: Free (ACM certificates)
- Requires: Route 53 hosted zone + domain validation

**Implementation** (Option 1):
```python
distribution = cloudfront.Distribution(
    ...
    # No certificate specified, uses CloudFront default
)
```

**Implementation** (Option 2, future):
```python
from aws_cdk import aws_certificatemanager as acm

# Certificate must be in us-east-1 for CloudFront
certificate = acm.Certificate.from_certificate_arn(
    self, "Certificate",
    certificate_arn="arn:aws:acm:us-east-1:123456789012:certificate/..."
)

distribution = cloudfront.Distribution(
    ...
    domain_names=["skills.yourcompany.com"],
    certificate=certificate,
)
```

---

## 5.6 Authentication

### 5.6.1 Cognito User Pool

**File**: `cdk/constructs/auth.py`

**User Pool Specifications**:

| Property | Value |
|----------|-------|
| **User Pool Name** | `skills-app-{environment}` |
| **Sign-in Aliases** | Email |
| **Auto-Verified Attributes** | Email |
| **Self Sign-Up** | Disabled (Azure AD only) |
| **MFA** | Optional (not required for Release 1) |
| **Password Policy** | Not used (Azure AD manages passwords) |

**Implementation**:
```python
from aws_cdk import aws_cognito as cognito

user_pool = cognito.UserPool(
    self, "UserPool",
    user_pool_name=f"skills-app-{config.environment}",
    sign_in_aliases=cognito.SignInAliases(email=True),
    self_sign_up_enabled=False,  # Only Azure AD sign-ins
    auto_verify=cognito.AutoVerifiedAttrs(email=True),
    standard_attributes=cognito.StandardAttributes(
        email=cognito.StandardAttribute(required=True, mutable=False),
        given_name=cognito.StandardAttribute(required=False, mutable=True),
        family_name=cognito.StandardAttribute(required=False, mutable=True),
    ),
    password_policy=cognito.PasswordPolicy(
        min_length=12,  # Not used but required by Cognito
        require_lowercase=True,
        require_uppercase=True,
        require_digits=True,
        require_symbols=True,
    ),
    removal_policy=cdk.RemovalPolicy.RETAIN,  # Don't delete user data
)
```

---

### 5.6.2 Azure AD SAML Integration

**SAML Identity Provider Configuration**:

**Note**: This step requires manual configuration in Azure AD and Cognito Console (cannot be fully automated via CDK in Release 1).

**Azure AD Setup** (manual steps):
1. Register application in Azure AD
2. Configure SAML single sign-on
3. Download Federation Metadata XML or get URL
4. Configure attributes:
   - `http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress` → User's email
   - `http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name` → User's name

**Cognito SAML Provider** (CDK):
```python
# SAML provider setup - partial automation
# Full setup requires manual steps in Cognito Console

# Placeholder for SAML provider
# In Release 1, admin must manually configure via Console after CDK deployment
cdk.CfnOutput(
    self, "CognitoSAMLSetupInstructions",
    value=(
        f"Manual setup required:\n"
        f"1. Go to Cognito User Pool: {user_pool.user_pool_id}\n"
        f"2. Add Azure AD as SAML identity provider\n"
        f"3. Use Federation Metadata URL from Azure AD\n"
        f"4. Map attributes: email, name"
    )
)
```

**Future Enhancement**: Use AWS SDK to create SAML provider programmatically.

---

### 5.6.3 App Client Configuration

**App Client Specifications**:

| Property | Value |
|----------|-------|
| **Client Name** | `skills-app-web-client-{environment}` |
| **Generate Secret** | No (public client for SPA) |
| **Auth Flows** | USER_SRP_AUTH |
| **OAuth Flows** | Authorization Code Grant, Implicit Grant |
| **OAuth Scopes** | openid, email, profile |
| **Callback URLs** | CloudFront domain + `/callback`, localhost:3000/callback |
| **Logout URLs** | CloudFront domain, localhost:3000 |

**Implementation**:
```python
user_pool_client = user_pool.add_client(
    "WebClient",
    user_pool_client_name=f"skills-app-web-client-{config.environment}",
    generate_secret=False,  # Public client (SPA)
    auth_flows=cognito.AuthFlow(
        user_srp=True,
    ),
    o_auth=cognito.OAuthSettings(
        flows=cognito.OAuthFlows(
            authorization_code_grant=True,
            implicit_code_grant=True,
        ),
        scopes=[
            cognito.OAuthScope.OPENID,
            cognito.OAuthScope.EMAIL,
            cognito.OAuthScope.PROFILE,
        ],
        callback_urls=[
            f"https://{distribution.domain_name}/callback",  # CloudFront
            "http://localhost:3000/callback",  # Local dev
        ],
        logout_urls=[
            f"https://{distribution.domain_name}",
            "http://localhost:3000",
        ],
    ),
    supported_identity_providers=[
        cognito.UserPoolClientIdentityProvider.custom("AzureAD")  # After SAML setup
    ],
)
```

---

### 5.6.4 User Groups Setup

**Groups to Create**:

1. **users** - Default group for all authenticated users
2. **admins** - Privileged group for skill management and embeddings

**Implementation**:
```python
users_group = cognito.CfnUserPoolGroup(
    self, "UsersGroup",
    user_pool_id=user_pool.user_pool_id,
    group_name="users",
    description="Default group for all authenticated users",
)

admins_group = cognito.CfnUserPoolGroup(
    self, "AdminsGroup",
    user_pool_id=user_pool.user_pool_id,
    group_name="admins",
    description="Administrators with access to skill management and embeddings",
)
```

**Adding Users to Groups** (manual, Release 1):
```bash
# Via AWS CLI
aws cognito-idp admin-add-user-to-group \
  --user-pool-id {user-pool-id} \
  --username {user-email} \
  --group-name admins \
  --profile {aws-profile}
```

**Future Enhancement**: Admin UI to manage group memberships.

---

## 5.7 IAM Roles & Policies

### 5.7.1 ECS Task Execution Role

**Purpose**: Allows ECS to pull Docker images from ECR and write logs to CloudWatch

**Managed Policies**:
- `AmazonECSTaskExecutionRolePolicy` (AWS managed)

**Implementation**:
```python
from aws_cdk import aws_iam as iam

execution_role = iam.Role(
    self, "TaskExecutionRole",
    assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
    managed_policies=[
        iam.ManagedPolicy.from_aws_managed_policy_name(
            "service-role/AmazonECSTaskExecutionRolePolicy"
        )
    ],
)
```

---

### 5.7.2 ECS Task Role (Backend)

**Purpose**: Allows backend container to access AWS services (S3, DynamoDB, Bedrock, etc.)

**Custom Policy**:

```python
task_role = iam.Role(
    self, "BackendTaskRole",
    assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
)

# S3 access (data bucket)
data_bucket.grant_read_write(task_role)

# S3 access (vector bucket - read only)
task_role.add_to_policy(iam.PolicyStatement(
    effect=iam.Effect.ALLOW,
    actions=["s3:GetObject", "s3:ListBucket"],
    resources=[
        f"arn:aws:s3:::{vector_bucket_name}",
        f"arn:aws:s3:::{vector_bucket_name}/*"
    ]
))

# S3 Vector Index access
task_role.add_to_policy(iam.PolicyStatement(
    effect=iam.Effect.ALLOW,
    actions=[
        "s3express:CreateSession",
        "s3:GetObject",
        "s3:PutObject",
        "s3:ListBucket",
        "s3:QueryObject"
    ],
    resources=[
        f"arn:aws:s3:::{vector_bucket_name}",
        f"arn:aws:s3:::{vector_bucket_name}/*"
    ]
))

# DynamoDB access (users table)
users_table.grant_read_write_data(task_role)

# DynamoDB access (embeddings jobs table)
embeddings_jobs_table.grant_read_write_data(task_role)

# Bedrock access (for embeddings generation)
task_role.add_to_policy(iam.PolicyStatement(
    effect=iam.Effect.ALLOW,
    actions=["bedrock:InvokeModel"],
    resources=[f"arn:aws:bedrock:{self.region}::foundation-model/amazon.titan-embed-text-v2:0"]
))

# ECS RunTask access (for triggering embeddings worker)
task_role.add_to_policy(iam.PolicyStatement(
    effect=iam.Effect.ALLOW,
    actions=["ecs:RunTask"],
    resources=[
        embeddings_task_def.task_definition_arn
    ]
))

task_role.add_to_policy(iam.PolicyStatement(
    effect=iam.Effect.ALLOW,
    actions=["iam:PassRole"],
    resources=[
        execution_role.role_arn,
        task_role.role_arn,
    ]
))
```

---

### 5.7.3 ECS Task Role (Embeddings Worker)

**Purpose**: Same as backend task role (same permissions needed)

**Implementation**: Reuse same task role as backend.

---

### 5.7.4 GitHub Actions Role (OIDC)

**Purpose**: Allow GitHub Actions to deploy to AWS without long-lived credentials

**Trust Policy**:

```python
github_actions_role = iam.Role(
    self, "GitHubActionsRole",
    role_name=f"GitHubActionsDeployRole-{config.environment}",
    assumed_by=iam.FederatedPrincipal(
        f"arn:aws:iam::{self.account}:oidc-provider/token.actions.githubusercontent.com",
        conditions={
            "StringLike": {
                "token.actions.githubusercontent.com:sub": f"repo:{github_org}/{github_repo}:*"
            },
            "StringEquals": {
                "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
            }
        },
        assume_role_action="sts:AssumeRoleWithWebIdentity"
    )
)

# Grant permissions for deployment
github_actions_role.add_to_policy(iam.PolicyStatement(
    effect=iam.Effect.ALLOW,
    actions=[
        "ecr:GetAuthorizationToken",
        "ecr:BatchCheckLayerAvailability",
        "ecr:GetDownloadUrlForLayer",
        "ecr:BatchGetImage",
        "ecr:PutImage",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
    ],
    resources=["*"]
))

github_actions_role.add_to_policy(iam.PolicyStatement(
    effect=iam.Effect.ALLOW,
    actions=[
        "ecs:UpdateService",
        "ecs:DescribeServices",
        "ecs:DescribeTaskDefinition",
        "ecs:RegisterTaskDefinition",
    ],
    resources=["*"]
))

github_actions_role.add_to_policy(iam.PolicyStatement(
    effect=iam.Effect.ALLOW,
    actions=[
        "s3:PutObject",
        "s3:GetObject",
        "s3:ListBucket",
        "s3:DeleteObject",
    ],
    resources=[
        frontend_bucket.bucket_arn,
        f"{frontend_bucket.bucket_arn}/*"
    ]
))

github_actions_role.add_to_policy(iam.PolicyStatement(
    effect=iam.Effect.ALLOW,
    actions=[
        "cloudfront:CreateInvalidation",
    ],
    resources=[distribution.distribution_arn]
))
```

**OIDC Provider Setup** (one-time, manual):
```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

---

## 5.8 Environment Configuration

### 5.8.1 CDK Context Variables

**File**: `cdk/cdk.json`

```json
{
  "app": "python3 app.py",
  "context": {
    "@aws-cdk/aws-lambda:recognizeLayerVersion": true,
    "@aws-cdk/core:checkSecretUsage": true,
    "@aws-cdk/core:target-partitions": ["aws", "aws-cn"],
    "@aws-cdk-containers/ecs-service-extensions:enableDefaultLogDriver": true,
    "@aws-cdk/aws-ec2:uniqueImdsv2TemplateName": true,
    "@aws-cdk/aws-ecs:arnFormatIncludesClusterName": true,
    "@aws-cdk/aws-iam:minimizePolicies": true,
    "@aws-cdk/core:validateSnapshotRemovalPolicy": true,
    "@aws-cdk/aws-codepipeline:crossAccountKeyAliasStackSafeResourceName": true,
    "@aws-cdk/aws-s3:createDefaultLoggingPolicy": true,
    "@aws-cdk/aws-sns-subscriptions:restrictSqsDescryption": true,
    "@aws-cdk/aws-apigateway:disableCloudWatchRole": true,
    "@aws-cdk/core:enablePartitionLiterals": true,
    "@aws-cdk/aws-events:eventsTargetQueueSameAccount": true,
    "@aws-cdk/aws-iam:standardizedServicePrincipals": true,
    "@aws-cdk/aws-ecs:disableExplicitDeploymentControllerForCircuitBreaker": true,
    "@aws-cdk/aws-iam:importedRoleStackSafeDefaultPolicyName": true,
    "@aws-cdk/aws-s3:serverAccessLogsUseBucketPolicy": true,
    "@aws-cdk/aws-route53-patters:useCertificate": true,
    "@aws-cdk/customresources:installLatestAwsSdkDefault": false,
    "@aws-cdk/aws-rds:databaseProxyUniqueResourceName": true,
    "@aws-cdk/aws-codedeploy:removeAlarmsFromDeploymentGroup": true,
    "@aws-cdk/aws-apigateway:authorizerChangeDeploymentLogicalId": true,
    "@aws-cdk/aws-ec2:launchTemplateDefaultUserData": true,
    "@aws-cdk/aws-secretsmanager:useAttachedSecretResourcePolicyForSecretTargetAttachments": true,
    "@aws-cdk/aws-redshift:columnId": true,
    "@aws-cdk/aws-stepfunctions-tasks:enableEmrServicePolicyV2": true,
    "@aws-cdk/aws-ec2:restrictDefaultSecurityGroup": true,
    "@aws-cdk/aws-apigateway:requestValidatorUniqueId": true,
    "@aws-cdk/aws-kms:aliasNameRef": true,
    "@aws-cdk/aws-autoscaling:generateLaunchTemplateInsteadOfLaunchConfig": true,
    "@aws-cdk/core:includePrefixInUniqueNameGeneration": true,
    "@aws-cdk/aws-efs:denyAnonymousAccess": true,
    "@aws-cdk/aws-opensearchservice:enableOpensearchMultiAzWithStandby": true,
    "@aws-cdk/aws-lambda-nodejs:useLatestRuntimeVersion": true,
    "@aws-cdk/aws-efs:mountTargetOrderInsensitiveLogicalId": true,
    "@aws-cdk/aws-rds:auroraClusterChangeScopeOfInstanceParameterGroupWithEachParameters": true,
    "@aws-cdk/aws-appsync:useArnForSourceApiAssociationIdentifier": true,
    "@aws-cdk/aws-rds:preventRenderingDeprecatedCredentials": true,
    "@aws-cdk/aws-codepipeline-actions:useNewDefaultBranchForCodeCommitSource": true,
    "@aws-cdk/aws-cloudwatch-actions:changeLambdaPermissionLogicalIdForLambdaAction": true,
    "@aws-cdk/aws-codepipeline:crossAccountKeysDefaultValueToFalse": true,
    "@aws-cdk/aws-codepipeline:defaultPipelineTypeToV2": true,
    "@aws-cdk/aws-kms:reduceCrossAccountRegionPolicyScope": true,
    "@aws-cdk/aws-eks:nodegroupNameAttribute": true,
    "@aws-cdk/aws-ec2:ebsDefaultGp3Volume": true,
    "@aws-cdk/aws-ecs:removeDefaultDeploymentAlarm": true,
    "@aws-cdk/custom-resources:logApiResponseDataPropertyTrueDefault": false,
    "@aws-cdk/aws-stepfunctions-tasks:ecsReduceRunTaskPermissions": true
  }
}
```

---

### 5.8.2 Environment-Specific Parameters

Differences between environments (captured in `StackConfig`):

| Parameter | dev | tst | prd |
|-----------|-----|-----|-----|
| **Fargate CPU** | 256 | 256 | 256 |
| **Fargate Memory** | 512 MB | 512 MB | 512 MB |
| **Fargate Task Count** | 1 | 1 | 1 |
| **Fargate Spot** | Yes | Yes | No |
| **Log Retention** | 7 days | 14 days | 30 days |
| **Custom Domain** | None | None | None (Release 1) |

---

### 5.8.3 Secrets Management

**Approach**: No secrets in CDK code or environment variables

**Secrets to Manage**:
- None for Release 1 (all authentication via IAM roles)

**Future Secrets** (if needed):
- Store in AWS Secrets Manager
- Reference in ECS task definition
- Inject at runtime

**Example** (future use):
```python
from aws_cdk import aws_secretsmanager as secretsmanager

secret = secretsmanager.Secret(
    self, "ApiKey",
    secret_name=f"skills-app-{config.environment}-api-key"
)

container.add_secret(
    "API_KEY",
    ecs.Secret.from_secrets_manager(secret)
)
```

---

[← Back to API Specification](./04-api-specification.md) | [Next: Backend Application Implementation →](./06-backend-application-implementation.md)
