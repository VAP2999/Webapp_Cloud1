#!/bin/bash

# # Exit on any error
# set -e

# echo "=========================================="
# echo "Starting CSYE6225 Web Application Setup"
# echo "=========================================="

# # Add this right after the shebang to debug environment variables
# echo "=========================================="
# echo "DEBUG: Checking Environment Variables"
# echo "=========================================="
# echo "DB_USER: ${DB_USER}"
# echo "DB_NAME: ${DB_NAME}"
# echo "DB_HOST: ${DB_HOST}"
# echo "APP_PORT: ${APP_PORT}"
# echo "DB_PASSWORD: [REDACTED - Length: ${#DB_PASSWORD}]"  # Show length, not actual password

# # Validate required environment variables
# if [ -z "$DB_USER" ] || [ -z "$DB_PASSWORD" ] || [ -z "$DB_NAME" ]; then
#     echo "ERROR: Required environment variables are not set!"
#     echo "DB_USER: ${DB_USER:-NOT SET}"
#     echo "DB_NAME: ${DB_NAME:-NOT SET}"
#     echo "DB_HOST: ${DB_HOST:-NOT SET}"
#     echo "DB_PASSWORD: ${DB_PASSWORD:+SET}"
#     exit 1
# fi

# # Update system packages
# echo "[1/7] Updating system packages..."
# sudo apt-get update
# sudo DEBIAN_FRONTEND=noninteractive apt-get upgrade -y

# # Install required dependencies
# echo "[2/7] Installing dependencies..."
# sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
#     python3 \
#     python3-pip \
#     python3-venv \
#     postgresql \
#     postgresql-contrib \
#     unzip

# # Start PostgreSQL service
# echo "[3/7] Starting PostgreSQL service..."
# sudo systemctl start postgresql
# sudo systemctl enable postgresql

# # Wait for PostgreSQL to be ready
# echo "Waiting for PostgreSQL to be ready..."
# sleep 5

# # Create application user and group
# echo "[4/7] Creating csye6225 user and group..."
# # Create group if it doesn't exist
# if ! getent group csye6225 > /dev/null 2>&1; then
#     sudo groupadd csye6225
#     echo "Group csye6225 created"
# fi

# # Create user if it doesn't exist
# if ! id -u csye6225 > /dev/null 2>&1; then
#     sudo useradd -r -g csye6225 -s /usr/sbin/nologin csye6225
#     echo "User csye6225 created with nologin shell"
# fi

# # Setup PostgreSQL database and user
# echo "[5/7] Configuring PostgreSQL database..."
# echo "DEBUG: Creating database '${DB_NAME}' with user '${DB_USER}'"

# sudo -u postgres psql <<EOF
# -- Create database user if not exists
# DO \$\$
# BEGIN
#     IF NOT EXISTS (SELECT FROM pg_catalog.pg_user WHERE usename = '${DB_USER}') THEN
#         CREATE USER ${DB_USER} WITH PASSWORD '${DB_PASSWORD}';
#         RAISE NOTICE 'User ${DB_USER} created';
#     ELSE
#         RAISE NOTICE 'User ${DB_USER} already exists';
#     END IF;
# END
# \$\$;

# -- Create database if not exists
# SELECT 'CREATE DATABASE ${DB_NAME} OWNER ${DB_USER}'
# WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${DB_NAME}')\gexec

# -- Grant privileges
# GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USER};
# EOF

# echo "PostgreSQL database configured successfully"

# # Setup application directory and files
# echo "[6/7] Setting up application..."
# # Create application directory
# sudo mkdir -p /opt/csye6225/webapp
# sudo mkdir -p /var/log/csye6225

# # Extract application files
# sudo unzip -q /tmp/webapp.zip -d /opt/csye6225/webapp/
# cd /opt/csye6225/webapp

# # Create Python virtual environment
# sudo python3 -m venv /opt/csye6225/webapp/venv

