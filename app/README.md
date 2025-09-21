# Health Check API

Name: Vanshi Patel
Student ID: 002057295
Course: Netwrk Strctrs & Cloud Cmpting 
University: Northeastren University

# Project Description

This project implements a RESTful health check API using FastAPI and PostgreSQL. The application provides a /healthz endpoint that serves as a health monitoring service, logging each successful health check request to a database with a timestamp. The API follows proper HTTP status code conventions and implements input validation to ensure robust operation.
The solution addresses the need for application health monitoring by providing a simple endpoint that can be used by load balancers, monitoring systems, and orchestration tools to verify service availability and database connectivity.

# Technologies Used

Python  - Primary programming language
FastAPI  - Web framework for building APIs
SQLAlchemy - ORM for database operations
PostgreSQL - Database for storing health check records
asyncpg - Async PostgreSQL driver
Uvicorn - ASGI server for running the application

# Setup

1. Install dependencies
 
   pip install fastapi uvicorn sqlalchemy asyncpg
 

2. Setup PostgreSQL
 
   # Create database
   createdb healthcheck_db
 

3. Configure database
   
   Edit `app/config.py` if using different credentials:
  
   DATABASE_URL = "postgresql+asyncpg://username:password@localhost:5432/healthcheck_db"
  

4. Run the application
  
   python -m uvicorn app.main:app --reload

# File Structure

├── app/
    ├── __init__.py                # Package initialization
    ├── config.py                  # Configuration settings (database URL,port)
    ├── routes.py                  # API route definitions and handlers
    ├── database/
    │   ├── __init__.py
    │   └── connection.py          # Database connection and management
    └── models/
    |    ├── __init__.py
    |    └── health_check.py        # SQLAlchemy model for health check records
    |--── main.py                   # Application entry point
    |-----README.md                 # Project documentation
    |---- .gitignore                # Git ignore rules
  

# API

GET /healthz
- Success: 200 OK
- Bad Request: 400 (with query params, body, or invalid path)
- Method Not Allowed: 405 (non-GET methods)
- Service Unavailable: 503 (database error)

# Usage

## Valid request
curl http://localhost:8080/healthz

## Invalid requests
curl http://localhost:8080/healthz?x=3          # 400
curl -X POST http://localhost:8080/healthz      # 405
curl http://localhost:8080/healthz/extra        # 404


