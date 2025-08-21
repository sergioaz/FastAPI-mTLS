#!/usr/bin/env python3
"""
Client example for making requests to a FastAPI server with Mutual TLS.
Demonstrates how to use client certificates for authentication.
"""

import ssl
import requests
import logging
from typing import Optional
import urllib3
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context

# Disable SSL warnings for self-signed certificates (development only)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MTLSAdapter(HTTPAdapter):
    """
    Custom HTTPAdapter for configuring mutual TLS with specific SSL settings.
    """
    
    def __init__(self, cert_file: str, key_file: str, ca_file: str, **kwargs):
        self.cert_file = cert_file
        self.key_file = key_file
        self.ca_file = ca_file
        super().__init__(**kwargs)
    
    def init_poolmanager(self, *args, **kwargs):
        """Initialize the pool manager with custom SSL context."""
        # Create custom SSL context
        context = create_urllib3_context()
        
        # Load client certificate and key
        context.load_cert_chain(self.cert_file, self.key_file)
        
        # Load CA certificate
        context.load_verify_locations(self.ca_file)
        
        # Configure SSL settings
        context.check_hostname = False  # For localhost testing
        context.verify_mode = ssl.CERT_REQUIRED
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        
        kwargs['ssl_context'] = context
        return super().init_poolmanager(*args, **kwargs)

class MTLSClient:
    """
    Client class for making requests to mTLS-enabled FastAPI servers.
    """
    
    def __init__(self, 
                 base_url: str,
                 cert_file: str,
                 key_file: str, 
                 ca_file: str,
                 verify_ssl: bool = True):
        """
        Initialize the mTLS client.
        
        Args:
            base_url: Base URL of the FastAPI server
            cert_file: Path to client certificate file
            key_file: Path to client private key file
            ca_file: Path to CA certificate file
            verify_ssl: Whether to verify SSL certificates
        """
        self.base_url = base_url.rstrip('/')
        self.cert_file = cert_file
        self.key_file = key_file
        self.ca_file = ca_file
        self.verify_ssl = verify_ssl
        
        # Create session with custom SSL configuration
        self.session = requests.Session()
        
        # Mount the custom adapter
        adapter = MTLSAdapter(cert_file, key_file, ca_file)
        self.session.mount('https://', adapter)
        
        # Configure certificate verification
        if verify_ssl:
            self.session.verify = ca_file
        else:
            self.session.verify = False
        
        logger.info(f"🔐 mTLS Client initialized for {base_url}")
        logger.info(f"   Client cert: {cert_file}")
        logger.info(f"   Client key: {key_file}")
        logger.info(f"   CA cert: {ca_file}")
    
    def get(self, endpoint: str, **kwargs) -> requests.Response:
        """Make a GET request to the specified endpoint."""
        url = f"{self.base_url}{endpoint}"
        logger.info(f"📤 GET {url}")
        
        try:
            response = self.session.get(url, **kwargs)
            logger.info(f"📥 Response: {response.status_code}")
            return response
        except Exception as e:
            logger.error(f"❌ Request failed: {e}")
            raise
    
    def post(self, endpoint: str, **kwargs) -> requests.Response:
        """Make a POST request to the specified endpoint."""
        url = f"{self.base_url}{endpoint}"
        logger.info(f"📤 POST {url}")
        
        try:
            response = self.session.post(url, **kwargs)
            logger.info(f"📥 Response: {response.status_code}")
            return response
        except Exception as e:
            logger.error(f"❌ Request failed: {e}")
            raise
    
    def test_connection(self) -> bool:
        """Test the connection to the mTLS server."""
        try:
            response = self.get("/health")
            if response.status_code == 200:
                logger.info("✅ mTLS connection test successful")
                return True
            else:
                logger.error(f"❌ Connection test failed: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Connection test failed: {e}")
            return False

