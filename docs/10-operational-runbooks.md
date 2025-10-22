# 10. Operational Runbooks

This section provides step-by-step procedures for common operational tasks.

---

## 10.1 Add Admin User to Cognito

### Purpose
Grant admin privileges to a user by adding them to the `admins` group in Cognito.

### Prerequisites
- AWS CLI configured with appropriate credentials
- User Pool ID for target environment
- User email address

### Procedure

#### Step 1: Verify User Exists

```bash
aws cognito-idp admin-get-user \
  --user-pool-id ap-southeast-2_XXXXXXXXX \
  --username user@example.com
```

**Expected Output**: User details including attributes

**If User Doesn't Exist**: Create user first (see Section 10.2)

---

#### Step 2: Add User to Admins Group

```bash
aws cognito-idp admin-add-user-to-group \
  --user-pool-id ap-southeast-2_XXXXXXXXX \
  --username user@example.com \
  --group-name admins
```

**Expected Output**: No output (success)

---

#### Step 3: Verify Group Membership

```bash
aws cognito-idp admin-list-groups-for-user \
  --user-pool-id ap-southeast-2_XXXXXXXXX \
  --username user@example.com
```

**Expected Output**:
```json
{
  "Groups": [
    {
      "GroupName": "users",
      "Description": "Default group for all authenticated users"
    },
    {
      "GroupName": "admins",
      "Description": "Administrators"
    }
  ]
}
```

---

#### Step 4: Test Admin Access

1. Have user log in to application
2. Verify Admin Dashboard link appears in navigation
3. Verify user can access `/admin` route
4. Verify admin API endpoints accessible

---

### Validation

- [ ] User added to `admins` group
- [ ] Group membership verified via CLI
- [ ] User can access admin features in application

---

### Troubleshooting

**Issue**: User not found
- **Cause**: User email incorrect or user doesn't exist
- **Solution**: Verify email spelling, create user if needed

**Issue**: Group doesn't exist
- **Cause**: Cognito groups not created
- **Solution**: Create `admins` group:
  ```bash
  aws cognito-idp create-group \
    --user-pool-id ap-southeast-2_XXXXXXXXX \
    --group-name admins \
    --description "Administrators"
  ```

**Issue**: User still can't access admin features after being added to group
- **Cause**: JWT token cached, needs refresh
- **Solution**: Have user log out and log back in

---

## 10.2 Update Skills Master Manually

### Purpose
Update the skills master data file to add, modify, or remove skills.

### Prerequisites
- Skills master JSON file (`skills-master.json`)
- S3 bucket name for target environment
- AWS CLI or AWS Console access

### Procedure

#### Step 1: Download Current Skills Master

```bash
aws s3 cp s3://skills-app-data-dev-abc123/skills/skills-master.json ./skills-master-backup.json
```

**Purpose**: Create backup before making changes

---

#### Step 2: Edit Skills Master Locally

Open `skills-master.json` in text editor and make changes.

**Validate JSON Syntax**:
```bash
python -c "import json; json.load(open('skills-master.json'))"
```

**Expected Output**: No output (success)

**Example Changes**:
- Add new skill:
  ```json
  {
    "id": "skill-new-framework",
    "name": "New Framework",
    "category": "Programming Languages",
    "subcategory": "JavaScript",
    "description": "Description of new framework"
  }
  ```
- Update existing skill: Modify properties
- Remove skill: Delete JSON object (ensure no users have this skill)

---

#### Step 3: Upload Updated Skills Master

```bash
aws s3 cp skills-master.json s3://skills-app-data-dev-abc123/skills/skills-master.json
```

**Expected Output**:
```
upload: ./skills-master.json to s3://skills-app-data-dev-abc123/skills/skills-master.json
```

---

#### Step 4: Verify Upload

```bash
aws s3 ls s3://skills-app-data-dev-abc123/skills/ --recursive
```

**Expected Output**: New version timestamp

---

#### Step 5: Refresh Backend Cache

**Option A - Wait for automatic refresh** (5 minutes)

