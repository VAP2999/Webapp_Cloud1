#!/bin/bash

# Exit on any error
set -e

# Exit on pipe failure
set -o pipefail

#=============================================================================
# Helper Functions
#=============================================================================
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_root() {
    if [ "$EUID" -ne 0 ]; then
        log_error "This script must be run as root or with sudo"
        exit 1
    fi
}

#=============================================================================
# Configuration Variables
#=============================================================================

# Load credentials from .env file
CREDS_FILE="${CREDS_FILE:-./db_credentials.env}"

if [ -f "$CREDS_FILE" ]; then
    source "$CREDS_FILE"
    log_info "Loaded credentials from $CREDS_FILE"
else
    log_error "Credentials file not found: $CREDS_FILE"
    log_error "Create $CREDS_FILE with DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, APP_DIR, APP_USER, APP_GROUP, APP_PORT"
    exit 1
fi

# Validate all required variables
REQUIRED_VARS=("DB_NAME" "DB_USER" "DB_PASSWORD" "DB_HOST" "DB_PORT" "APP_DIR" "APP_USER" "APP_GROUP" "APP_PORT")

for var in "${REQUIRED_VARS[@]}"; do
    if [ -z "${!var}" ]; then
        log_error "$var is required in $CREDS_FILE"
        exit 1
    fi
done

log_info "All required configuration variables loaded successfully"

#=============================================================================
# Main Script
#=============================================================================
main() {
    check_root
    
    log_info "Starting Application Setup for CSYE6225"
    echo "=============================================="
    
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    log_info "Script directory: ${SCRIPT_DIR}"
    
    # Step 1: Update Package Lists
    log_info "[1/9] Updating package lists..."
    apt update
    
    # Step 2: Upgrade System Packages
    log_info "[2/9] Upgrading system packages..."
    DEBIAN_FRONTEND=noninteractive apt upgrade -y
    
    # Step 3: Install PostgreSQL
    log_info "[3/9] Installing PostgreSQL..."
    apt install -y postgresql postgresql-contrib
    systemctl start postgresql
    systemctl enable postgresql
    
    log_info "Waiting for PostgreSQL to be ready..."
    sleep 5
    
    if systemctl is-active --quiet postgresql; then
        log_info "PostgreSQL is running successfully"
    else
        log_error "PostgreSQL failed to start"
        exit 1
    fi
    
    # Step 4: Create Application Database
    log_info "[4/9] Creating application database..."
    
    sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname = '${DB_NAME}'" | grep -q 1 || \
        sudo -u postgres psql -c "CREATE DATABASE ${DB_NAME};"
    
    sudo -u postgres psql -tc "SELECT 1 FROM pg_user WHERE usename = '${DB_USER}'" | grep -q 1 || \
        sudo -u postgres psql -c "CREATE USER ${DB_USER} WITH ENCRYPTED PASSWORD '${DB_PASSWORD}';"
    
    sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USER};"
    sudo -u postgres psql -d ${DB_NAME} -c "GRANT ALL ON SCHEMA public TO ${DB_USER};"
    
    log_info "Database created successfully"
    
    # Step 5: Create Application Linux Group
    log_info "[5/9] Creating application group..."
    
    if getent group ${APP_GROUP} > /dev/null 2>&1; then
        log_warn "Group ${APP_GROUP} already exists"
    else
        groupadd ${APP_GROUP}
        log_info "Group ${APP_GROUP} created"
    fi
    
    # Step 6: Create Application User Account
    log_info "[6/9] Creating application user..."
    
    if id -u ${APP_USER} > /dev/null 2>&1; then
        log_warn "User ${APP_USER} already exists"
    else
        useradd -r -g ${APP_GROUP} -s /bin/false ${APP_USER}
        log_info "User ${APP_USER} created"
    fi
    
    # Step 7: Deploy Application Files
    log_info "[7/9] Deploying application files..."
    
    mkdir -p ${APP_DIR}/logs
    
    if [ -d "${SCRIPT_DIR}/app" ]; then
        log_info "Copying app directory..."
        cp -r ${SCRIPT_DIR}/app ${APP_DIR}/
    else
        log_error "app directory not found in ${SCRIPT_DIR}"
        exit 1
    fi
    
    if [ -f "${SCRIPT_DIR}/requirements.txt" ]; then
        log_info "Copying requirements.txt..."
        cp ${SCRIPT_DIR}/requirements.txt ${APP_DIR}/
    else
        log_error "requirements.txt not found"
        exit 1
    fi
    
    # Copy optional files
    for item in tests alembic alembic.ini pytest.ini .env.example README.md; do
        if [ -e "${SCRIPT_DIR}/${item}" ]; then
            cp -r "${SCRIPT_DIR}/${item}" ${APP_DIR}/
            log_info "Copied ${item}"
        fi
    done
    
    log_info "Creating .env file..."
    cat > ${APP_DIR}/.env <<EOF
