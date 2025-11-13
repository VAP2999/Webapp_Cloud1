# Cloud Native Web Application

**Vanshi Patel** • Student ID: 002057295  
CSYE 6225 - Network Structures & Cloud Computing • Northeastern University

## What This Does

A production-ready REST API built with FastAPI that handles user accounts, product management, and email verification. Runs on AWS with auto-scaling, load balancing, and serverless email delivery.

## Latest Updates (Assignment 9)

**Email Verification System:**
- New users get verification emails via SendGrid
- Lambda function processes SNS notifications
- DynamoDB prevents duplicate emails
- Verification links expire in 1 minute

**Security & Encryption:**
- KMS encryption for everything (RDS, S3, Secrets Manager, SNS, DynamoDB)
- 90-day automatic key rotation
- Database passwords stored in Secrets Manager
- HTTPS with third-party SSL certificate (demo environment)

**Infrastructure:**
- Auto Scaling Group (3-5 instances based on CPU)
- Application Load Balancer with HTTPS
- CloudWatch monitoring and logging
- Multi-account deployment (DEV and DEMO)

## Tech Stack

**Backend:** FastAPI, SQLAlchemy, BCrypt  
**Database:** RDS PostgreSQL (encrypted)  
**Storage:** S3 (encrypted, private buckets)  
**Serverless:** Lambda + SNS + DynamoDB  
**Email:** SendGrid API  
**Infrastructure:** Terraform, Packer, GitHub Actions  
**Monitoring:** CloudWatch Logs & Metrics

## Quick Start

### Local Development

```bash
# Setup
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Start local PostgreSQL
brew services start postgresql@17
createdb test_webapp_db

# Run app
export TESTING=true S3_ENABLED=false
uvicorn app.main:app --reload

# Test
pytest tests/ -v
```

### Cloud Deployment

Infrastructure is managed with Terraform across two AWS accounts:

**DEV:** HTTP-only, for development and testing  
**DEMO:** HTTPS-only, production-like with SSL certificate

```bash
# Deploy infrastructure
cd tf-aws-infra
terraform workspace select dev
terraform apply

# Deploy Lambda functions
cd serverless
git push origin main  # CI/CD handles deployment
```

## API Endpoints

### User Management
```bash
# Create user (triggers verification email)
POST /v1/user
{
  "username": "user@example.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe"
}

# Verify email (from link in email)
GET /v1/user/verify?email=user@example.com&token=<UUID>

# Get user info (requires verified email)
GET /v1/user/{id}
Authorization: Basic <base64-encoded-credentials>
```

### Product Management
```bash
# Create product
POST /v1/product
Authorization: Basic <credentials>

# Get product (public)
GET /v1/product/{id}

# Update product (owner only)
PUT /v1/product/{id}
PATCH /v1/product/{id}

# Delete product (owner only)
DELETE /v1/product/{id}
```

### Image Management
```bash
# Upload image (owner only, max 5MB)
POST /v1/product/{product_id}/image
Content-Type: multipart/form-data
Authorization: Basic <credentials>

# Get image metadata
GET /v1/product/{product_id}/image/{image_id}

# Delete image (owner only)
DELETE /v1/product/{product_id}/image/{image_id}
```

**Supported formats:** JPEG, PNG, GIF, BMP, WEBP

## How Email Verification Works

1. User creates account → API publishes to SNS
2. Lambda receives notification → Checks DynamoDB for duplicates
3. Lambda retrieves SendGrid key from Secrets Manager
4. Sends verification email with time-limited token
5. User clicks link → API validates token and activates account

Token expires in 1 minute for security.

## Infrastructure Highlights

**Auto Scaling:**
- Scale up when CPU > 8%
- Scale down when CPU < 6%
- Health checks via Load Balancer

**Security:**
- All data encrypted at rest (KMS)
- Secrets in Secrets Manager (not code)
- HTTPS-only in production
- Private subnets for database

**Monitoring:**
- CloudWatch Logs for application and Lambda
- Custom metrics via StatsD
- Auto Scaling alarms

## CI/CD Pipeline

**Webapp Repository:**
1. PR triggers tests and validation
2. PR merge builds AMI in DEV
3. AMI shared with DEMO
4. Auto Scaling Group performs rolling update

**Serverless Repository:**
1. Push to main builds Lambda package
2. Deploys to DEV account
3. Deploys to DEMO account
4. Verifies both deployments

No manual deployment steps required!

## Project Structure

```
webapp/
├── app/
│   ├── main.py              # FastAPI app
│   ├── models/              # Database models
│   ├── routes/              # API endpoints
│   └── core/                # Config & auth
├── tests/                   # Integration tests
├── packer/                  # AMI build configs
│   ├── webapp.pkr.hcl
│   ├── packer_setup.sh
│   ├── webapp.service
│   └── cloudwatch-config.json
└── .github/workflows/       # CI/CD pipelines

tf-aws-infra/
├── *.tf                     # Terraform configs
├── user_data.sh             # EC2 startup script
└── dev_final.tfvars         # Environment variables

serverless/
├── src/
│   └── lambda_function.py   # Email sender
├── requirements.txt
└── .github/workflows/       # Lambda CI/CD
```

## Environment Variables

**Application:**
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` - RDS connection
- `DB_PASSWORD` - Retrieved from Secrets Manager
- `S3_BUCKET_NAME` - Image storage bucket
- `SNS_TOPIC_ARN` - User verification notifications
- `AWS_REGION` - AWS region

**Lambda:**
- `SENDGRID_API_KEY_SECRET` - Secrets Manager secret name
- `DYNAMODB_TABLE_NAME` - Email tracking table
- `DOMAIN_NAME` - For verification links
- `USE_HTTPS` - Protocol for URLs

## Health Check

```bash
curl https://demo.vanshipatel.me/healthz
```

Returns `200 OK` when healthy, `503 Service Unavailable` if database is down.

## Assignment Evolution

**A1:** User API + Health checks  
**A2:** Product API + Authentication  
**A3:** Integration tests + CI/CD  
**A4:** Shell scripts + systemd  
**A5:** Custom AMI + Packer  
**A6:** RDS + S3 + IAM roles  
**A7:** CloudWatch monitoring  
**A8:** Load Balancer + Auto Scaling  
**A9:** Serverless email + KMS encryption

---

Built with ☕ and lots of AWS documentation