# # Activate virtual environment and install dependencies
# sudo /opt/csye6225/webapp/venv/bin/pip install --upgrade pip
# if [ -f requirements.txt ]; then
#     sudo /opt/csye6225/webapp/venv/bin/pip install -r requirements.txt
#     echo "Python dependencies installed"
# else
#     echo "WARNING: requirements.txt not found"
# fi

# # Create .env file with database configuration
# echo "DEBUG: Creating .env file with database credentials..."
# sudo bash -c "cat > /opt/csye6225/webapp/.env" <<EOF
# DB_HOST=${DB_HOST}
# DB_PORT=5432
# DB_NAME=${DB_NAME}
# DB_USER=${DB_USER}
# DB_PASSWORD=${DB_PASSWORD}
# APP_PORT=${APP_PORT}
# EOF

# # DEBUG: Verify .env file was created and has content
# echo "DEBUG: Verifying .env file contents..."
# if [ -f /opt/csye6225/webapp/.env ]; then
#     echo ".env file created successfully"
#     echo "DEBUG: .env file size: $(stat -f%z /opt/csye6225/webapp/.env 2>/dev/null || stat -c%s /opt/csye6225/webapp/.env) bytes"
#     echo "DEBUG: .env file contents (passwords redacted):"
#     sudo sed 's/DB_PASSWORD=.*/DB_PASSWORD=[REDACTED]/' /opt/csye6225/webapp/.env
    
#     # Validate that values are not empty
#     if grep -q "DB_USER=$" /opt/csye6225/webapp/.env || \
#        grep -q "DB_NAME=$" /opt/csye6225/webapp/.env || \
#        grep -q "DB_PASSWORD=$" /opt/csye6225/webapp/.env; then
#         echo "ERROR: .env file contains empty values!"
#         sudo cat /opt/csye6225/webapp/.env
#         exit 1
#     fi
#     echo "✓ .env file validation passed"
# else
#     echo "ERROR: .env file was not created!"
#     exit 1
# fi

# # Set ownership to csye6225 user and group
# sudo chown -R csye6225:csye6225 /opt/csye6225
# sudo chown -R csye6225:csye6225 /var/log/csye6225
# sudo chmod 600 /opt/csye6225/webapp/.env

# echo "Application setup completed"

# # Setup systemd service
# echo "[7/7] Configuring systemd service..."
# # Copy service file to systemd directory
# sudo cp /tmp/webapp.service /etc/systemd/system/webapp.service

# # Update service file with actual database credentials
# echo "DEBUG: Updating systemd service file with environment variables..."
# sudo sed -i "s|DB_PASSWORD=.*|DB_PASSWORD=${DB_PASSWORD}|" /etc/systemd/system/webapp.service
# sudo sed -i "s|DB_NAME=.*|DB_NAME=${DB_NAME}|" /etc/systemd/system/webapp.service
# sudo sed -i "s|DB_USER=.*|DB_USER=${DB_USER}|" /etc/systemd/system/webapp.service
# sudo sed -i "s|APP_PORT=.*|APP_PORT=${APP_PORT}|" /etc/systemd/system/webapp.service

# # DEBUG: Verify systemd service file (redact password)
# echo "DEBUG: Systemd service environment variables (passwords redacted):"
# sudo grep "Environment=" /etc/systemd/system/webapp.service | sed 's/DB_PASSWORD=.*/DB_PASSWORD=[REDACTED]/'

# # Set correct permissions
# sudo chmod 644 /etc/systemd/system/webapp.service

# # Reload systemd daemon
# sudo systemctl daemon-reload

# # Enable service to start on boot
# sudo systemctl enable webapp.service

# echo "Systemd service configured and enabled"

# # Clean up
# echo "Cleaning up temporary files..."
# sudo rm -f /tmp/webapp.zip
# sudo rm -f /tmp/webapp.service

# # Remove git if installed (assignment requirement)
# if command -v git &> /dev/null; then
#     echo "Removing git..."
#     sudo apt-get remove -y git
#     sudo apt-get autoremove -y
# fi

