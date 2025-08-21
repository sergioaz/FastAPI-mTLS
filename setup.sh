#!/bin/bash

set -e

echo "🚀 FastAPI mTLS Setup Script"
echo "============================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is required but not installed."
    exit 1
fi

print_status "Python 3 found: $(python3 --version)"

# Check if OpenSSL is installed
if ! command -v openssl &> /dev/null; then
    print_error "OpenSSL is required but not installed."
    exit 1
fi

print_status "OpenSSL found: $(openssl version)"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating Python virtual environment..."
    python3 -m venv venv
    print_status "Virtual environment created"
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate
print_status "Virtual environment activated"

# Install Python dependencies
echo "📚 Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
print_status "Dependencies installed"

# Make certificate generation script executable
chmod +x generate_certs.sh

# Generate certificates if they don't exist
if [ ! -d "certs" ] || [ ! -f "certs/ca/ca-cert.pem" ]; then
    echo "🔐 Generating mTLS certificates..."
    ./generate_certs.sh
    print_status "Certificates generated"
else
    print_warning "Certificates already exist. Skipping generation."
    
    # Check if certificates are expiring soon (within 30 days)
    if command -v openssl &> /dev/null; then
        expiry_date=$(openssl x509 -in certs/server/server-cert.pem -noout -enddate | cut -d= -f2)
        expiry_epoch=$(date -d "$expiry_date" +%s)
        current_epoch=$(date +%s)
        days_until_expiry=$(( (expiry_epoch - current_epoch) / 86400 ))
        
        if [ $days_until_expiry -lt 30 ]; then
            print_warning "Server certificate expires in $days_until_expiry days. Consider regenerating."
        else
            print_status "Certificate expires in $days_until_expiry days"
        fi
    fi
fi

# Set proper certificate permissions
echo "🔒 Setting certificate permissions..."
find certs -name "*-key.pem" -exec chmod 600 {} \;
find certs -name "*-cert.pem" -exec chmod 644 {} \;
print_status "Certificate permissions set"

# Make other scripts executable
chmod +x docker-entrypoint.sh

print_status "Setup completed successfully!"
echo ""
echo "🎯 Next Steps:"
echo "1. Start the server: python server.py"
echo "2. Test with client: python client.py"
echo "3. Or use Docker: docker-compose up --build"
echo ""
echo "📖 For more information, see README.md"

# Optionally start the server
read -p "Would you like to start the FastAPI server now? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🚀 Starting FastAPI server with mTLS..."
    python server.py
fi
