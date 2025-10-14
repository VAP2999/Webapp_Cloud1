# Cloud Native Web Application - Assignment 4 changes to assignment 5

**Name:** Vanshi Patel  
**Student ID:** 002057295  
**Course:** Network Structures & Cloud Computing  
**University:** Northeastern University

## Overview

This is a RESTful API built with FastAPI for user and product management. The application includes comprehensive integration tests, continuous integration via GitHub Actions, and automated deployment with shell scripting.

## What's New in Assignment 4

- **Automated Deployment Script**: Shell script (`setup.sh`) for one-command server setup
- **Secure Credential Management**: Environment-based configuration with `db_credentials.env`
- **Systemd Service Integration**: Application runs as a system service with auto-restart
- **Production-Ready Setup**: Dedicated user accounts, proper permissions, and logging

## Previous Features

**Assignment 3:**
- Comprehensive integration tests with Pytest
- CI/CD pipeline with GitHub Actions
- Branch protection and quality gates

**Assignment 2:**
- Product management API
- Authentication and authorization
- Owner-based permissions

**Assignment 1:**
- User management API
- Health check endpoint
- PostgreSQL database integration

## Technology Stack

- **FastAPI** - Modern Python web framework
- **PostgreSQL** - Database
- **SQLAlchemy** - ORM with async support
- **BCrypt** - Password hashing
- **Pytest** - Testing framework
- **GitHub Actions** - CI/CD automation

## Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Homebrew (for macOS)

## Setup Instructions

### Local Development

#### 1. Environment Setup

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### 2. Database 

```bash
# Start PostgreSQL (macOS with Homebrew)
brew services start postgresql@17

# Create test database
createdb test_webapp_db
```

#### 3. Running the Application

```bash
# Set testing environment
export TESTING=true

# Start the server
python -m uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

#### 4. Running Tests

```bash
# In a new terminal, with the server running:
pytest tests/ -v
```

### Server Deployment

Deploy to your cloud server using the automated setup script:

```bash
# 1. Package your application
zip -r webapp.zip app/ requirements.txt tests/ alembic/ alembic.ini pytest.ini .env.example README.md

# 2. Upload files to server
scp -i ~/.ssh/your_key webapp.zip root@your-server-ip:~/
scp -i ~/.ssh/your_key setup.sh root@your-server-ip:~/
scp -i ~/.ssh/your_key db_credentials.env root@your-server-ip:~/

# 3. SSH into server and run setup
ssh -i ~/.ssh/your_key root@your-server-ip
chmod +x setup.sh
sudo ./setup.sh

# 4. Start the application
sudo systemctl start csye6225
sudo systemctl status csye6225
```

The setup script automatically:
- Installs PostgreSQL and creates the database
- Creates a dedicated system user (`csye6225`)
- Sets up Python virtual environment
- Configures systemd service for auto-start
- Sets proper file permissions

**Verify deployment:**
```bash
# Check database
sudo -u postgres psql -d csye6225_db -c "SELECT * FROM health_checks;"

# Check running processes
ps aux | grep uvicorn

# View logs
journalctl -u csye6225 -f
```

## Demo Commands

For assignment demonstrations, use these commands in sequence:

```bash
# 1. Stop any existing uvicorn processes
pkill -f uvicorn

# Verify they're stopped
ps aux | grep uvicorn

# 2. Start PostgreSQL
brew services start postgresql@17

# 3. Activate virtual environment
source .venv/bin/activate

# 4. Start the test server
uvicorn app.main:app --host 0.0.0.0 --port 8000

# 5. In a separate terminal, run tests
pytest tests/ -v

# 6. When done, stop PostgreSQL (optional)
brew services stop postgresql@17
```

## API Endpoints

### Health Check
```bash
GET /healthz
```
Returns 200 when healthy, 503 when database is unavailable

### User Management
```bash
# Create user
POST /v1/user
Body: {
  "username": "user@example.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe"
}

# Get user (requires auth)
GET /v1/user/{id}
Auth: Basic (username:password)

# Update user (requires auth)
PUT /v1/user/{id}
```

### Product Management
```bash
# Create product (requires auth)
POST /v1/product
Body: {
  "name": "Product Name",
  "description": "Description",
  "sku": "SKU-123",
  "manufacturer": "Company",
  "quantity": 10
}

# Get product (public)
GET /v1/product/{id}

