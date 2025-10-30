# Cloud Native Web Application

**Name:** Vanshi Patel  
**Student ID:** 002057295  
**Course:** Network Structures & Cloud Computing  
**University:** Northeastern University

## What This Is

A production-ready RESTful API built with FastAPI that handles user accounts, product management, and image uploads. The application runs on AWS infrastructure with RDS for database, S3 for image storage, and includes comprehensive testing, CI/CD automation, and automated deployment.

## What's New in Assignment 7

- **Cloud-Native Storage**: AWS S3 integration for product images
- **Managed Database**: RDS PostgreSQL (no more local database!)
- **Image Management API**: Upload, retrieve, and delete product images
- **IAM-Based Security**: EC2 uses IAM roles for S3 access (no hardcoded keys)
- **Multi-User Support**: UUID-based S3 keys prevent file conflicts
- **Database Configuration**: User data script passes RDS credentials to app

## Previous Milestones

**Assignment 5:**
- Custom AMI creation with Packer
- Pre-configured deployments
- Multi-account support
- Dynamic infrastructure

**Assignment 4:**
- Automated server setup with shell scripts
- Systemd service integration
- Secure credential management

**Assignment 3:**
- Comprehensive integration tests
- GitHub Actions CI/CD pipeline
- Branch protection rules

**Assignment 2:**
- Product management API
- Authentication and authorization
- Owner-based permissions

**Assignment 1:**
- User management API
- Health check endpoint
- PostgreSQL integration

## Technology Stack

- **FastAPI** - Modern Python web framework
- **PostgreSQL (RDS)** - Managed cloud database
- **AWS S3** - Image storage
- **SQLAlchemy** - Async ORM
- **BCrypt** - Password hashing
- **Boto3** - AWS SDK for Python
- **Pytest** - Testing framework
- **GitHub Actions** - CI/CD automation
- **Packer** - AMI creation
- **systemd** - Service management

## Quick Start (Local Development)



### Setup
```bash1. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate2. Install dependencies
pip install -r requirements.txt3. Start PostgreSQL
brew services start postgresql@174. Create test database
createdb test_webapp_db5. Set environment
export TESTING=true
export S3_ENABLED=false  # Disable S3 for local testing6. Run the app
uvicorn app.main:app --reload

The API runs at `http://localhost:8000`

### Run Tests
```bashIn a new terminal (with server running)
pytest tests/ -v

## Cloud Deployment (Assignment 6)

The application now runs completely in the cloud with managed services.

### What's Included in the AMI

- Python virtual environment with all dependencies
- Application code in `/opt/csye6225/webapp/`
- systemd service (`webapp.service`) for auto-start
- Dedicated system user (`csye6225`) for security
- All permissions and configurations set
- **No local PostgreSQL** - uses RDS instead

### Infrastructure Components

- **EC2 Instance**: Runs the FastAPI application
- **RDS PostgreSQL**: Managed database in private subnet
- **S3 Bucket**: Private bucket for image storage
- **IAM Roles**: EC2 instance has S3 access via IAM role
- **Security Groups**: Database only accessible from application

### Deploy with Terraform
```bashTerraform automatically uses the latest AMI
terraform applyThe instance boots with:
- RDS credentials configured
- S3 bucket name set
- Application running on port 3000Test the health check:
curl http://<instance-ip>:3000/healthz

### How It Works

1. **User Data Script**: Terraform passes RDS hostname, credentials, and S3 bucket name to EC2
2. **Environment File**: Script writes `.env` file with all configuration
3. **Application Startup**: systemd starts the app with proper environment
4. **S3 Access**: EC2 instance uses IAM role (no hardcoded credentials!)

## API Endpoints

### Health Check
```bashGET /healthz
Returns 200 when healthy
Returns 503 if RDS database is down

### User Management
```bashCreate user
POST /v1/user
{
"username": "user@example.com",
"password": "SecurePass123!",
"first_name": "John",
"last_name": "Doe"
}Get user info (requires authentication)
GET /v1/user/{id}
Authorization: Basic base64(username:password)Update user (requires authentication)
PUT /v1/user/{id}

### Product Management
```bashCreate product (requires authentication)
POST /v1/product
{
"name": "Product Name",
"description": "Description",
"sku": "SKU-123",
"manufacturer": "Company",
"quantity": 10
}Get product (public)
GET /v1/product/{id}Update product (owner only)
PUT /v1/product/{id}
PATCH /v1/product/{id}Delete product (owner only)
DELETE /v1/product/{id}
Note: Deletes all associated images from S3!

### Image Management (NEW in Assignment 6)
```bashUpload image to product (owner only)
POST /v1/product/{product_id}/image
Content-Type: multipart/form-data
Authorization: Basic base64(username:password)
Body: file uploadGet image metadata (public)
GET /v1/product/{product_id}/image/{image_id}List all images for a product (public)
GET /v1/product/{product_id}/imageDelete image (owner only)
DELETE /v1/product/{product_id}/image/{image_id}
Note: Removes from both S3 and database

**Supported Image Formats**: JPEG, JPG, PNG, GIF, BMP, WEBP  
**Max File Size**: 5MB

## How Image Storage Works

### S3 Key Structure
Images are stored in S3 with UUID-based keys to prevent conflicts:s3://bucket-uuid/user_{user_id}/product_{product_id}/{uuid}_{filename}

Example:s3://a3f5b2c1-4d5e-6f7g-8h9i-0j1k2l3m4n5o/
user_42/
product_7/
3c8d9e1a-2b3c-4d5e-6f7g-8h9i0j1k2l3m_laptop.jpg

### Metadata Stored in Database
- Image ID
- Product ID
- Original filename
- S3 bucket path
- Content type
- File size
- ETag (MD5 hash from S3)
- Upload timestamp
- Last modified timestamp

### Security Features
- ✅ Private S3 bucket (no public access)
- ✅ IAM role-based access (no hardcoded keys)
- ✅ UUID-based keys (prevents overwrites)
- ✅ Owner-only upload/delete (authorization checks)
- ✅ Server-side encryption (AES256)



## CI/CD Pipeline

GitHub Actions automatically runs on every pull request:

1. Start PostgreSQL service (for tests)
2. Install dependencies
3. Configure test database
4. Start FastAPI application (S3 disabled)
5. Run integration tests
6. Build application artifact
7. Build custom AMI with Packer
8. Share AMI with DEMO account

The main branch is protected - PRs must pass all checks before merging.

## Project Structure