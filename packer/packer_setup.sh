#!/bin/bash

# Exit on any error
set -e

echo "=========================================="
echo "Starting CSYE6225 Web Application Setup"
echo "Assignment 7 - WITH CLOUDWATCH AGENT"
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
echo "SNS_TOPIC_ARN: ${SNS_TOPIC_ARN:-NOT SET}"  # NEW
echo "AWS_REGION: ${AWS_REGION:-NOT SET}"  # NEW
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
echo "[1/7] Updating system packages..."
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get upgrade -y

# Install required dependencies (NO POSTGRESQL!)
echo "[2/7] Installing dependencies..."
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    unzip \
    wget

echo "✓ Dependencies installed (PostgreSQL NOT installed - using RDS)"

# Create application user and group
echo "[3/7] Creating csye6225 user and group..."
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
echo "[4/7] Setting up application..."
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
echo "[5/7] Creating .env file with RDS credentials..."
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

# SNS Configuration (NEW for Assignment 9)
AWS_REGION=${AWS_REGION}
SNS_TOPIC_ARN=${SNS_TOPIC_ARN}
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
echo "[6/7] Configuring systemd service..."
sudo cp /tmp/webapp.service /etc/systemd/system/webapp.service

# Set correct permissions
sudo chmod 644 /etc/systemd/system/webapp.service

# Reload systemd daemon
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable webapp.service

echo "✓ Systemd service configured and enabled"

# Install and configure CloudWatch Agent
echo "[7/7] Installing CloudWatch Unified Agent..."

# Download CloudWatch agent
cd /tmp
wget -q https://amazoncloudwatch-agent.s3.amazonaws.com/debian/amd64/latest/amazon-cloudwatch-agent.deb

# Install CloudWatch agent
sudo dpkg -i -E ./amazon-cloudwatch-agent.deb

# Verify installation
if [ -f /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl ]; then
    echo "✓ CloudWatch agent installed successfully"
else
    echo "ERROR: CloudWatch agent installation failed!"
    exit 1
fi

# Copy CloudWatch configuration
sudo mkdir -p /opt/aws/amazon-cloudwatch-agent/etc
sudo cp /tmp/cloudwatch-config.json /opt/aws/amazon-cloudwatch-agent/etc/cloudwatch-config.json
sudo chmod 644 /opt/aws/amazon-cloudwatch-agent/etc/cloudwatch-config.json

echo "✓ CloudWatch agent configuration copied"

# Enable CloudWatch agent to start on boot (but don't start it yet)
# It will be started by user data script with proper configuration
sudo systemctl enable amazon-cloudwatch-agent

echo "✓ CloudWatch agent enabled to start on boot"

# Clean up CloudWatch agent installer
rm -f /tmp/amazon-cloudwatch-agent.deb

echo "✓ CloudWatch agent setup completed"

# Clean up
echo "Cleaning up temporary files..."
sudo rm -f /tmp/webapp.zip
sudo rm -f /tmp/webapp.service
sudo rm -f /tmp/cloudwatch-config.json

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
echo "✓ CloudWatch Agent: installed and enabled"
echo "✓ Database: RDS at ${DB_HOST}"
echo "✓ S3 Bucket: ${S3_BUCKET_NAME}"
echo "✓ NO LOCAL PostgreSQL installed"
echo "=========================================="
echo "DEBUG: Final verification..."
echo "✓ .env file exists: $([ -f /opt/csye6225/webapp/.env ] && echo 'YES' || echo 'NO')"
echo "✓ .env file size: $(stat -c%s /opt/csye6225/webapp/.env) bytes"
echo "✓ Service file exists: $([ -f /etc/systemd/system/webapp.service ] && echo 'YES' || echo 'NO')"
echo "✓ CloudWatch config exists: $([ -f /opt/aws/amazon-cloudwatch-agent/etc/cloudwatch-config.json ] && echo 'YES' || echo 'NO')"
echo "✓ PostgreSQL installed: $(command -v psql &> /dev/null && echo 'YES (ERROR!)' || echo 'NO (Correct)')"
echo "=========================================="