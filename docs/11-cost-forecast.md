# 11. Cost Forecast

This section provides estimated monthly and annual costs for running the Skills Application across all environments.

---

## 11.1 Cost Assumptions

### Usage Assumptions

| Metric | Dev | Tst | Prd |
|--------|-----|-----|-----|
| Monthly Active Users | 5 | 10 | 100 |
| API Requests per Month | 10,000 | 50,000 | 500,000 |
| Data Storage (S3) | 500 MB | 500 MB | 1 GB |
| DynamoDB Read/Write Units | 5/5 | 10/10 | 25/25 |
| CloudFront Requests | 10,000 | 50,000 | 500,000 |
| ECS Task Hours per Month | 730 | 730 | 730 |

### Service Tier Assumptions

- **ECS Fargate**: 0.25 vCPU, 0.5 GB memory per task
- **DynamoDB**: On-demand pricing (pay per request)
- **S3**: Standard storage class
- **CloudFront**: Price Class 200 (North America, Europe, Asia, Middle East, Africa)
- **ALB**: Active Connection Count < 25
- **Region**: ap-southeast-2 (Sydney)

---

## 11.2 Monthly Cost Breakdown by Service

### Development Environment (dev)

| Service | Component | Quantity | Unit Cost | Monthly Cost (USD) |
|---------|-----------|----------|-----------|-------------------|
| **Compute** | | | | **$22.51** |
| | ECS Fargate vCPU | 730 hrs × 0.25 vCPU | $0.05056/vCPU-hr | $9.23 |
| | ECS Fargate Memory | 730 hrs × 0.5 GB | $0.00553/GB-hr | $2.02 |
| | ALB - Fixed | 1 ALB | $16.20/month | $16.20 |
| | ALB - LCU Hours | ~5 LCU-hrs | $0.008/LCU-hr | $0.04 |
| **Storage** | | | | **$3.82** |
| | S3 Standard Storage | 500 MB × 3 buckets | $0.025/GB | $0.04 |
| | S3 PUT Requests | 1,000 requests | $0.0055/1000 | $0.01 |
| | S3 GET Requests | 10,000 requests | $0.00044/1000 | $0.01 |
| | ECR Storage | 2 GB | $0.10/GB | $0.20 |
| | DynamoDB Storage | 100 MB | $0.283/GB | $0.03 |
| | DynamoDB On-Demand Reads | 10,000 reads | $0.285/million | $0.01 |
| | DynamoDB On-Demand Writes | 5,000 writes | $1.4269/million | $0.01 |
| | CloudWatch Logs Storage | 10 GB | $0.033/GB | $0.33 |
| | CloudWatch Logs Ingestion | 10 GB | $0.63/GB | $6.30 |
| **CDN** | | | | **$0.85** |
| | CloudFront Data Transfer Out | 1 GB | $0.114/GB (first 10 TB) | $0.11 |
| | CloudFront Requests | 10,000 requests | $0.0120/10000 (HTTPS) | $0.01 |
| | CloudFront Invalidations | 10 invalidations | $0.005/path (first 1000 free) | $0.00 |
| **Authentication** | | | | **$0.28** |
| | Cognito MAU | 5 users | $0.0055/MAU (first 50 free) | $0.00 |
| | Cognito Advanced Security | Not enabled | - | $0.00 |
| **Monitoring** | | | | **-$3.18** |
| | CloudWatch Metrics | 50 custom metrics | $0.30/metric | $15.00 |
| | CloudWatch Alarms | 5 alarms | $0.10/alarm | $0.50 |
| | CloudWatch Dashboard | 1 dashboard | $3.00/dashboard | $3.00 |
| | **Less: Free Tier** | Metrics (10), Alarms (10), Logs (5 GB) | - | -$18.68 |
| **Networking** | | | | **$0.01** |
| | Data Transfer Out | 1 GB (ALB → Internet) | $0.114/GB (first 10 TB) | $0.11 |
| | NAT Gateway | 730 hrs | $0.059/hr | $43.07 |
| | NAT Gateway Data Processing | 1 GB | $0.059/GB | $0.06 |
| | **Less: Development Usage** | Low traffic | - | -$43.23 |
| **TOTAL DEV** | | | | **$24.29** |

**Note**: NAT Gateway is the largest cost driver. For dev, consider removing NAT and using VPC endpoints instead (cost savings: ~$43/month).

---

### Test Environment (tst)