# echo "=========================================="
# echo "Setup completed successfully!"
# echo "=========================================="
# echo "User: csye6225 (nologin)"
# echo "Application directory: /opt/csye6225/webapp"
# echo "Service: webapp.service (enabled)"
# echo "Database: ${DB_NAME}"
# echo "=========================================="
# echo "DEBUG: Final verification..."
# echo "✓ .env file exists: $([ -f /opt/csye6225/webapp/.env ] && echo 'YES' || echo 'NO')"
# echo "✓ .env file size: $(stat -f%z /opt/csye6225/webapp/.env 2>/dev/null || stat -c%s /opt/csye6225/webapp/.env) bytes"
# echo "✓ Service file exists: $([ -f /etc/systemd/system/webapp.service ] && echo 'YES' || echo 'NO')"
# echo "=========================================="





# Exit on any error
set -e

echo "=========================================="
echo "Starting CSYE6225 Web Application Setup"
echo "Assignment 6 - NO LOCAL DATABASE"
echo "=========================================="

# Debug environment variables
echo "=========================================="
echo "DEBUG: Checking Environment Variables"
echo "=========================================="
echo "DB_USER: ${DB_USER}"
echo "DB_NAME: ${DB_NAME}"
echo "DB_HOST: ${DB_HOST}"
echo "APP_PORT: ${APP_PORT}"
echo "S3_BUCKET_NAME: ${S3_BUCKET_NAME:-NOT SET}"
echo "DB_PASSWORD: [REDACTED - Length: ${#DB_PASSWORD}]"

# Validate required environment variables
if [ -z "$DB_USER" ] || [ -z "$DB_PASSWORD" ] || [ -z "$DB_NAME" ] || [ -z "$DB_HOST" ]; then
    echo "ERROR: Required environment variables are not set!"
    echo "DB_USER: ${DB_USER:-NOT SET}"
    echo "DB_NAME: ${DB_NAME:-NOT SET}"
    echo "DB_HOST: ${DB_HOST:-NOT SET}"
    echo "DB_PASSWORD: ${DB_PASSWORD:+SET}"
    exit 1
fi

# Update system packages
echo "[1/6] Updating system packages..."
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get upgrade -y

# Install required dependencies (NO POSTGRESQL!)
echo "[2/6] Installing dependencies..."
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    unzip

echo "✓ Dependencies installed (PostgreSQL NOT installed - using RDS)"

# Create application user and group
echo "[3/6] Creating csye6225 user and group..."
# Create group if it doesn't exist
if ! getent group csye6225 > /dev/null 2>&1; then
    sudo groupadd csye6225
    echo "Group csye6225 created"
fi

# Create user if it doesn't exist (non-privileged, no login shell)
if ! id -u csye6225 > /dev/null 2>&1; then
    sudo useradd -r -g csye6225 -s /usr/sbin/nologin csye6225
    echo "User csye6225 created with nologin shell (non-privileged)"
fi

# Setup application directory and files
echo "[4/6] Setting up application..."
# Create application directory
sudo mkdir -p /opt/csye6225/webapp
sudo mkdir -p /var/log/csye6225

# Extract application files
echo "Extracting application files..."
sudo unzip -q /tmp/webapp.zip -d /opt/csye6225/webapp/
cd /opt/csye6225/webapp

# Create Python virtual environment
echo "Creating Python virtual environment..."
sudo python3 -m venv /opt/csye6225/webapp/venv

# Activate virtual environment and install dependencies
echo "Installing Python dependencies..."
sudo /opt/csye6225/webapp/venv/bin/pip install --upgrade pip
if [ -f requirements.txt ]; then
    sudo /opt/csye6225/webapp/venv/bin/pip install -r requirements.txt
    echo "✓ Python dependencies installed"
else
    echo "WARNING: requirements.txt not found"
fi

