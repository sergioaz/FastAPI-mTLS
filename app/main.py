import ssl
import logging
from typing import Optional
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.security import HTTPBearer
from fastapi.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
import uvicorn
from cryptography import x509
from cryptography.hazmat.backends import default_backend
import socket

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Security scheme (optional, for API documentation)
security = HTTPBearer()

app = FastAPI(
    title="FastAPI with Mutual TLS",
    description="A FastAPI application demonstrating mutual TLS authentication",
    version="1.0.0"
)

class ClientCertificateInfo:
    """Class to store client certificate information"""
    def __init__(self, subject: str, serial_number: int, issuer: str, is_valid: bool):
        self.subject = subject
        self.serial_number = serial_number
        self.issuer = issuer
        self.is_valid = is_valid

def extract_client_cert_info(request: Request) -> Optional[ClientCertificateInfo]:
    """
    Extract client certificate information from the SSL connection.
    This works when the certificate is validated at the SSL/TLS layer.
    """
    try:
        # In a properly configured SSL context, the client cert will be available
        # through the SSL socket. However, FastAPI/Starlette doesn't directly expose this.
        # This is a simplified example - in production, you'd typically handle this
        # at the reverse proxy level (nginx, HAProxy) or with custom SSL socket handling.
        
        # For demonstration, we'll show how you would parse a certificate if available
        ssl_context = getattr(request.get("client"), "context", None)
        if ssl_context:
            # This is where you'd extract the actual certificate
            # In practice, this is usually done at the nginx/reverse proxy level
            logger.info("SSL context available for certificate extraction")
        
        return None
    except Exception as e:
        logger.error(f"Error extracting client certificate: {e}")
        return None

def validate_client_certificate(cert_data: bytes) -> ClientCertificateInfo:
    """
    Validate client certificate against our CA.
    In production, this should check:
    1. Certificate chain validity
    2. Certificate not revoked (CRL/OCSP)
    3. Certificate not expired
    4. Certificate issued by trusted CA
    """
    try:
        # Parse the certificate
        cert = x509.load_pem_x509_certificate(cert_data, default_backend())
        
        # Extract certificate information
        subject = cert.subject.rfc4514_string()
        serial_number = cert.serial_number
        issuer = cert.issuer.rfc4514_string()
        
        # Basic validation (in production, add more checks)
        is_valid = True  # Simplified for demo
        
        logger.info(f"Client certificate validated: {subject}")
        
        return ClientCertificateInfo(
            subject=subject,
            serial_number=serial_number,
            issuer=issuer,
            is_valid=is_valid
        )
    except Exception as e:
        logger.error(f"Certificate validation failed: {e}")
        raise HTTPException(status_code=401, detail="Invalid client certificate")

class MTLSMiddleware(BaseHTTPMiddleware):
    """
    Middleware to handle mutual TLS authentication.
    Note: This is a simplified example. In production, certificate validation
    should be done at the SSL/TLS layer or reverse proxy level.
    """
    
    async def dispatch(self, request: Request, call_next):
        # Check if this is an HTTPS request
        if request.url.scheme != "https":
            return JSONResponse(
                status_code=400,
                content={"detail": "HTTPS required for mutual TLS"}
            )
        
        # Extract client certificate info
        cert_info = extract_client_cert_info(request)
        
        # Store certificate info in request state for use in endpoints
        request.state.client_cert_info = cert_info
        
        # Log the request
        logger.info(f"mTLS request from {request.client.host if request.client else 'unknown'}")
        
        response = await call_next(request)
        return response

# Add the mTLS middleware
app.add_middleware(MTLSMiddleware)

def get_client_cert_info(request: Request) -> Optional[ClientCertificateInfo]:
    """Dependency to get client certificate information"""
    return getattr(request.state, 'client_cert_info', None)

@app.get("/")
async def root():
    """Public endpoint - no certificate required for demonstration"""
    return {
        "message": "FastAPI with Mutual TLS",
        "status": "Server is running",
        "note": "Use /secure endpoint for mTLS demonstration"
    }

@app.get("/secure")
async def secure_endpoint(
    request: Request,
    cert_info: Optional[ClientCertificateInfo] = Depends(get_client_cert_info)
):
    """
    Secure endpoint that requires client certificate authentication.
    In a real implementation, the certificate validation would be enforced
    at the SSL/TLS layer.
    """
    if not cert_info:
        # In production, this check would be done by the SSL layer
        logger.warning("Access attempt without valid client certificate")
        raise HTTPException(
            status_code=401, 
            detail="Valid client certificate required"
        )
    
    return {
        "message": "Access granted",
        "client_cert_subject": cert_info.subject,
        "client_cert_serial": cert_info.serial_number,
        "client_cert_issuer": cert_info.issuer,
        "timestamp": request.headers.get("date", "unknown")
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "fastapi-mtls"}

@app.get("/cert-info")
async def get_certificate_info(
    cert_info: Optional[ClientCertificateInfo] = Depends(get_client_cert_info)
):
    """Get information about the client certificate"""
    if not cert_info:
        return {"message": "No client certificate provided"}
    
    return {
        "certificate_subject": cert_info.subject,
        "certificate_serial_number": cert_info.serial_number,
        "certificate_issuer": cert_info.issuer,
        "certificate_valid": cert_info.is_valid
    }

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom exception handler for HTTP exceptions"""
    logger.error(f"HTTP Exception: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "path": str(request.url)}
    )

if __name__ == "__main__":
    # SSL configuration for uvicorn
    ssl_keyfile = "./certs/server/server-key.pem"
    ssl_certfile = "./certs/server/server-cert.pem"
    ssl_ca_certs = "./certs/ca/ca-cert.pem"
    
    # Create SSL context for mutual TLS
    ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    ssl_context.load_cert_chain(ssl_certfile, ssl_keyfile)
    ssl_context.load_verify_locations(ssl_ca_certs)
    ssl_context.verify_mode = ssl.CERT_REQUIRED  # Require client certificates
    
    logger.info("Starting FastAPI server with Mutual TLS...")
    logger.info(f"Server certificate: {ssl_certfile}")
    logger.info(f"CA certificate: {ssl_ca_certs}")
    
    # Run with uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8443,  # Standard HTTPS port for this demo
        ssl_keyfile=ssl_keyfile,
        ssl_certfile=ssl_certfile,
        ssl_ca_certs=ssl_ca_certs,
        ssl_cert_reqs=ssl.CERT_REQUIRED,  # Require client certificates
        reload=False,  # Disable reload when using SSL
        log_level="info"
    )