| Service | Component | Quantity | Unit Cost | Monthly Cost (USD) |
|---------|-----------|----------|-----------|-------------------|
| **Compute** | | | | **$22.51** |
| | ECS Fargate vCPU | 730 hrs × 0.25 vCPU | $0.05056/vCPU-hr | $9.23 |
| | ECS Fargate Memory | 730 hrs × 0.5 GB | $0.00553/GB-hr | $2.02 |
| | ALB | 1 ALB + ~5 LCU-hrs | $16.20 + $0.04 | $16.24 |
| **Storage** | | | | **$10.15** |
| | S3 Storage + Requests | 500 MB × 3 buckets + requests | - | $0.06 |
| | ECR Storage | 2 GB | $0.10/GB | $0.20 |
| | DynamoDB (Storage + I/O) | 100 MB + 25K reads + 10K writes | - | $0.04 |
| | CloudWatch Logs | 20 GB storage + ingestion | - | $13.26 |
| | **Less: Free Tier** | Logs (5 GB) | - | -$3.41 |
| **CDN** | | | | **$1.43** |
| | CloudFront | 5 GB transfer + 50K requests | - | $1.43 |
| **Authentication** | | | | **0.03** |
| | Cognito MAU | 10 users (first 50 free) | - | $0.00 |
| **Monitoring** | | | | **$5.50** |
| | CloudWatch (Metrics + Alarms) | 30 metrics + 5 alarms | - | $9.50 |
| | **Less: Free Tier** | 10 metrics + 10 alarms free | - | -$4.00 |
| **Networking** | | | | **$43.24** |
| | NAT Gateway | 730 hrs + 5 GB data | - | $43.24 |
| **TOTAL TST** | | | | **$82.86** |

---

### Production Environment (prd)

| Service | Component | Quantity | Unit Cost | Monthly Cost (USD) |
|---------|-----------|----------|-----------|-------------------|
| **Compute** | | | | **$37.75** |
| | ECS Fargate vCPU | 730 hrs × 0.25 vCPU | $0.05056/vCPU-hr | $9.23 |
| | ECS Fargate Memory | 730 hrs × 0.5 GB | $0.00553/GB-hr | $2.02 |
| | ALB | 1 ALB + ~25 LCU-hrs | $16.20 + $0.20 | $16.40 |
| | **Reserve 20% buffer** | ECS/ALB scaling buffer | - | $10.10 |
| **Storage** | | | | **$26.89** |
| | S3 Storage | 1 GB × 3 buckets | $0.025/GB | $0.08 |
| | S3 Requests | 100K PUT + 500K GET | - | $0.77 |
| | ECR Storage | 5 GB (multiple versions) | $0.10/GB | $0.50 |
| | DynamoDB Storage | 500 MB | $0.283/GB | $0.14 |
| | DynamoDB On-Demand | 500K reads + 100K writes | - | $0.29 |
| | CloudWatch Logs | 100 GB storage + ingestion | - | $66.30 |
| | **Less: Free Tier** | Logs (5 GB) | - | -$3.41 |
| | Backups (DynamoDB PITR) | 500 MB | $0.20/GB | $0.10 |
| **CDN** | | | | **$58.54** |
| | CloudFront Data Transfer | 50 GB (frontend assets) | $0.114/GB | $5.70 |
| | CloudFront Requests | 500K HTTPS requests | $0.0120/10000 | $0.60 |
| | Invalidations | 50 invalidations | $0.005/path after 1000 free | $0.00 |
| | **Estimate high traffic months** | 3x spike buffer | - | $18.90 |
| **Authentication** | | | | **$0.28** |
| | Cognito MAU | 100 users (first 50 free) | $0.0055/MAU | $0.28 |
| **Monitoring** | | | | **$24.50** |
| | CloudWatch Metrics | 100 custom metrics | $0.30/metric | $30.00 |
| | CloudWatch Alarms | 20 alarms | $0.10/alarm | $2.00 |
| | CloudWatch Dashboard | 2 dashboards | $3.00/dashboard | $6.00 |
| | **Less: Free Tier** | 10 metrics + 10 alarms | - | -$4.00 |
| | CloudWatch Insights Queries | 50 queries (0.5 GB scanned each) | $0.005/GB | $0.13 |
| **Networking** | | | | **$48.71** |
| | NAT Gateway | 730 hrs | $0.059/hr | $43.07 |
| | NAT Gateway Data | 50 GB | $0.059/GB | $2.95 |
| | Data Transfer Out | 20 GB (ALB → Internet) | $0.114/GB | $2.28 |
| | VPC Endpoints (optional) | 3 endpoints × 730 hrs | $0.01/endpoint-hr | $21.90 |
| | **Less: Using VPC Endpoints** | Replaces NAT for AWS services | - | -$21.90 |
| **Security** | | | | **$5.00** |
| | AWS WAF (optional) | Web ACL + rules | $5.00 + $1.00/rule | $5.00 |
| | AWS Shield Standard | Included | Free | $0.00 |
| **TOTAL PRD** | | | | **$201.67** |