# Create .env file with RDS database configuration
echo "[5/6] Creating .env file with RDS credentials..."
sudo bash -c "cat > /opt/csye6225/webapp/.env" <<EOF
# Database Configuration (RDS)
DB_HOST=${DB_HOST}
DB_PORT=5432
DB_NAME=${DB_NAME}
DB_USER=${DB_USER}
DB_PASSWORD=${DB_PASSWORD}

# Application Configuration
APP_PORT=${APP_PORT}

# S3 Configuration
S3_ENABLED=true
S3_BUCKET_NAME=${S3_BUCKET_NAME}
EOF

# DEBUG: Verify .env file
echo "DEBUG: Verifying .env file..."
if [ -f /opt/csye6225/webapp/.env ]; then
    echo "✓ .env file created successfully"
    echo "DEBUG: .env file size: $(stat -c%s /opt/csye6225/webapp/.env) bytes"
    echo "DEBUG: .env contents (passwords redacted):"
    sudo sed 's/DB_PASSWORD=.*/DB_PASSWORD=[REDACTED]/' /opt/csye6225/webapp/.env
    
    # Validate no empty values
    if grep -q "DB_USER=$" /opt/csye6225/webapp/.env || \
       grep -q "DB_NAME=$" /opt/csye6225/webapp/.env || \
       grep -q "DB_PASSWORD=$" /opt/csye6225/webapp/.env || \
       grep -q "DB_HOST=$" /opt/csye6225/webapp/.env; then
        echo "ERROR: .env file contains empty values!"
        exit 1
    fi
    echo "✓ .env file validation passed"
else
    echo "ERROR: .env file was not created!"
    exit 1
fi

# Set ownership and permissions (non-privileged user)
echo "Setting ownership and permissions..."
sudo chown -R csye6225:csye6225 /opt/csye6225
sudo chown -R csye6225:csye6225 /var/log/csye6225

# Secure permissions (NOT 777!)
sudo chmod 755 /opt/csye6225
sudo chmod 755 /opt/csye6225/webapp
sudo chmod 600 /opt/csye6225/webapp/.env  # Only owner can read
sudo chmod 755 /var/log/csye6225

echo "✓ Application setup completed"
echo "✓ Application owned by csye6225:csye6225 (non-privileged user)"

# Setup systemd service
echo "[6/6] Configuring systemd service..."
sudo cp /tmp/webapp.service /etc/systemd/system/webapp.service

# Set correct permissions
sudo chmod 644 /etc/systemd/system/webapp.service

# Reload systemd daemon
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable webapp.service

echo "✓ Systemd service configured and enabled"

# Clean up
echo "Cleaning up temporary files..."
sudo rm -f /tmp/webapp.zip
sudo rm -f /tmp/webapp.service

# Remove git if installed (assignment requirement)
if command -v git &> /dev/null; then
    echo "Removing git..."
    sudo apt-get remove -y git
    sudo apt-get autoremove -y
fi

echo "=========================================="
echo "Setup completed successfully!"
echo "=========================================="
echo "✓ User: csye6225 (non-privileged, nologin)"
echo "✓ Application directory: /opt/csye6225/webapp"
echo "✓ Service: webapp.service (enabled)"
echo "✓ Database: RDS at ${DB_HOST}"
echo "✓ S3 Bucket: ${S3_BUCKET_NAME}"
echo "✓ NO LOCAL PostgreSQL installed"
echo "=========================================="
echo "DEBUG: Final verification..."
echo "✓ .env file exists: $([ -f /opt/csye6225/webapp/.env ] && echo 'YES' || echo 'NO')"
echo "✓ .env file size: $(stat -c%s /opt/csye6225/webapp/.env) bytes"
echo "✓ Service file exists: $([ -f /etc/systemd/system/webapp.service ] && echo 'YES' || echo 'NO')"
echo "✓ PostgreSQL installed: $(command -v psql &> /dev/null && echo 'YES (ERROR!)' || echo 'NO (Correct)')"
echo "=========================================="