DB_NAME=${DB_NAME}
DB_USER=${DB_USER}
DB_PASSWORD=${DB_PASSWORD}
DB_HOST=${DB_HOST}
DB_PORT=${DB_PORT}
APP_PORT=${APP_PORT}
TESTING=false
EOF
    
    log_info "Installing Python and dependencies..."
    apt install -y python3 python3-pip python3-venv python3-dev build-essential libpq-dev
    
    if [ -d "${APP_DIR}/venv" ]; then
        log_warn "Virtual environment exists, removing..."
        rm -rf ${APP_DIR}/venv
    fi
    
    log_info "Creating Python virtual environment..."
    python3 -m venv ${APP_DIR}/venv
    
    log_info "Upgrading pip..."
    ${APP_DIR}/venv/bin/pip install --upgrade pip
    
    log_info "Installing Python dependencies..."
    ${APP_DIR}/venv/bin/pip install -r ${APP_DIR}/requirements.txt
    
    # Step 8: Set File Permissions
    log_info "[8/9] Setting file permissions..."
    
    chown -R ${APP_USER}:${APP_GROUP} ${APP_DIR}
    find ${APP_DIR} -type d -exec chmod 755 {} \;
    find ${APP_DIR} -type f -exec chmod 644 {} \;
    find ${APP_DIR} -type f -name "*.py" -exec chmod 755 {} \;
    
    if [ -d "${APP_DIR}/venv/bin" ]; then
        chmod -R 755 ${APP_DIR}/venv/bin/
    fi
    
    chmod 755 ${APP_DIR}/logs
    chmod 600 ${APP_DIR}/.env
    
    log_info "File permissions set successfully"
    
    # Step 9: Create Systemd Service
    log_info "[9/9] Creating systemd service..."
    
    cat > /etc/systemd/system/csye6225.service <<EOF
[Unit]
Description=CSYE6225 Web Application
After=network.target postgresql.service
Requires=postgresql.service

[Service]
Type=simple
User=${APP_USER}
Group=${APP_GROUP}
WorkingDirectory=${APP_DIR}
EnvironmentFile=${APP_DIR}/.env
ExecStart=${APP_DIR}/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port ${APP_PORT}
Restart=on-failure
RestartSec=5s
StandardOutput=append:${APP_DIR}/logs/app.log
StandardError=append:${APP_DIR}/logs/error.log

[Install]
WantedBy=multi-user.target
EOF

    systemctl daemon-reload
    systemctl enable csye6225.service
    
    log_info "Systemd service created and enabled"
    
    echo ""
    echo "=============================================="
    log_info "Application Setup Complete!"
    echo "=============================================="
    echo ""
    echo "Details:"
    echo "  Application Directory: ${APP_DIR}"
    echo "  Application User:      ${APP_USER}"
    echo "  Application Group:     ${APP_GROUP}"
    echo ""
    echo "To start the application:"
    echo "  systemctl start csye6225"
    echo ""
    echo "To check application status:"
    echo "  systemctl status csye6225"
    echo ""
    echo "To view application logs:"
    echo "  journalctl -u csye6225 -f"
    echo "  tail -f ${APP_DIR}/logs/app.log"
    echo ""
}

main "$@"