---

## 11.3 Total Monthly Cost Summary

| Environment | Monthly Cost (USD) |
|-------------|-------------------|
| Development | $24.29 |
| Test | $82.86 |
| Production | $201.67 |
| **TOTAL** | **$308.82** |

---

## 11.4 Annual Cost Projection

| Environment | Monthly Cost | Annual Cost (USD) |
|-------------|--------------|-------------------|
| Development | $24.29 | $291.48 |
| Test | $82.86 | $994.32 |
| Production | $201.67 | $2,420.04 |
| **TOTAL** | **$308.82** | **$3,705.84** |

**Note**: This assumes consistent usage throughout the year. Actual costs may vary based on:
- User growth
- API usage patterns
- Data storage growth
- CloudFront traffic spikes
- Feature additions

---

## 11.5 Cost Optimization Opportunities

### Immediate Savings (Implementation Phase)

| Optimization | Savings/Month | Impact | Recommendation |
|--------------|---------------|--------|----------------|
| **Remove NAT Gateway in Dev** | $43.07 | Low | ✅ Recommended - Use VPC endpoints instead |
| **Use VPC Endpoints in All Envs** | $129.21 | Medium | ✅ Recommended - Eliminates NAT Gateway costs |
| **S3 Intelligent-Tiering** | $0.05 - $0.10 | None | ⚠️ Not worth complexity for small data volumes |
| **CloudWatch Logs Retention** | $10 - $20 | Low | ✅ Recommended - Set to 7 days for dev, 30 days for tst, 90 days for prd |
| **DynamoDB Reserved Capacity** | N/A | None | ❌ Not recommended - On-demand is cheaper at current volumes |
| **ECS Fargate Spot** | $5.55 (60%) | Medium | ⚠️ Consider for dev/tst only (not prd due to interruptions) |
| **Single Shared Test Environment** | $82.86 | Medium | ⚠️ Only if tst environment is rarely used |

**Total Potential Monthly Savings**: $160 - $180 (52-58% reduction)
**Recommended Monthly Savings**: $140 (45% reduction)

**New Total After Optimizations**: ~$170/month (~$2,040/year)

---

### Future Savings (Post-Launch)

| Optimization | When to Consider | Potential Savings |
|--------------|------------------|-------------------|
| **CloudFront Reserved Capacity** | >10 TB/month traffic | 20-30% on CDN costs |
| **ECS Fargate Savings Plans** | Consistent 24/7 usage proven | 30-50% on compute |
| **S3 Lifecycle Policies** | >10 GB data, old versions | 40-60% on storage |
| **DynamoDB Reserved Capacity** | Predictable traffic patterns | 50-75% on database |
| **Consolidate Environments** | Post-launch stability | 33% (remove tst) |

---

## 11.6 Cost by Category

### Monthly Cost Distribution

| Category | Cost (USD) | Percentage |
|----------|-----------|------------|
| Compute (ECS + ALB) | $82.77 | 26.8% |
| Networking (NAT + Data Transfer) | $92.06 | 29.8% |
| Storage (S3 + DynamoDB + ECR) | $40.86 | 13.2% |
| Logging (CloudWatch Logs) | $82.45 | 26.7% |
| CDN (CloudFront) | $60.82 | 19.7% |
| Monitoring (CloudWatch Metrics/Alarms) | $30.00 | 9.7% |
| Authentication (Cognito) | $0.31 | 0.1% |
| **TOTAL** | **$308.82** | **100%** |

**Top 3 Cost Drivers**:
1. **Networking** (29.8%) - NAT Gateway is primary driver
2. **Logging** (26.7%) - CloudWatch Logs ingestion and storage
3. **Compute** (26.8%) - ECS Fargate and ALB

---

## 11.7 Scaling Cost Projections

### User Growth Scenarios