def simple_client_example():
    """
    Simple example using requests library directly.
    This is a more straightforward approach for basic use cases.
    """
    logger.info("🧪 Running simple client example...")
    
    # Certificate paths
    cert_file = "./certs/client/client-cert.pem"
    key_file = "./certs/client/client-key.pem"
    ca_file = "./certs/ca/ca-cert.pem"
    
    # Server URL
    base_url = "https://localhost:8443"
    
    try:
        # Make a simple request with client certificate
        response = requests.get(
            f"{base_url}/",
            cert=(cert_file, key_file),  # Client certificate and key
            verify=ca_file,  # CA certificate for server verification
            timeout=10
        )
        
        logger.info(f"✅ Response status: {response.status_code}")
        logger.info(f"📄 Response body: {response.json()}")
        
        # Test secure endpoint
        response = requests.get(
            f"{base_url}/secure",
            cert=(cert_file, key_file),
            verify=ca_file,
            timeout=10
        )
        
        logger.info(f"✅ Secure endpoint status: {response.status_code}")
        logger.info(f"📄 Secure response: {response.json()}")
        
    except requests.exceptions.SSLError as e:
        logger.error(f"❌ SSL Error: {e}")
    except requests.exceptions.ConnectionError as e:
        logger.error(f"❌ Connection Error: {e}")
    except Exception as e:
        logger.error(f"❌ Error: {e}")

def advanced_client_example():
    """
    Advanced example using the custom MTLSClient class.
    This provides more control and reusability.
    """
    logger.info("🧪 Running advanced client example...")
    
    # Certificate paths
    cert_file = "./certs/client/client-cert.pem"
    key_file = "./certs/client/client-key.pem"
    ca_file = "./certs/ca/ca-cert.pem"
    
    # Server URL
    base_url = "https://localhost:8443"
    
    try:
        # Create mTLS client
        client = MTLSClient(
            base_url=base_url,
            cert_file=cert_file,
            key_file=key_file,
            ca_file=ca_file,
            verify_ssl=True
        )
        
        # Test connection
        if not client.test_connection():
            logger.error("❌ Connection test failed, exiting")
            return
        
        # Test various endpoints
        endpoints = ["/", "/health", "/cert-info", "/secure"]
        
        for endpoint in endpoints:
            try:
                response = client.get(endpoint)
                if response.status_code == 200:
                    logger.info(f"✅ {endpoint}: {response.json()}")
                else:
                    logger.warning(f"⚠️  {endpoint}: HTTP {response.status_code}")
            except Exception as e:
                logger.error(f"❌ {endpoint}: {e}")
    
    except Exception as e:
        logger.error(f"❌ Advanced client example failed: {e}")

def curl_examples():
    """
    Print equivalent curl commands for testing.
    """
    logger.info("🌐 Equivalent curl commands:")
    
    print("\n# Test root endpoint:")
    print("curl -k --cert ./certs/client/client-cert.pem --key ./certs/client/client-key.pem https://localhost:8443/")
    
    print("\n# Test health endpoint:")
    print("curl -k --cert ./certs/client/client-cert.pem --key ./certs/client/client-key.pem https://localhost:8443/health")
    
    print("\n# Test secure endpoint:")
    print("curl -k --cert ./certs/client/client-cert.pem --key ./certs/client/client-key.pem https://localhost:8443/secure")
    
    print("\n# Test with CA verification (more secure):")
    print("curl --cacert ./certs/ca/ca-cert.pem --cert ./certs/client/client-cert.pem --key ./certs/client/client-key.pem https://localhost:8443/secure")
    
    print("\n# Test certificate info:")
    print("curl -k --cert ./certs/client/client-cert.pem --key ./certs/client/client-key.pem https://localhost:8443/cert-info")

if __name__ == "__main__":
    logger.info("🚀 Starting mTLS client examples")
    
    # Run examples
    simple_client_example()
    print("\n" + "="*50 + "\n")
    advanced_client_example()
    print("\n" + "="*50 + "\n")
    curl_examples()
    
    logger.info("✅ Client examples completed")
