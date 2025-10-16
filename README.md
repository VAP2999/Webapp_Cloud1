# Cloud Native Web Application

**Name:** Vanshi Patel  
**Student ID:** 002057295  
**Course:** Network Structures & Cloud Computing  
**University:** Northeastern University

## What This Is

A production-ready RESTful API built with FastAPI that handles user accounts and product management. The application is designed to run on AWS infrastructure with custom AMIs and includes comprehensive testing, CI/CD automation, and automated deployment.

## What's New in Assignment 5

- **Custom AMI Creation**: Automated image building with Packer
- **Pre-configured Deployments**: Application baked into AMI, ready to run
- **Multi-Account Support**: Separate images for DEV and DEMO environments
- **Dynamic Infrastructure**: Terraform integration for automated EC2 deployment

## Previous Milestones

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
- **PostgreSQL** - Database
- **SQLAlchemy** - Async ORM
- **BCrypt** - Password hashing
- **Pytest** - Testing framework
- **GitHub Actions** - CI/CD automation
- **Packer** - AMI creation
- **systemd** - Service management

## Quick Start (Local Development)

### Prerequisites
```bash
# Required
python 3.11+
postgresql 15+
```

### Setup

```bash
# 1. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start PostgreSQL
brew services start postgresql@17

# 4. Create test database
createdb test_webapp_db

# 5. Set environment
export TESTING=true

# 6. Run the app
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`

### Run Tests

```bash
# In a new terminal (with server running)
pytest tests/ -v
```

## AMI Deployment (Assignment 5)

The application is now deployed via custom AMI images built with Packer. No manual setup needed - the AMI includes everything pre-configured.

### What's Included in the AMI

- PostgreSQL database (installed and configured)
- Python virtual environment with all dependencies
- Application code in `/opt/csye6225/webapp/`
- systemd service (`webapp.service`) for auto-start
- Dedicated system user (`csye6225`) for security
- All permissions and configurations set

### Deploy with Terraform

The AMI integrates with your Terraform infrastructure:

```bash
# Terraform automatically uses the latest AMI
terraform apply

# The instance boots with the app already running
# Just test the health check:
curl http://<instance-ip>:3000/healthz
```

## API Endpoints

### Health Check
```bash
GET /healthz
# Returns 200 when healthy, 503 if database down
```

### User Management
```bash
# Create user
POST /v1/user
{
  "username": "user@example.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe"
}

# Get user info (requires authentication)
GET /v1/user/{id}
Authorization: Basic base64(username:password)

# Update user (requires authentication)
PUT /v1/user/{id}
```

### Product Management
```bash
# Create product (requires authentication)
POST /v1/product
{
  "name": "Product Name",
  "description": "Description",
  "sku": "SKU-123",
  "manufacturer": "Company",
  "quantity": 10
}

# Get product (public)
GET /v1/product/{id}

# Update product (owner only)
PUT /v1/product/{id}
PATCH /v1/product/{id}

# Delete product (owner only)
DELETE /v1/product/{id}
```

## Testing Coverage

Our test suite validates:

-  User and product creation
-  Authentication and authorization
-  Input validation and error handling
-  Duplicate prevention
-  Owner permissions
-  Database connectivity
-  Edge cases and boundary conditions

## CI/CD Pipeline

GitHub Actions automatically runs on every pull request:

1. Start PostgreSQL service
2. Install dependencies
3. Configure test database
4. Start FastAPI application
5. Run integration tests
6. Upload test results

The main branch is protected - PRs must pass all checks before merging.

## Project Structure

```
webapp/
├── .github/
│   └── workflows/
│       └── ci.yml              # CI/CD pipeline
├── app/
│   ├── database/               # Database connection
│   ├── models/                 # SQLAlchemy models
│   ├── routes/                 # API endpoints
│   ├── schemas/                # Pydantic schemas
│   ├── auth.py                 # Authentication
│   ├── config.py               # Configuration
│   └── main.py                 # Application entry
├── tests/
│   ├── conftest.py             # Test fixtures
│   ├── test_healthy.py         # Health check tests
│   ├── test_user.py            # User API tests
│   └── test_product.py         # Product API tests
├── setup.sh                    # Deployment script (for AMI build)
└── requirements.txt            # Python dependencies
```


## Assignment 5 Requirements Checklist

### Custom AMI
 Packer configuration for automated builds  
 Application deployed to `/opt/csye6225/webapp/`  
 PostgreSQL installed and configured  
 Virtual environment with dependencies  
 systemd service for auto-start  
 Proper file permissions and ownership  
 Environment variables configured  
 No hardcoded credentials  

### Integration
 Works with Terraform infrastructure  
 Dynamic AMI selection (latest)  
 Multi-account support (DEV/DEMO)  
 Tagged for easy identification  
 Automated builds via CI/CD  

