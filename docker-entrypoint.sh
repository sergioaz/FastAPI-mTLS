#!/bin/bash

set -e

echo "🐳 Starting FastAPI mTLS container..."

# Verify certificate files exist
CERT_DIR="/app/certs"
REQUIRED_FILES=(
    "$CERT_DIR/ca/ca-cert.pem"
    "$CERT_DIR/server/server-cert.pem"
    "$CERT_DIR/server/server-key.pem"
    "$CERT_DIR/client/client-cert.pem"
    "$CERT_DIR/client/client-key.pem"
)

echo "🔍 Checking certificate files..."
for file in "${REQUIRED_FILES[@]}"; do
    if [[ ! -f "$file" ]]; then
        echo "❌ Error: Certificate file not found: $file"
        echo "💡 Please ensure certificates are mounted to /app/certs"
        exit 1
    else
        echo "✅ Found: $file"
    fi
done

# Check certificate permissions
echo "🔒 Checking certificate permissions..."
find "$CERT_DIR" -name "*-key.pem" -exec chmod 600 {} \;
find "$CERT_DIR" -name "*-cert.pem" -exec chmod 644 {} \;

# Validate certificate chain
echo "🔐 Validating certificate chain..."
if openssl verify -CAfile "$CERT_DIR/ca/ca-cert.pem" "$CERT_DIR/server/server-cert.pem" > /dev/null 2>&1; then
    echo "✅ Server certificate validation successful"
else
    echo "⚠️ Warning: Server certificate validation failed"
fi

if openssl verify -CAfile "$CERT_DIR/ca/ca-cert.pem" "$CERT_DIR/client/client-cert.pem" > /dev/null 2>&1; then
    echo "✅ Client certificate validation successful"
else
    echo "⚠️ Warning: Client certificate validation failed"
fi

# Check certificate expiration
echo "📅 Checking certificate expiration..."
SERVER_EXPIRY=$(openssl x509 -in "$CERT_DIR/server/server-cert.pem" -noout -enddate | cut -d= -f2)
CLIENT_EXPIRY=$(openssl x509 -in "$CERT_DIR/client/client-cert.pem" -noout -enddate | cut -d= -f2)
CA_EXPIRY=$(openssl x509 -in "$CERT_DIR/ca/ca-cert.pem" -noout -enddate | cut -d= -f2)

echo "   Server certificate expires: $SERVER_EXPIRY"
echo "   Client certificate expires: $CLIENT_EXPIRY"
echo "   CA certificate expires: $CA_EXPIRY"

# Display certificate information
echo "📜 Certificate information:"
echo "   Server Subject: $(openssl x509 -in "$CERT_DIR/server/server-cert.pem" -noout -subject | cut -d= -f2-)"
echo "   Client Subject: $(openssl x509 -in "$CERT_DIR/client/client-cert.pem" -noout -subject | cut -d= -f2-)"
echo "   CA Subject: $(openssl x509 -in "$CERT_DIR/ca/ca-cert.pem" -noout -subject | cut -d= -f2-)"

echo "🚀 Starting FastAPI application with mTLS..."

# Execute the main command
exec "$@"