**Option B - Force refresh via API**:
```bash
curl -X POST https://ALB_DNS/api/admin/cache/refresh \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**Expected Response**:
```json
{
  "message": "Cache refreshed successfully",
  "skills_count": 150
}
```

---

#### Step 6: Verify Changes in Application

1. Open Skills Selector page
2. Search for new/modified skill
3. Verify changes appear

---

### Validation

- [ ] Skills master uploaded to S3
- [ ] Backend cache refreshed
- [ ] Changes visible in application

---

### Troubleshooting

**Issue**: JSON syntax error
- **Cause**: Invalid JSON format
- **Solution**: Use JSON validator, check for missing commas, brackets

**Issue**: Upload fails
- **Cause**: Insufficient S3 permissions
- **Solution**: Verify IAM role has `s3:PutObject` permission

**Issue**: Changes not appearing in app
- **Cause**: Cache not refreshed
- **Solution**: Force refresh via admin API or wait 5 minutes

**Issue**: Search not finding new skills
- **Cause**: Embeddings not regenerated
- **Solution**: Trigger embeddings regeneration (see Section 10.3)

---

## 10.3 Regenerate Embeddings

### Purpose
Regenerate vector embeddings for skill search after updating skills master.

### Prerequisites
- Admin access to application
- Skills master updated (if applicable)
- Network access to application

### Procedure

#### Step 1: Access Admin Dashboard

1. Log in to application as admin
2. Navigate to Admin Dashboard
3. Click "Embeddings" tab

---

#### Step 2: Check Current Job Status

Review the "Embeddings Job Status" panel:
- Last job ID
- Status (pending, running, completed, failed)
- Last updated timestamp

**If job is running**: Wait for completion before triggering new job

---

#### Step 3: Trigger Embeddings Regeneration

Click "Regenerate Embeddings" button

**Expected Response**: 
- "Job triggered successfully"
- New job ID displayed
- Status changes to "pending" then "running"

**API Equivalent**:
```bash
curl -X POST https://ALB_DNS/api/admin/embeddings/trigger \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**Response**:
```json
{
  "jobId": "emb-job-20240115-abc123",
  "status": "pending",
  "message": "Embeddings regeneration job started"
}
```

---

#### Step 4: Monitor Job Progress

The dashboard auto-refreshes every 10 seconds.

**Status Transitions**:
1. `pending` → Job created, waiting to start
2. `running` → Embeddings being generated
3. `completed` → Success
4. `failed` → Error occurred

**Estimated Duration**: 2-5 minutes (depends on number of skills)

**CLI Monitoring**:
```bash
# Poll job status
while true; do
  curl https://ALB_DNS/api/admin/embeddings/jobs/JOB_ID \
    -H "Authorization: Bearer $ADMIN_TOKEN" | jq '.status'
  sleep 5
done
```

---

#### Step 5: Verify Completion

**Success Indicators**:
- Status shows "completed"
- "Last Updated" timestamp is current
- No error message

**Verify Embeddings File in S3**:
```bash
aws s3 ls s3://skills-vectors-1760324372-ap-southeast-2/ --recursive
```

**Expected Output**: New `skill-embeddings.jsonl` file with recent timestamp

---

#### Step 6: Test Search Functionality

1. Navigate to Search page
2. Search for a skill
3. Verify results returned
4. Verify new skills appear in search results

---

### Validation

- [ ] Job triggered successfully
- [ ] Job completed without errors
- [ ] Embeddings file updated in S3
- [ ] Search functionality works

---

### Troubleshooting

**Issue**: "Regenerate Embeddings" button disabled
- **Cause**: Another job is running
- **Solution**: Wait for current job to complete or contact admin to cancel

**Issue**: Job fails with error
- **Cause**: Various (check CloudWatch logs)
- **Common Solutions**:
  - Verify skills master is valid JSON
  - Check ECS task has sufficient memory
  - Verify S3 bucket permissions
  - Check CloudWatch logs for detailed error

**To View CloudWatch Logs**:
```bash
aws logs tail /ecs/skills-app-embeddings-worker-dev --follow
```

**Issue**: Job stuck in "running" status
- **Cause**: Worker crashed or timeout
- **Solution**: 
  1. Check ECS task status
  2. Manually update job status in DynamoDB if needed
  3. Trigger new job

**To Manually Update Job Status**:
```bash
aws dynamodb update-item \
  --table-name skills-app-embeddings-jobs-dev \
  --key '{"jobId":{"S":"JOB_ID"}}' \
  --update-expression "SET #status = :failed" \
  --expression-attribute-names '{"#status":"status"}' \
  --expression-attribute-values '{":failed":{"S":"failed"}}'
```

