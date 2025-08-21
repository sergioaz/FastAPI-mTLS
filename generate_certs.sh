#!/bin/bash

# Script to generate certificates for Mutual TLS
# Creates CA, server certificate, and client certificates

set -e

# Create directories
mkdir -p certs/{ca,server,client}

# Certificate configuration
COUNTRY="US"
STATE="CA"
CITY="San Francisco"
ORG="MyCompany"
OU="IT Department"
CA_CN="My Root CA"
SERVER_CN="localhost"
CLIENT_CN="client1"

echo "🔐 Generating certificates for Mutual TLS..."

# 1. Generate CA private key
echo "📄 Generating CA private key..."
openssl genrsa -out certs/ca/ca-key.pem 4096

# 2. Generate CA certificate
echo "📄 Generating CA certificate..."
openssl req -new -x509 -days 365 -key certs/ca/ca-key.pem -sha256 -out certs/ca/ca-cert.pem -subj "/C=${COUNTRY}/ST=${STATE}/L=${CITY}/O=${ORG}/OU=${OU}/CN=${CA_CN}"

# 3. Generate server private key
echo "📄 Generating server private key..."
openssl genrsa -out certs/server/server-key.pem 4096

# 4. Generate server certificate signing request
echo "📄 Generating server CSR..."
openssl req -subj "/C=${COUNTRY}/ST=${STATE}/L=${CITY}/O=${ORG}/OU=${OU}/CN=${SERVER_CN}" -sha256 -new -key certs/server/server-key.pem -out certs/server/server.csr

# 5. Create server certificate extensions
cat > certs/server/server-extensions.cnf << EOF
subjectAltName = @alt_names
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth

[alt_names]
DNS.1 = localhost
DNS.2 = *.localhost
IP.1 = 127.0.0.1
IP.2 = ::1
EOF

# 6. Generate server certificate signed by CA
echo "📄 Generating server certificate..."
openssl x509 -req -days 365 -in certs/server/server.csr -CA certs/ca/ca-cert.pem -CAkey certs/ca/ca-key.pem -out certs/server/server-cert.pem -extensions v3_req -extfile certs/server/server-extensions.cnf -CAcreateserial

# 7. Generate client private key
echo "📄 Generating client private key..."
openssl genrsa -out certs/client/client-key.pem 4096

# 8. Generate client certificate signing request
echo "📄 Generating client CSR..."
openssl req -subj "/C=${COUNTRY}/ST=${STATE}/L=${CITY}/O=${ORG}/OU=${OU}/CN=${CLIENT_CN}" -new -key certs/client/client-key.pem -out certs/client/client.csr

# 9. Create client certificate extensions
cat > certs/client/client-extensions.cnf << EOF
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = clientAuth
EOF

# 10. Generate client certificate signed by CA
echo "📄 Generating client certificate..."
openssl x509 -req -days 365 -in certs/client/client.csr -CA certs/ca/ca-cert.pem -CAkey certs/ca/ca-key.pem -out certs/client/client-cert.pem -extensions v3_req -extfile certs/client/client-extensions.cnf -CAcreateserial

# Clean up CSR files
rm certs/server/server.csr certs/client/client.csr

echo "✅ Certificates generated successfully!"
echo ""
echo "📁 Certificate files created:"
echo "   CA Certificate: certs/ca/ca-cert.pem"
echo "   CA Private Key: certs/ca/ca-key.pem"
echo "   Server Certificate: certs/server/server-cert.pem"
echo "   Server Private Key: certs/server/server-key.pem"
echo "   Client Certificate: certs/client/client-cert.pem"
echo "   Client Private Key: certs/client/client-key.pem"
echo ""
echo "🔒 Set appropriate permissions:"
echo "chmod 600 certs/*/\*-key.pem"
echo "chmod 644 certs/*/\*-cert.pem"
