#!/usr/bin/env python3
"""
Alternative server configuration for running FastAPI with Mutual TLS.
This provides more control over SSL configuration and certificate handling.
"""

import ssl
import logging
import uvicorn
from main import app

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_ssl_context():
    """
    Create and configure SSL context for mutual TLS.
    This provides more granular control over SSL settings.
    """
    # Create SSL context for server authentication
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    
    # Load server certificate and private key
    try:
        context.load_cert_chain(
            certfile="./certs/server/server-cert.pem",
            keyfile="./certs/server/server-key.pem"
        )
        logger.info("✅ Server certificate loaded successfully")
    except Exception as e:
        logger.error(f"❌ Failed to load server certificate: {e}")
        raise
    
    # Load CA certificate for client verification
    try:
        context.load_verify_locations(cafile="./certs/ca/ca-cert.pem")
        logger.info("✅ CA certificate loaded successfully")
    except Exception as e:
        logger.error(f"❌ Failed to load CA certificate: {e}")
        raise
    
    # Configure client certificate requirements
    context.verify_mode = ssl.CERT_REQUIRED  # Require client certificates
    context.check_hostname = False  # Disable hostname checking for localhost testing
    
    # Security settings
    context.minimum_version = ssl.TLSVersion.TLSv1_2  # Minimum TLS version
    context.set_ciphers('HIGH:!aNULL:!eNULL:!EXPORT:!DES:!RC4:!MD5:!PSK:!SRP:!CAMELLIA')
    
    # Optional: Set up certificate verification callback for custom validation
    def verify_callback(conn, cert, errno, depth, ok):
        """
        Custom certificate verification callback.
        This allows for additional certificate validation logic.
        """
        if ok:
            logger.info(f"Certificate verification passed at depth {depth}")
            return True
        else:
            logger.warning(f"Certificate verification failed at depth {depth}: error {errno}")
            return False  # Reject invalid certificates
    
    # Note: Python's ssl module doesn't directly support verification callbacks
    # For advanced verification, you'd typically use a reverse proxy like nginx
    
    logger.info("🔒 SSL context configured for mutual TLS")
    return context

def run_server():
    """Run the FastAPI server with mutual TLS configuration."""
    
    logger.info("🚀 Starting FastAPI server with Mutual TLS")
    logger.info("📋 Server Configuration:")
    logger.info("   - Host: 0.0.0.0")
    logger.info("   - Port: 8443")
    logger.info("   - SSL/TLS: Enabled")
    logger.info("   - Client Certificate: Required")
    logger.info("   - Minimum TLS Version: 1.2")
    
    try:
        # Create SSL context
        ssl_context = create_ssl_context()
        
        # Run the server with uvicorn
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8443,
            ssl_keyfile="./certs/server/server-key.pem",
            ssl_certfile="./certs/server/server-cert.pem",
            ssl_ca_certs="./certs/ca/ca-cert.pem",
            ssl_cert_reqs=ssl.CERT_REQUIRED,
            reload=False,  # Disable reload in SSL mode
            access_log=True,
            log_level="info"
        )
        
    except FileNotFoundError as e:
        logger.error(f"❌ Certificate file not found: {e}")
        logger.error("💡 Please run './generate_certs.sh' to create certificates")
        exit(1)
    except PermissionError as e:
        logger.error(f"❌ Permission denied: {e}")
        logger.error("💡 Check file permissions for certificate files")
        exit(1)
    except Exception as e:
        logger.error(f"❌ Failed to start server: {e}")
        exit(1)

if __name__ == "__main__":
    run_server()