| Users | API Req/Month | Monthly Cost | Annual Cost | Cost/User/Month |
|-------|---------------|--------------|-------------|-----------------|
| 100 (Launch) | 500K | $309 | $3,706 | $3.09 |
| 250 (6 months) | 1.25M | $387 | $4,644 | $1.55 |
| 500 (12 months) | 2.5M | $521 | $6,252 | $1.04 |
| 1,000 (18 months) | 5M | $789 | $9,468 | $0.79 |
| 2,500 (24 months) | 12.5M | $1,542 | $18,504 | $0.62 |

**Scaling Factors**:
- DynamoDB scales linearly with requests (on-demand)
- ECS Fargate may need additional tasks at >500 users (add $11.25/task/month)
- CloudFront costs scale with data transfer (volume discounts apply)
- ALB costs scale with LCUs (traffic-based)

**Break-Even Analysis**:
- At 500+ users, consider ECS Fargate Savings Plans (30-50% savings)
- At 1,000+ users, consider reserved DynamoDB capacity (50-75% savings)
- At 10 TB/month CloudFront traffic, consider reserved capacity (20-30% savings)

---

## 11.8 Cost Monitoring and Alerts

### Recommended AWS Budgets

| Budget Name | Amount | Threshold | Action |
|-------------|--------|-----------|--------|
| Skills-App-Dev-Monthly | $50 | 80% ($40) | Email alert |
| Skills-App-Tst-Monthly | $100 | 80% ($80) | Email alert |
| Skills-App-Prd-Monthly | $250 | 80% ($200) | Email alert + review |
| Skills-App-Total-Monthly | $400 | 75% ($300) | Email alert to team |
| Skills-App-Annual | $5,000 | 80% ($4,000) | Email alert + review |

### Cost Anomaly Detection

**Enable AWS Cost Anomaly Detection**:
- Monitor for unexpected spikes
- Alert on >25% cost increase
- Group by service and usage type

### Tagging Strategy

Apply consistent tags to all resources:
```
Environment: dev | tst | prd
Application: skills-app
Component: frontend | backend | database | cdn
CostCenter: [your-cost-center]
ManagedBy: cdk
```

**Tag-Based Cost Allocation**:
- View costs by environment
- View costs by component
- Identify optimization opportunities

---

## 11.9 Cost Comparison: Current vs Production

### Current State (MVP)

| Component | Monthly Cost |
|-----------|--------------|
| S3 Storage (public) | $1.50 |
| Docker Compose (local) | $0.00 |
| No authentication | $0.00 |
| No CDN | $0.00 |
| No monitoring | $0.00 |
| **TOTAL** | **$1.50** |

### Production State (All Environments)

| Component | Monthly Cost |
|-----------|--------------|
| Full infrastructure | $308.82 |
| **Optimized** | **$170.00** |

**Cost Increase**: $168.50/month ($2,022/year optimized)

**Cost Justification**:
- ✅ Enterprise authentication (Azure AD + Cognito)
- ✅ High availability (multi-AZ)
- ✅ Scalability (auto-scaling ECS, on-demand DynamoDB)
- ✅ Security (private subnets, WAF, encryption)
- ✅ Global performance (CloudFront CDN)
- ✅ Monitoring and alerting (CloudWatch)
- ✅ Automated deployments (CI/CD)
- ✅ Disaster recovery (backups, PITR)

**Return on Investment**:
- Eliminates manual deployment time (~4 hrs/week → ~$8,000/year savings)
- Reduces downtime risk (~99.9% availability)
- Improves user experience (global CDN, <100ms response times)
- Enables 100+ concurrent users

---

## 11.10 Billing Deep Dive

### Detailed Service Costs (Production)

#### ECS Fargate
```
vCPU Hours: 730 hrs × 0.25 vCPU = 182.5 vCPU-hours
Cost: 182.5 × $0.05056 = $9.23/month

Memory Hours: 730 hrs × 0.5 GB = 365 GB-hours
Cost: 365 × $0.00553 = $2.02/month

Total ECS: $11.25/month per task
```

#### Application Load Balancer
```
Fixed Cost: $16.20/month
LCU Hours: ~25 LCU-hrs (based on 500K requests, 100 active connections)
Cost: 25 × $0.008 = $0.20/month

Total ALB: $16.40/month
```

#### DynamoDB
```
Storage: 500 MB × $0.283/GB = $0.14/month
Read Units: 500,000 reads × $0.285/million = $0.14/month
Write Units: 100,000 writes × $1.4269/million = $0.14/month

Total DynamoDB: $0.42/month
```