---

## 10.4 View Application Logs

### Purpose
View application logs for debugging and monitoring.

### Prerequisites
- AWS CLI configured
- CloudWatch Logs access
- Log group name for target environment

### Procedure

#### Step 1: List Available Log Groups

```bash
aws logs describe-log-groups --log-group-name-prefix /ecs/skills-app
```

**Expected Output**:
```json
{
  "logGroups": [
    {
      "logGroupName": "/ecs/skills-app-backend-dev",
      "creationTime": 1705334400000
    },
    {
      "logGroupName": "/ecs/skills-app-backend-tst",
      "creationTime": 1705334400000
    },
    {
      "logGroupName": "/ecs/skills-app-backend-prd",
      "creationTime": 1705334400000
    }
  ]
}
```

---

#### Step 2: Tail Live Logs

**For Development**:
```bash
aws logs tail /ecs/skills-app-backend-dev --follow
```

**For Production**:
```bash
aws logs tail /ecs/skills-app-backend-prd --follow
```

**With Filtering**:
```bash
# Only errors
aws logs tail /ecs/skills-app-backend-dev --follow --filter-pattern "ERROR"

# Specific user
aws logs tail /ecs/skills-app-backend-dev --follow --filter-pattern "user@example.com"

# Specific endpoint
aws logs tail /ecs/skills-app-backend-dev --follow --filter-pattern "/api/search"
```

---

#### Step 3: Query Historical Logs

**Last 1 Hour**:
```bash
aws logs tail /ecs/skills-app-backend-dev --since 1h
```

**Specific Time Range**:
```bash
aws logs tail /ecs/skills-app-backend-dev \
  --since "2024-01-15T10:00:00" \
  --until "2024-01-15T11:00:00"
```

**With Pattern Matching**:
```bash
# All 500 errors in last 24 hours
aws logs tail /ecs/skills-app-backend-dev \
  --since 24h \
  --filter-pattern '"status_code": 500'
```

---

#### Step 4: Use CloudWatch Logs Insights

**AWS Console**:
1. Navigate to CloudWatch → Logs → Insights
2. Select log group: `/ecs/skills-app-backend-dev`
3. Enter query
4. Run query

**Example Queries**:

**Error Rate**:
```sql
fields @timestamp, level, message
| filter level = "ERROR"
| stats count() by bin(5m)
```

**Slowest API Endpoints**:
```sql
fields @timestamp, path, duration
| filter path like /api/
| sort duration desc
| limit 20
```

**User Activity**:
```sql
fields @timestamp, user_email, path, method
| filter user_email = "user@example.com"
| sort @timestamp desc
```

**Authentication Failures**:
```sql
fields @timestamp, message
| filter message like "authentication failed"
| stats count() by user_email
```

---

### Validation

- [ ] Log groups accessible
- [ ] Logs tailing successfully
- [ ] Historical logs queryable
- [ ] Insights queries working

---

### Troubleshooting

**Issue**: No log groups found
- **Cause**: Application not deployed or logs not enabled
- **Solution**: Verify ECS tasks are running, check task definition has logging configured

**Issue**: Permission denied
- **Cause**: Insufficient CloudWatch permissions
- **Solution**: Add `logs:FilterLogEvents`, `logs:DescribeLogGroups` to IAM policy

**Issue**: Logs not appearing
- **Cause**: Log retention expired or no recent activity
- **Solution**: Check log retention settings, verify application is running

---

## 10.5 Restart Service (ECS Task)

### Purpose
Restart the backend API service to apply configuration changes or recover from issues.

### Prerequisites
- AWS CLI configured
- ECS cluster and service names
- Appropriate IAM permissions

### Procedure

#### Step 1: Check Current Service Status

```bash
aws ecs describe-services \
  --cluster skills-app-dev \
  --services skills-app-backend-dev
```

**Review Output**:
- `runningCount`: Should be 1
- `desiredCount`: Should be 1
- `deployments`: Check for active deployments

---

#### Step 2: Force New Deployment

This gracefully stops the current task and starts a new one.

```bash
aws ecs update-service \
  --cluster skills-app-dev \
  --service skills-app-backend-dev \
  --force-new-deployment
```

