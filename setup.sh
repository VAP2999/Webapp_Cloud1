#!/bin/bash

# Exit on any error
set -e

# Get the directory where the script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "[ERROR] This script must be run as root or with sudo"
    exit 1
fi

# Check if required files exist
if [ ! -f "webapp.zip" ]; then
    echo "[ERROR] webapp.zip not found in current directory"
    exit 1
fi

if [ ! -f ".env" ]; then
    echo "[ERROR] .env file not found in current directory"
    exit 1
fi

# Load environment variables from .env
source .env

# Validate required variables
if [ -z "$DB_NAME" ] || [ -z "$DB_USER" ] || [ -z "$DB_PASSWORD" ]; then
    echo "[ERROR] .env file must contain DB_NAME, DB_USER, and DB_PASSWORD"
    exit 1
fi

# Step 1: Update Package Lists
echo "-------[1/8] Updating package lists-------"
apt-get update -y

# Step 2: Upgrade System Packages
echo "-------[2/8] Upgrading system packages-------"
DEBIAN_FRONTEND=noninteractive apt-get upgrade -y

# Step 3: Install Database Management System
echo "-------[3/8] Installing PostgreSQL-------"
apt-get install -y postgresql postgresql-contrib

# Start and enable PostgreSQL
systemctl start postgresql
systemctl enable postgresql

echo "Waiting for PostgreSQL to be ready..."
sleep 5

if systemctl is-active --quiet postgresql; then
    echo "[SUCCESS] PostgreSQL is running"
else
    echo "[ERROR] PostgreSQL failed to start"
    exit 1
fi

# Step 4: Create Application Database
echo "-------[4/8] Creating application database-------"

# Create database if it doesn't exist
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname = '${DB_NAME}'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE DATABASE ${DB_NAME};"

# Create user if it doesn't exist
sudo -u postgres psql -tc "SELECT 1 FROM pg_user WHERE usename = '${DB_USER}'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE USER ${DB_USER} WITH ENCRYPTED PASSWORD '${DB_PASSWORD}';"

# Grant privileges
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USER};"
sudo -u postgres psql -d ${DB_NAME} -c "GRANT ALL ON SCHEMA public TO ${DB_USER};"

echo "[SUCCESS] Database '${DB_NAME}' and user '${DB_USER}' created"

# Step 5: Create Application Linux Group
echo "-------[5/8] Creating application group-------"
groupadd csye6225 || echo "Group csye6225 already exists"

# Step 6: Create Application User Account
echo "-------[6/8] Creating application user-------"
useradd -r -s /bin/false -g csye6225 csye6225 || echo "User csye6225 already exists"

# Step 7: Deploy Application Files
echo "-------[7/8] Deploying application files-------"

# Install unzip if not present
apt-get install -y unzip

# Create application directory
mkdir -p /opt/csye6225

# Unzip application to temp directory first
echo "Unzipping webapp.zip..."
unzip -o webapp.zip -d /tmp/webapp_temp/

# Check if there's a nested directory and move contents appropriately
NESTED_DIR=$(find /tmp/webapp_temp -mindepth 1 -maxdepth 1 -type d | head -n 1)
if [ -n "$NESTED_DIR" ]; then
    echo "Found nested directory, moving contents..."
    mv "$NESTED_DIR"/* /opt/csye6225/ 2>/dev/null || true
    mv "$NESTED_DIR"/.[!.]* /opt/csye6225/ 2>/dev/null || true
else
    echo "Moving extracted files..."
    mv /tmp/webapp_temp/* /opt/csye6225/ 2>/dev/null || true
    mv /tmp/webapp_temp/.[!.]* /opt/csye6225/ 2>/dev/null || true
fi

# Clean up temp directory
rm -rf /tmp/webapp_temp

# Copy .env file to application directory
echo "Copying .env file..."
cp .env /opt/csye6225/

# Install Python and dependencies
echo "Installing Python and dependencies..."
apt-get install -y python3 python3-pip python3-venv python3-dev build-essential libpq-dev

# Create virtual environment
echo "Creating Python virtual environment..."
cd /opt/csye6225
python3 -m venv venv

# Upgrade pip
echo "Upgrading pip..."
./venv/bin/pip install --upgrade pip

# Install Python dependencies
echo "Installing Python dependencies..."
if [ -f "requirements.txt" ]; then
    ./venv/bin/pip install -r requirements.txt
else
    echo "[ERROR] requirements.txt not found in /opt/csye6225"
    exit 1
fi

# Step 8: Set File Permissions
echo "-------[8/8] Setting file permissions-------"

# Set ownership
chown -R csye6225:csye6225 /opt/csye6225

# Set permissions
chmod -R 750 /opt/csye6225

# Make virtual environment binaries executable
chmod -R 755 /opt/csye6225/venv/bin/

echo "[SUCCESS] File permissions set"

# Start the Application
echo "-------Starting the Application-------"

# Get APP_PORT from .env or default to 8080
APP_PORT=${APP_PORT:-8080}

# Start the application in the background as csye6225 user
cd /opt/csye6225
nohup sudo -u csye6225 ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port ${APP_PORT} > /opt/csye6225/app.log 2>&1 &

# Wait a moment for the app to start
sleep 3

# Check if the app is running
if pgrep -f "uvicorn app.main:app" > /dev/null; then
    echo ""
    echo "=============================================="
    echo "    Application Setup Complete!"
    echo "=============================================="
    echo ""
    echo "[SUCCESS] Application is running on port ${APP_PORT}"
    echo ""
    echo "Details:"
    echo "  - Application Directory: /opt/csye6225"
    echo "  - Application User: csye6225"
    echo "  - Application Group: csye6225"
    echo "  - Database: ${DB_NAME}"
    echo "  - Port: ${APP_PORT}"
    echo ""
    echo "Verification Commands:"
    echo "  - Check app status: ps aux | grep uvicorn"
    echo "  - View logs: tail -f /opt/csye6225/app.log"
    echo "  - Test health: curl http://localhost:${APP_PORT}/healthz"
    echo "  - Check user: id csye6225"
    echo ""
else
    echo "[ERROR] Application failed to start. Check logs: cat /opt/csye6225/app.log"
    exit 1
fi