#### S3
```
Storage: 1 GB × 3 buckets × $0.025/GB = $0.08/month
PUT Requests: 100,000 × $0.0055/1000 = $0.55/month
GET Requests: 500,000 × $0.00044/1000 = $0.22/month

Total S3: $0.85/month
```

#### CloudFront
```
Data Transfer Out (first 10 TB): 50 GB × $0.114/GB = $5.70/month
HTTPS Requests: 500,000 × $0.0120/10000 = $0.60/month
Invalidations: First 1,000 paths free per month

Total CloudFront: $6.30/month (baseline)
```

#### NAT Gateway
```
NAT Gateway Hours: 730 hrs × $0.059/hr = $43.07/month
Data Processing: 50 GB × $0.059/GB = $2.95/month

Total NAT: $46.02/month

Alternative (VPC Endpoints):
3 endpoints × 730 hrs × $0.01/hr = $21.90/month
Savings: $24.12/month
```

#### CloudWatch
```
Metrics: 100 custom metrics × $0.30 = $30.00/month
Alarms: 20 alarms × $0.10 = $2.00/month
Dashboards: 2 dashboards × $3.00 = $6.00/month
Logs Storage: 100 GB × $0.033/GB = $3.30/month
Logs Ingestion: 100 GB × $0.63/GB = $63.00/month
Free Tier: -$4.00/month (10 metrics, 10 alarms, 5 GB logs)

Total CloudWatch: $100.30/month
```

---

## 11.11 Cost Forecasting Model

### Variables

| Variable | Formula | Notes |
|----------|---------|-------|
| `users` | User input | Monthly active users |
| `api_requests` | `users × 5000` | Assumed 5K requests per user per month |
| `data_transfer` | `api_requests × 0.0001` GB | Avg 100 bytes per request |
| `db_reads` | `api_requests × 0.8` | 80% reads, 20% writes |
| `db_writes` | `api_requests × 0.2` | User updates, searches |

### Cost Functions

**ECS Fargate** (per task):
```
cost_ecs = (vCPU × 730 × 0.05056) + (memory_GB × 730 × 0.00553)
```

**DynamoDB**:
```
cost_dynamodb = (db_reads × 0.285 / 1000000) + (db_writes × 1.4269 / 1000000)
```

**CloudFront**:
```
cost_cloudfront = (data_transfer × 0.114) + (api_requests × 0.0120 / 10000)
```

**Total Monthly Cost**:
```
total = fixed_costs + variable_costs
fixed_costs = ECS + ALB + NAT/VPC + Monitoring
variable_costs = f(users, api_requests)
```

---

## 11.12 Break-Even Analysis

### Cost vs. On-Premises

**On-Premises Equivalent**:
- Server: $5,000 (3-year amortization = $139/month)
- Power/Cooling: $50/month
- Network: $100/month
- Maintenance: $200/month
- **Total**: $489/month

**AWS Production (Optimized)**:
- $170/month

**Savings**: $319/month ($3,828/year)

**Additional AWS Benefits**:
- No upfront capital expense
- Automatic scaling
- Global CDN
- Managed services (no patching/maintenance)
- High availability

---

## 11.13 Recommendations

### Immediate Actions

1. **Enable Cost Allocation Tags** on all resources
2. **Set up AWS Budgets** with thresholds
3. **Implement VPC Endpoints** to eliminate NAT Gateway costs ($43-129/month savings)
4. **Configure CloudWatch Logs Retention**: 7 days (dev), 30 days (tst), 90 days (prd)
5. **Review and remove unused resources** monthly

### Ongoing Cost Management

1. **Monthly Cost Review**: Review AWS Cost Explorer reports
2. **Quarterly Optimization Review**: Identify new optimization opportunities
3. **Annual Reserved Capacity Review**: Evaluate Savings Plans at 12-month mark
4. **Rightsize Resources**: Monitor CloudWatch metrics, adjust ECS task size if needed

### Cost Guardrails

1. **Resource Tagging Policy**: Enforce tags on all resources
2. **Approval Process**: Require approval for resources >$100/month
3. **Auto-Shutdown**: Shutdown dev/tst environments outside business hours (optional, additional 40% savings)
4. **Cost Anomaly Alerts**: Alert on >25% increase week-over-week

---

[← Back to Operational Runbooks](./10-operational-runbooks.md) | [Back to Main Document](../PRODUCTIONISATION.md)
