"""AURORA CAPITAL — Enterprise-Grade Authentication System
Features: JWT + 2FA + Anti-Phishing + MFA + Security Levels"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import hashlib
import secrets
import json
import re
import random

# ============ SECURITY LEVELS ============

class SecurityTier:
    RETAIL = "RETAIL"
    PREMIUM = "PREMIUM"
    INSTITUTIONAL = "INSTITUTIONAL"
    ENTERPRISE = "ENTERPRISE"

class KYCLevel:
    UNVERIFIED = "UNVERIFIED"
    BASIC = "BASIC"          # Email + Phone
    STANDARD = "STANDARD"    # + Government ID
    ENHANCED = "ENHANCED"    # + Proof of address + Biometric
    PROFESSIONAL = "PROFESSIONAL"  # + Financial statements

class RiskLevel:
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"

class AccountStatus:
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"
    PENDING = "PENDING"
    CLOSED = "CLOSED"

# ============ USER MODEL ============

class User:
    def __init__(self, user_id: str, email: str, password_hash: str,
                 full_name: str = "", phone: str = "", 
                 risk_profile: str = "MODERATE",
                 kyc_level: str = "UNVERIFIED",
                 security_tier: str = "RETAIL",
                 risk_level: str = "LOW",
                 account_status: str = "PENDING",
                 created_at: datetime = None):
        self.user_id = user_id
        self.email = email
        self.password_hash = password_hash
        self.full_name = full_name
        self.phone = phone
        self.risk_profile = risk_profile
        self.kyc_level = kyc_level
        self.security_tier = security_tier
        self.risk_level = risk_level
        self.account_status = account_status
        self.created_at = created_at or datetime.now()
        self.last_login: Optional[datetime] = None
        self.last_login_ip: Optional[str] = None
        self.last_login_device: Optional[str] = None
        self.login_attempts: int = 0
        self.failed_attempts: int = 0
        self.locked_until: Optional[datetime] = None
        self.two_factor_enabled: bool = False
        self.two_factor_secret: Optional[str] = None
        self.two_factor_backup_codes: List[str] = []
        self.anti_phishing_code: Optional[str] = None
        self.preferences: Dict[str, Any] = {
            "language": "en",
            "theme": "dark",
            "currency": "USD",
            "notifications": True,
            "watchlist": [],
            "alerts": [],
            "chart_type": "candlestick",
            "timeframe": "1D"
        }
        self.trades: List[Dict] = []
        self.assessment: Optional[Dict] = None
        self.security_events: List[Dict] = []
        self.kyc_documents: Dict[str, str] = {}
        self.biometric_verified: bool = False
        self.address_verified: bool = False

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "email": self.email,
            "full_name": self.full_name,
            "phone": self.phone,
            "risk_profile": self.risk_profile,
            "kyc_level": self.kyc_level,
            "security_tier": self.security_tier,
            "risk_level": self.risk_level,
            "account_status": self.account_status,
            "created_at": self.created_at.isoformat(),
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "last_login_ip": self.last_login_ip,
            "last_login_device": self.last_login_device,
            "login_attempts": self.login_attempts,
            "failed_attempts": self.failed_attempts,
            "locked_until": self.locked_until.isoformat() if self.locked_until else None,
            "two_factor_enabled": self.two_factor_enabled,
            "two_factor_backup_codes": self.two_factor_backup_codes,
            "anti_phishing_code": self.anti_phishing_code,
            "preferences": self.preferences,
            "trades": self.trades,
            "assessment": self.assessment,
            "security_events": self.security_events,
            "kyc_documents": self.kyc_documents,
            "biometric_verified": self.biometric_verified,
            "address_verified": self.address_verified
        }

    def to_public_dict(self):
        return {
            "user_id": self.user_id,
            "email": self.email,
            "full_name": self.full_name,
            "phone": self.phone,
            "risk_profile": self.risk_profile,
            "kyc_level": self.kyc_level,
            "security_tier": self.security_tier,
            "risk_level": self.risk_level,
            "account_status": self.account_status,
            "created_at": self.created_at.isoformat(),
            "two_factor_enabled": self.two_factor_enabled,
            "anti_phishing_code": self.anti_phishing_code,
            "preferences": self.preferences
        }

    def add_security_event(self, event_type: str, details: str, ip: str = "unknown"):
        event = {
            "event": event_type,
            "details": details,
            "ip": ip,
            "timestamp": datetime.now().isoformat()
        }
        self.security_events.append(event)
        # Keep only last 100 events
        if len(self.security_events) > 100:
            self.security_events = self.security_events[-100:]

# ============ 2FA MANAGER ============

class TwoFactorManager:
    """TOTP-based Two-Factor Authentication"""
    
    def generate_secret(self) -> str:
        """Generate TOTP secret key"""
        return secrets.token_urlsafe(20)
    
    def generate_backup_codes(self, count: int = 10) -> List[str]:
        """Generate backup codes"""
        return [secrets.token_hex(4) for _ in range(count)]
    
    def generate_otp(self, secret: str, time_step: int = 30) -> str:
        """Generate one-time password (simplified TOTP)"""
        timestamp = int(datetime.now().timestamp()) // time_step
        data = f"{secret}{timestamp}".encode()
        hmac = hashlib.sha1(data).hexdigest()
        # Take last 6 chars as 6-digit code
        return hmac[-6:]
    
    def verify_otp(self, secret: str, otp: str, time_step: int = 30) -> bool:
        """Verify one-time password"""
        current = self.generate_otp(secret, time_step)
        # Allow current and previous time step
        prev_timestamp = (int(datetime.now().timestamp()) // time_step) - 1
        prev_data = f"{secret}{prev_timestamp}".encode()
        prev_hmac = hashlib.sha1(prev_data).hexdigest()
        return otp == current[-6:] or otp == prev_hmac[-6:]
    
    def generate_anti_phishing_code(self, email: str) -> str:
        """Generate anti-phishing code based on email"""
        email_hash = hashlib.sha256(email.encode()).hexdigest()
        return email_hash[:4].upper()

# ============ JWT MANAGER ============

class JWTManager:
    def __init__(self, secret_key: str = None):
        self.secret_key = secret_key or secrets.token_urlsafe(32)
        self.access_token_expiry_hours = 1
        self.refresh_token_expiry_days = 30

    def generate_access_token(self, user: User) -> str:
        payload = {
            "user_id": user.user_id,
            "email": user.email,
            "type": "access",
            "iat": datetime.now().isoformat(),
            "exp": (datetime.now() + timedelta(hours=self.access_token_expiry_hours)).isoformat(),
            "kyc_level": user.kyc_level,
            "security_tier": user.security_tier,
            "risk_level": user.risk_level
        }
        token_data = json.dumps(payload)
        signature = hashlib.sha256(f"{token_data}{self.secret_key}".encode()).hexdigest()
        return f"{token_data}:{signature}"
    
    def generate_refresh_token(self, user: User) -> str:
        payload = {
            "user_id": user.user_id,
            "type": "refresh",
            "iat": datetime.now().isoformat(),
            "exp": (datetime.now() + timedelta(days=self.refresh_token_expiry_days)).isoformat()
        }
        token_data = json.dumps(payload)
        signature = hashlib.sha256(f"{token_data}{self.secret_key}".encode()).hexdigest()
        return f"{token_data}:{signature}"
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            token_data, signature = token.rsplit(":", 1)
            expected_sig = hashlib.sha256(f"{token_data}{self.secret_key}".encode()).hexdigest()
            if signature != expected_sig:
                return None
            payload = json.loads(token_data)
            exp = datetime.fromisoformat(payload["exp"])
            if datetime.now() > exp:
                return None
            return payload
        except Exception:
            return None

# ============ USER REPOSITORY ============

class UserRepository:
    def __init__(self):
        self.users: Dict[str, User] = {}
    
    def create_user(self, email: str, password: str, full_name: str = "", phone: str = "") -> User:
        user_id = secrets.token_hex(8)
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        user = User(user_id, email, password_hash, full_name, phone)
        # Generate anti-phishing code
        user.anti_phishing_code = TwoFactorManager().generate_anti_phishing_code(email)
        # Add security event
        user.add_security_event("user_created", f"User registered: {email}")
        self.users[user_id] = user
        return user
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        for user in self.users.values():
            if user.email == email:
                return user
        return None
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)
    
    def delete_user(self, user_id: str) -> bool:
        if user_id in self.users:
            del self.users[user_id]
            return True
        return False
    
    def get_all_users(self) -> List[User]:
        return list(self.users.values())

# ============ AUTH MANAGER ============

class AuthManager:
    def __init__(self):
        self.jwt = JWTManager()
        self.repo = UserRepository()
        self.totp = TwoFactorManager()
    
    # === REGISTRATION ===
    
    def register(self, email: str, password: str, full_name: str = "", phone: str = "") -> Dict[str, Any]:
        """Register new user with full security setup"""
        # Validate email
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            return {"success": False, "error": "Invalid email format"}
        
        # Validate password strength
        if len(password) < 8:
            return {"success": False, "error": "Password must be at least 8 characters"}
        if not re.search(r"[A-Z]", password):
            return {"success": False, "error": "Password must contain uppercase letter"}
        if not re.search(r"[0-9]", password):
            return {"success": False, "error": "Password must contain number"}
        if not re.search(r"[!@#$%^&*]", password):
            return {"success": False, "error": "Password must contain special character"}
        
        # Check if email exists
        if self.repo.get_user_by_email(email):
            return {"success": False, "error": "Email already registered"}
        
        # Create user
        user = self.repo.create_user(email, password, full_name, phone)
        
        # Generate tokens
        access_token = self.jwt.generate_access_token(user)
        refresh_token = self.jwt.generate_refresh_token(user)
        
        return {
            "success": True,
            "message": "Registration successful. Please verify your email.",
            "user": user.to_public_dict(),
            "access_token": access_token,
            "refresh_token": refresh_token
        }
    
    # === LOGIN ===
    
    def login(self, email: str, password: str, ip: str = "unknown") -> Dict[str, Any]:
        """Login with security checks"""
        user = self.repo.get_user_by_email(email)
        
        if not user:
            return {"success": False, "error": "User not found"}
        
        # Check if account is locked
        if user.locked_until and datetime.now() < user.locked_until:
            remaining = int((user.locked_until - datetime.now()).total_seconds() / 60)
            return {"success": False, "error": f"Account locked. Try again in {remaining} minutes."}
        
        # Check if account is suspended
        if user.account_status == AccountStatus.SUSPENDED:
            return {"success": False, "error": "Account suspended. Contact support."}
        
        # Verify password
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if password_hash != user.password_hash:
            user.failed_attempts += 1
            user.add_security_event("login_failed", f"Failed login attempt: {email}", ip)
            
            # Lock account after 5 failed attempts
            if user.failed_attempts >= 5:
                user.locked_until = datetime.now() + timedelta(minutes=15)
                user.add_security_event("account_locked", "Account locked after 5 failed attempts", ip)
                return {"success": False, "error": "Account locked for 15 minutes"}
            
            return {"success": False, "error": "Invalid password"}
        
        # Reset failed attempts
        user.failed_attempts = 0
        user.login_attempts += 1
        user.last_login = datetime.now()
        user.last_login_ip = ip
        user.add_security_event("login_success", f"Successful login: {email}", ip)
        
        # If 2FA is enabled, return 2FA challenge
        if user.two_factor_enabled:
            otp = self.totp.generate_otp(user.two_factor_secret)
            return {
                "success": True,
                "two_factor_required": True,
                "two_factor_secret": user.two_factor_secret,
                "anti_phishing_code": user.anti_phishing_code,
                "message": "Enter the 6-digit code from your authenticator app"
            }
        
        # Generate tokens
        access_token = self.jwt.generate_access_token(user)
        refresh_token = self.jwt.generate_refresh_token(user)
        
        return {
            "success": True,
            "user": user.to_public_dict(),
            "access_token": access_token,
            "refresh_token": refresh_token
        }
    
    # === 2FA SETUP ===
    
    def enable_2fa(self, user_id: str) -> Dict[str, Any]:
        """Enable two-factor authentication"""
        user = self.repo.get_user_by_id(user_id)
        if not user:
            return {"success": False, "error": "User not found"}
        
        secret = self.totp.generate_secret()
        backup_codes = self.totp.generate_backup_codes(10)
        
        user.two_factor_enabled = True
        user.two_factor_secret = secret
        user.two_factor_backup_codes = backup_codes
        user.add_security_event("2fa_enabled", "Two-factor authentication enabled")
        
        return {
            "success": True,
            "secret": secret,
            "backup_codes": backup_codes,
            "message": "Scan this QR code with your authenticator app and enter the backup codes"
        }
    
    def verify_2fa(self, user_id: str, otp: str) -> Dict[str, Any]:
        """Verify 2FA code"""
        user = self.repo.get_user_by_id(user_id)
        if not user:
            return {"success": False, "error": "User not found"}
        
        if not user.two_factor_enabled:
            return {"success": False, "error": "2FA not enabled"}
        
        # Try OTP
        if self.totp.verify_otp(user.two_factor_secret, otp):
            user.add_security_event("2fa_verified", "2FA code verified successfully")
            access_token = self.jwt.generate_access_token(user)
            refresh_token = self.jwt.generate_refresh_token(user)
            return {
                "success": True,
                "user": user.to_public_dict(),
                "access_token": access_token,
                "refresh_token": refresh_token
            }
        
        # Try backup code
        if otp in user.two_factor_backup_codes:
            user.two_factor_backup_codes.remove(otp)
            user.add_security_event("2fa_backup_used", "Backup code used")
            access_token = self.jwt.generate_access_token(user)
            refresh_token = self.jwt.generate_refresh_token(user)
            return {
                "success": True,
                "user": user.to_public_dict(),
                "access_token": access_token,
                "refresh_token": refresh_token,
                "backup_codes_remaining": len(user.two_factor_backup_codes)
            }
        
        user.add_security_event("2fa_failed", "Invalid 2FA code")
        return {"success": False, "error": "Invalid code"}
    
    def disable_2fa(self, user_id: str, password: str) -> Dict[str, Any]:
        """Disable 2FA (requires password)"""
        user = self.repo.get_user_by_id(user_id)
        if not user:
            return {"success": False, "error": "User not found"}
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if password_hash != user.password_hash:
            return {"success": False, "error": "Invalid password"}
        
        user.two_factor_enabled = False
        user.two_factor_secret = None
        user.two_factor_backup_codes = []
        user.add_security_event("2fa_disabled", "Two-factor authentication disabled")
        
        return {"success": True, "message": "2FA disabled"}
    
    # === KYC VERIFICATION ===
    
    def verify_kyc(self, user_id: str, document_type: str, document_number: str) -> Dict[str, Any]:
        """Verify KYC document"""
        user = self.repo.get_user_by_id(user_id)
        if not user:
            return {"success": False, "error": "User not found"}
        
        user.kyc_documents[document_type] = document_number
        user.add_security_event("kyc_submitted", f"KYC document submitted: {document_type}")
        
        # Upgrade KYC level
        doc_count = len(user.kyc_documents)
        if doc_count >= 1:
            user.kyc_level = KYCLevel.BASIC
        elif doc_count >= 2:
            user.kyc_level = KYCLevel.STANDARD
        elif doc_count >= 3:
            user.kyc_level = KYCLevel.ENHANCED
        elif doc_count >= 4:
            user.kyc_level = KYCLevel.PROFESSIONAL
        
        return {
            "success": True,
            "kyc_level": user.kyc_level,
            "documents": user.kyc_documents
        }
    
    # === SECURITY ===
    
    def update_preferences(self, user_id: str, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Update user preferences"""
        user = self.repo.get_user_by_id(user_id)
        if not user:
            return {"success": False, "error": "User not found"}
        user.preferences.update(preferences)
        return {"success": True, "preferences": user.preferences}
    
    def get_security_events(self, user_id: str) -> Dict[str, Any]:
        """Get security event log"""
        user = self.repo.get_user_by_id(user_id)
        if not user:
            return {"success": False, "error": "User not found"}
        return {"success": True, "events": user.security_events}
    
    def change_password(self, user_id: str, old_password: str, new_password: str) -> Dict[str, Any]:
        """Change password with security checks"""
        user = self.repo.get_user_by_id(user_id)
        if not user:
            return {"success": False, "error": "User not found"}
        
        old_hash = hashlib.sha256(old_password.encode()).hexdigest()
        if old_hash != user.password_hash:
            return {"success": False, "error": "Old password incorrect"}
        
        # Validate new password
        if len(new_password) < 8:
            return {"success": False, "error": "New password must be at least 8 characters"}
        if not re.search(r"[A-Z]", new_password):
            return {"success": False, "error": "New password must contain uppercase letter"}
        if not re.search(r"[0-9]", new_password):
            return {"success": False, "error": "New password must contain number"}
        
        user.password_hash = hashlib.sha256(new_password.encode()).hexdigest()
        user.add_security_event("password_changed", "Password changed")
        
        return {"success": True, "message": "Password changed successfully"}

auth_manager = AuthManager()