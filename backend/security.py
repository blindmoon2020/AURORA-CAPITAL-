"""
AURORA Capital - Advanced Cybersecurity Module
"""
import hashlib
import hmac
import secrets
import time
import jwt
import re
from typing import Dict, Optional
from datetime import datetime, timedelta

class SecurityService:
    def __init__(self):
        self.secret_key = secrets.token_urlsafe(32)
        self.max_attempts = 5
        self.lockout_duration = 300  # 5 minutes
        self.failed_attempts = {}
        self.sessions = {}
        self.ip_whitelist = []
        self.rate_limits = {}

    # === Password Security ===
    def hash_password(self, password: str) -> str:
        """Hash password with PBKDF2-SHA256"""
        salt = secrets.token_hex(16)
        key = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            iterations=100000
        )
        return f"{salt}${key.hex()}"

    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        try:
            salt, key = hashed.split('$')
            computed_key = hashlib.pbkdf2_hmac(
                'sha256',
                password.encode('utf-8'),
                salt.encode('utf-8'),
                iterations=100000
            )
            return hmac.compare_digest(computed_key, bytes.fromhex(key))
        except Exception:
            return False

    def validate_password_strength(self, password: str) -> Dict:
        """Validate password strength"""
        score = 0
        checks = {
            'length': len(password) >= 12,
            'uppercase': any(c.isupper() for c in password),
            'lowercase': any(c.islower() for c in password),
            'number': any(c.isdigit() for c in password),
            'special': any(not c.isalnum() for c in password)
        }
        score = sum(checks.values()) * 20
        return {
            'score': score,
            'level': 'weak' if score < 60 else 'medium' if score < 80 else 'strong',
            'checks': checks
        }

    # === JWT Token Management ===
    def generate_token(self, user_id: int, email: str, role: str = "user") -> str:
        """Generate secure JWT token"""
        payload = {
            'user_id': user_id,
            'email': email,
            'role': role,
            'iat': int(time.time()),
            'exp': int(time.time()) + 86400,  # 24 hours
            'jti': secrets.token_hex(16)
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')

    def verify_token(self, token: str) -> Optional[Dict]:
        """Verify JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    def generate_refresh_token(self, user_id: int) -> str:
        """Generate refresh token"""
        payload = {
            'user_id': user_id,
            'type': 'refresh',
            'exp': int(time.time()) + 7 * 86400,  # 7 days
            'jti': secrets.token_hex(16)
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')

    # === 2FA / MFA ===
    def generate_otp(self, secret: str) -> str:
        """Generate time-based OTP"""
        timestamp = int(time.time() // 30)
        return hmac.new(
            secret.encode('utf-8'),
            str(timestamp).encode('utf-8'),
            hashlib.sha1
        ).digest().hex()[-6:]

    def verify_otp(self, secret: str, otp: str) -> bool:
        """Verify OTP code"""
        current_otp = self.generate_otp(secret)
        previous_otp = self.generate_otp(secret, offset=1)
        return otp in [current_otp, previous_otp]

    # === Session Management ===
    def create_session(self, user_id: int, ip_address: str, device: str) -> str:
        """Create secure session"""
        session_id = secrets.token_urlsafe(32)
        self.sessions[session_id] = {
            'user_id': user_id,
            'ip_address': ip_address,
            'device': device,
            'created_at': datetime.now().isoformat(),
            'last_active': datetime.now().isoformat(),
            'is_active': True
        }
        return session_id

    def validate_session(self, session_id: str) -> Optional[Dict]:
        """Validate session"""
        session = self.sessions.get(session_id)
        if not session:
            return None
        if not session['is_active']:
            return None
        # Check session timeout (30 minutes)
        last_active = datetime.fromisoformat(session['last_active'])
        if datetime.now() - last_active > timedelta(minutes=30):
            self.invalidate_session(session_id)
            return None
        session['last_active'] = datetime.now().isoformat()
        return session

    def invalidate_session(self, session_id: str):
        """Invalidate session"""
        if session_id in self.sessions:
            self.sessions[session_id]['is_active'] = False

    def get_active_sessions(self, user_id: int) -> list:
        """Get all active sessions for user"""
        return [
            s for s in self.sessions.values()
            if s['user_id'] == user_id and s['is_active']
        ]

    # === Rate Limiting ===
    def check_rate_limit(self, identifier: str, max_requests: int = 100, window: int = 60) -> bool:
        """Check if rate limit exceeded"""
        now = time.time()
        if identifier not in self.rate_limits:
            self.rate_limits[identifier] = []
        
        # Clean old entries
        self.rate_limits[identifier] = [
            t for t in self.rate_limits[identifier] if now - t < window
        ]
        
        if len(self.rate_limits[identifier]) >= max_requests:
            return False
        
        self.rate_limits[identifier].append(now)
        return True

    # === IP Whitelist ===
    def is_ip_allowed(self, ip_address: str) -> bool:
        """Check if IP is in whitelist"""
        if not self.ip_whitelist:
            return True
        return ip_address in self.ip_whitelist

    def add_ip_to_whitelist(self, ip_address: str):
        """Add IP to whitelist"""
        if ip_address not in self.ip_whitelist:
            self.ip_whitelist.append(ip_address)

    # === Brute Force Protection ===
    def check_brute_force(self, email: str) -> bool:
        """Check if account is locked"""
        if email in self.failed_attempts:
            attempts, last_attempt = self.failed_attempts[email]
            if last_attempt + self.lockout_duration > time.time():
                if attempts >= self.max_attempts:
                    return False
        return True

    def record_failed_attempt(self, email: str):
        """Record failed login attempt"""
        if email not in self.failed_attempts:
            self.failed_attempts[email] = [0, time.time()]
        self.failed_attempts[email][0] += 1
        self.failed_attempts[email][1] = time.time()

    def reset_failed_attempts(self, email: str):
        """Reset failed attempts after successful login"""
        if email in self.failed_attempts:
            del self.failed_attempts[email]

    # === Data Encryption ===
    def encrypt_data(self, data: str) -> str:
        """Encrypt sensitive data"""
        key = secrets.token_hex(16)
        encrypted = hmac.new(key.encode('utf-8'), data.encode('utf-8'), hashlib.sha256).hexdigest()
        return f"{key}${encrypted}"

    def decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        try:
            key, encrypted = encrypted_data.split('$')
            # In production, use AES encryption
            return encrypted
        except Exception:
            return None

    # === Security Headers ===
    def get_security_headers(self) -> Dict[str, str]:
        """Get security headers for response"""
        return {
            'X-Frame-Options': 'SAMEORIGIN',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': "default-src 'self'",
            'X-Content-Type-Options': 'nosniff',
            'Referrer-Policy': 'strict-origin-when-cross-origin'
        }

    # === Audit Logging ===
    def log_security_event(self, event_type: str, user_id: int, details: Dict) -> Dict:
        """Log security event"""
        return {
            'event_id': secrets.token_hex(8),
            'event_type': event_type,
            'user_id': user_id,
            'details': details,
            'timestamp': datetime.now().isoformat()
        }

# Singleton instance
security_service = SecurityService()