**Expected Output**:
```json
{
  "service": {
    "serviceName": "skills-app-backend-dev",
    "status": "ACTIVE",
    "desiredCount": 1,
    "runningCount": 1
  }
}
```

---

#### Step 3: Wait for Service Stability

```bash
aws ecs wait services-stable \
  --cluster skills-app-dev \
  --services skills-app-backend-dev
```

**Note**: This command waits until the new task is running and healthy (may take 2-5 minutes)

**Expected Output**: No output (success)

---

#### Step 4: Verify New Task Running

```bash
aws ecs list-tasks \
  --cluster skills-app-dev \
  --service-name skills-app-backend-dev
```

**Expected Output**:
```json
{
  "taskArns": [
    "arn:aws:ecs:ap-southeast-2:ACCOUNT_ID:task/skills-app-dev/abc123def456"
  ]
}
```

**Get Task Details**:
```bash
aws ecs describe-tasks \
  --cluster skills-app-dev \
  --tasks abc123def456
```

**Check**:
- `lastStatus`: RUNNING
- `healthStatus`: HEALTHY
- `createdAt`: Recent timestamp

---

#### Step 5: Test Application Health

```bash
# Get ALB DNS
ALB_DNS=$(aws elbv2 describe-load-balancers \
  --query "LoadBalancers[?contains(LoadBalancerName, 'skills-app-alb-dev')].DNSName" \
  --output text)

# Health check
curl https://$ALB_DNS/api/health
```

**Expected Response**:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T12:00:00Z"
}
```

---

### Validation

- [ ] Service deployment initiated
- [ ] New task running and healthy
- [ ] Old task stopped
- [ ] Health check passing
- [ ] Application accessible

---

### Troubleshooting

**Issue**: Service deployment stuck
- **Cause**: Health checks failing
- **Solution**: Check CloudWatch logs, verify ALB target group health checks

**Issue**: New task fails to start
- **Cause**: Docker image issue, environment variables missing
- **Solution**: Check task definition, verify ECR image exists, check stopped task reason

**To View Stopped Task Reason**:
```bash
aws ecs describe-tasks \
  --cluster skills-app-dev \
  --tasks TASK_ID \
  --query "tasks[0].stoppedReason"
```

**Issue**: Old task won't stop
- **Cause**: Draining connections or task stuck
- **Solution**: Manually stop task:
  ```bash
  aws ecs stop-task \
    --cluster skills-app-dev \
    --task TASK_ID \
    --reason "Manual restart"
  ```

**Issue**: Application returns 503 errors
- **Cause**: No healthy targets in ALB
- **Solution**: Check target group health, verify security groups allow ALB → ECS traffic

**To Check Target Health**:
```bash
aws elbv2 describe-target-health \
  --target-group-arn arn:aws:elasticloadbalancing:ap-southeast-2:ACCOUNT_ID:targetgroup/skills-app-backend-dev/abc123
```

---

## 10.6 Emergency Procedures

### Application Down

**Immediate Actions**:
1. Check AWS Service Health Dashboard
2. Check ECS service status (Section 10.5, Step 1)
3. Check ALB target health
4. Check CloudWatch logs (Section 10.4)
5. Restart service if needed (Section 10.5)

**Escalation**: If issue persists after restart, contact AWS Support

---

### Data Loss Suspected

**Immediate Actions**:
1. Stop all write operations
2. Check DynamoDB point-in-time recovery status
3. Check S3 versioning status
4. Contact AWS Support
5. Do NOT delete or modify data

**Recovery**:
```bash
# Restore DynamoDB table to specific time
aws dynamodb restore-table-to-point-in-time \
  --source-table-name skills-app-users-prd \
  --target-table-name skills-app-users-prd-restored \
  --restore-date-time "2024-01-15T12:00:00Z"
```

---

### Security Incident

**Immediate Actions**:
1. Rotate all credentials (Cognito, AWS)
2. Review CloudWatch logs for suspicious activity
3. Check IAM CloudTrail events
4. Disable compromised user accounts
5. Contact security team

**Investigation**:
```bash
# Review IAM events
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=ConsoleLogin \
  --max-results 50

# Review API calls
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=AssumeRole \
  --max-results 50
```

---

[← Back to Phased Implementation Plan](./09-phased-implementation-plan.md) | [Next: Cost Forecast →](./11-cost-forecast.md)
