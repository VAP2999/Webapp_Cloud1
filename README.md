# Cloud Native Web Application And Testing and CI integration Semester 3 Updated

**Name:** Vanshi Patel  
**Student ID:** 002057295  
**Course:** Network Structures & Cloud Computing  
**University:** Northeastern University

## What This Project Does

This is a RESTful API built with FastAPI that handles user accounts and product management. Think of it as the backend service for an e-commerce or inventory system - users can create accounts, manage their profiles, and add products they own.

The application focuses on security and proper API design, with features like password encryption, authentication, and comprehensive error handlling.

## Key Features

- **User Management**: Create accounts, update profiles, secure authentication
- **Product Catalog**: Add, view, update, and delete products
- **Health Monitoring**: Built-in endpoint for checking if the service is running
- **Security First**: Passwords are encrypted with BCrypt, never stored in plain text
- **Proper HTTP Status Codes**: Returns meaningful responses for different scenarios
- **Database Connectivity**: Handles database errors gracefully

## Tech Stack

- **Python** - Main programming language
- **FastAPI** - Modern, fast web framework for building APIs
- **SQLAlchemy** - Database toolkit and ORM
- **PostgreSQL** - Primary database
- **asyncpg** - Async PostgreSQL driver for better performance
- **BCrypt** - Password hashing for security
- **Uvicorn** - ASGI server for running the application

## Getting Started

### What You'll Need

- Python 3.8 or higher
- PostgreSQL database
- pip (Python package manager)

### Installation Steps

1. **Clone the repository**
   ```bash
   git clone <your-repository-url>
   cd webapp_fork
   ```

2. **Install dependencies**
   ```bash
   pip install fastapi uvicorn sqlalchemy asyncpg bcrypt pydantic[email]
   ```

3. **Set up your database**
   ```bash
   # Create a PostgreSQL database
   createdb healthcheck_db
   ```

4. **Configure database connection**
   
   Edit `app/config.py` if you need different database credentials:
   ```python
   DATABASE_URL = "postgresql+asyncpg://username:password@localhost:5432/healthcheck_db"
   ```

5. **Run the application**
   ```bash
    python -m uvicorn app.main:app --reload
   ```

6. **Run Tests**
   ```bash
    export TESTING=true
    python -m uvicorn app.main:app --reload
    ```
     ```bash
    cd ~/webapp_fork
    pytest tests/ -v
    ```

Your API will be available at `http://localhost:8080`

## How to Use the API

### Health Check
```bash
# Check if the service is running
curl http://localhost:8080/healthz
```

### User Operations
```bash
# Create a new user account
curl -X POST http://localhost:8080/v1/user \
  -H "Content-Type: application/json" \
  -d '{
    "username": "your.email@example.com",
    "password": "securepassword123",
    "first_name": "Your",
    "last_name": "Name"
  }'

# Get user information (requires authentication)
curl -u your.email@example.com:securepassword123 \
  http://localhost:8080/v1/user/{user_id}
```

### Product Operations
```bash
# Add a new product (requires authentication)
curl -X POST http://localhost:8080/v1/product \
  -H "Content-Type: application/json" \
  -u your.email@example.com:securepassword123 \
  -d '{
    "name": "Cool Product",
    "description": "A really cool product",
    "sku": "COOL-001",
    "manufacturer": "Cool Company",
    "quantity": 10
  }'

# View any product (no authentication needed)
curl http://localhost:8080/v1/product/{product_id}
```

## Project Structure

```
webapp_fork/
├── app/
│   ├── database/          # Database connection and setup
│   ├── models/           # Data models (User, Product, HealthCheck)
│   ├── routes/           # API endpoints
│   ├── schemas/          # Data validation schemas
│   ├── auth.py          # Authentication logic
│   ├── config.py        # Configuration settings
│   ├── exceptions.py    # Error handling
│   └── main.py         # Application entry point
├── tests/               # Test files (optional for assignment)
├── README.md           # This file
└── requirements.txt    # Python dependencies
```

## Important Notes

- **Email as Username**: Users log in with their email address
- **Password Security**: All passwords are hashed with BCrypt and salt
- **Owner Permissions**: Users can only modify products they created
- **No UI**: This is an API-only service - use tools like Postman or curl to interact with it
- **Error Handling**: The API returns proper HTTP status codes and handles database connection issues

## Common Issues & Solutions

**Database Connection Error (503)**
- Make sure PostgreSQL is running
- Check your database credentials in `config.py`
- Verify the database exists

**Authentication Error (401)**
- Double-check your email and password
- Make sure you're using Basic Authentication
- Verify the user account exists

**Permission Error (403)**
- You can only access your own user information
- You can only modify products you created

## Assignment Requirements Met

This project fulfills all the specified requirements:
- RESTful API design with proper HTTP status codes
- User authentication with BCrypt password hashing
- User and product CRUD operations
- Input validation and error handling
- Database integration with proper connection handling
- Health monitoring endpoint
- No UI implementation (API-only)

The application demonstrates cloud-native principles with proper error handling, security measures, and scalable architecture patterns.