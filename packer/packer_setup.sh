#!/bin/bash

# Exit on any error
set -e

echo "=========================================="
echo "Starting CSYE6225 Web Application Setup"
echo "=========================================="

# Update system packages
echo "[1/7] Updating system packages..."
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get upgrade -y

# Install required dependencies
echo "[2/7] Installing dependencies..."
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    postgresql \
    postgresql-contrib \
    unzip

# Start PostgreSQL service
echo "[3/7] Starting PostgreSQL service..."
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL to be ready..."
sleep 5

# Create application user and group
echo "[4/7] Creating csye6225 user and group..."
# Create group if it doesn't exist
if ! getent group csye6225 > /dev/null 2>&1; then
    sudo groupadd csye6225
    echo "Group csye6225 created"
fi

# Create user if it doesn't exist
if ! id -u csye6225 > /dev/null 2>&1; then
    sudo useradd -r -g csye6225 -s /usr/sbin/nologin csye6225
    echo "User csye6225 created with nologin shell"
fi

# Setup PostgreSQL database and user
echo "[5/7] Configuring PostgreSQL database..."
sudo -u postgres psql <<EOF
-- Create database user if not exists
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_user WHERE usename = '${DB_USERNAME}') THEN
        CREATE USER ${DB_USERNAME} WITH PASSWORD '${DB_PASSWORD}';
    END IF;
END
\$\$;

-- Create database if not exists
SELECT 'CREATE DATABASE ${DB_NAME} OWNER ${DB_USERNAME}'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${DB_NAME}')\gexec

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USERNAME};
EOF

echo "PostgreSQL database configured successfully"

# Setup application directory and files
echo "[6/7] Setting up application..."
# Create application directory
sudo mkdir -p /opt/csye6225/webapp
sudo mkdir -p /var/log/csye6225

# Extract application files
sudo unzip -q /tmp/webapp.zip -d /opt/csye6225/webapp/
cd /opt/csye6225/webapp

# Create Python virtual environment
sudo python3 -m venv /opt/csye6225/webapp/venv

# Activate virtual environment and install dependencies
sudo /opt/csye6225/webapp/venv/bin/pip install --upgrade pip
if [ -f requirements.txt ]; then
    sudo /opt/csye6225/webapp/venv/bin/pip install -r requirements.txt
    echo "Python dependencies installed"
else
    echo "WARNING: requirements.txt not found"
fi

# Create .env file with database configuration (for application to read)
sudo tee /opt/csye6225/webapp/.env > /dev/null <<EOF
DB_HOST=${DB_HOST}
DB_PORT=5432
DB_NAME=${DB_NAME}
DB_USER=${DB_USERNAME}
DB_PASSWORD=${DB_PASSWORD}
APP_PORT=${APP_PORT}
EOF

# Set ownership to csye6225 user and group
sudo chown -R csye6225:csye6225 /opt/csye6225
sudo chown -R csye6225:csye6225 /var/log/csye6225
sudo chmod 600 /opt/csye6225/webapp/.env

echo "Application setup completed"

# Setup systemd service
echo "[7/7] Configuring systemd service..."
# Copy service file to systemd directory
sudo cp /tmp/webapp.service /etc/systemd/system/webapp.service

# Update service file with actual database credentials
sudo sed -i "s/DB_PASSWORD=.*/DB_PASSWORD=${DB_PASSWORD}/" /etc/systemd/system/webapp.service
sudo sed -i "s/DB_NAME=.*/DB_NAME=${DB_NAME}/" /etc/systemd/system/webapp.service
sudo sed -i "s/DB_USER=.*/DB_USER=${DB_USERNAME}/" /etc/systemd/system/webapp.service
sudo sed -i "s/APP_PORT=.*/APP_PORT=${APP_PORT}/" /etc/systemd/system/webapp.service

# Set correct permissions
sudo chmod 644 /etc/systemd/system/webapp.service

# Reload systemd daemon
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable webapp.service

echo "Systemd service configured and enabled"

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
echo "User: csye6225 (nologin)"
echo "Application directory: /opt/csye6225/webapp"
echo "Service: webapp.service (enabled)"
echo "Database: ${DB_NAME}"
echo "=========================================="