# Update product (requires auth, owner only)
PUT /v1/product/{id}
PATCH /v1/product/{id}

# Delete product (requires auth, owner only)
DELETE /v1/product/{id}
```

## Testing Coverage

The test suite includes:

### Positive Tests
- Successful user and product creation
- Valid authentication and authorization
- Data retrieval and updates
- Concurrent operations

### Negative Tests
- Invalid input validation
- Duplicate prevention
- Authentication failures
- Authorization checks
- Non-existent resource handling

### Edge Cases
- Boundary values
- Special characters
- Performance monitoring
- Database connectivity failures

### Integration Tests
- Data persistence
- Audit field management
- Cross-endpoint operations

## CI/CD Pipeline

### GitHub Actions Workflow

The `.github/workflows/ci.yml` file runs automatically on:
- Pull requests to main
- Pushes to main

**Pipeline steps:**
1. Start PostgreSQL service
2. Set up Python environment
3. Install dependencies
4. Configure test database
5. Start FastAPI application
6. Run integration tests
7. Upload test results

### Branch Protection Rules

The main branch is protected with:
- Required pull request reviews
- Required status checks (CI must pass)
- Up-to-date branch requirement
- No force pushes
- No deletions

## Project Structure

```
webapp_fork/
├── .github/
│   └── workflows/
│       └── ci.yml           # GitHub Actions CI pipeline
├── app/
│   ├── database/            # Database connection
│   ├── models/              # SQLAlchemy models
│   ├── routes/              # API endpoints
│   ├── schemas/             # Pydantic schemas
│   ├── auth.py             # Authentication
│   ├── config.py           # Configuration
│   └── main.py            # Application entry
├── tests/
│   ├── conftest.py         # Test fixtures
│   ├── test_healthy.py     # Health check tests
│   ├── test_user.py        # User API tests
│   └── test_product.py     # Product API tests
├── setup.sh                # Deployment automation script
├── db_credentials.env      # Database configuration (gitignored)
└── requirements.txt        # Dependencies
```

## Security Features

- **Password Security**: BCrypt hashing with salt
- **Authentication**: Basic Auth (no sessions or JWT)
- **Email Validation**: Username must be valid email
- **Owner Permissions**: Users can only modify their own data
- **No Password Exposure**: Passwords never in responses
- **Input Validation**: All inputs validated with Pydantic
- **Credential Management**: Sensitive data in .env files (not in code)

## Assignment Requirements Met

### Deployment Automation (Assignment 4)
 Shell script for automated server setup  
 PostgreSQL installation and configuration  
 Database and user creation  
 Application deployment to `/opt/csye6225`  
 Python virtual environment setup  
 Systemd service configuration  
 Proper file permissions and ownership  
 Secure credential management (no hardcoded values)  
 Error handling and validation  

### Integration Testing (Assignment 3)
 Comprehensive test suite using Pytest  
 All API endpoints covered  
 HTTP status code validation  
 Response structure validation  
 Positive and negative test cases  
 Edge case testing  
 Authentication/authorization tests  

### Continuous Integration (Assignment 3)
 GitHub Actions workflow configured  
 Automated testing on pull requests  
 PostgreSQL service in CI  
 Branch protection rules implemented  
 Status checks required before merge  
 Test results uploaded as artifacts  



## Common Issues & Solutions

**Port Already in Use**
```bash
pkill -f uvicorn
```

**Database Connection Failed**
```bash
brew services restart postgresql@17
```

**Tests Failing Locally**
- Ensure TESTING=true is set
- Verify PostgreSQL is running
- Check test database exists

**CI Pipeline Failing**
- Verify workflow file syntax
- Check database credentials in CI
- Review application logs in artifacts

**Deployment Issues**
```bash
# Check service status
sudo systemctl status csye6225

# View detailed logs
journalctl -u csye6225 -n 50

# Restart service
sudo systemctl restart csye6225
```

## Development Workflow

1. Create feature branch from main
2. Make changes and commit
3. Push to fork
4. Create pull request
5. Wait for CI checks to pass
6. Merge after approval

## Notes

- No UI components (API-only)
- Basic Authentication required for protected endpoints
- Database cleanup runs after all tests
- Tests create/clean their own data
- CI environment uses different database credentials
- **Assignment 4**: Deployment script creates dedicated system user for security
- **Assignment 4**: All sensitive credentials stored in .env files
- Application runs as systemd service on production servers