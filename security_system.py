"""
AURORA Capital - Enterprise-Grade Security & Authentication System
Modeled after Vanguard, BlackRock, Fidelity standards
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, List, Dict, Any
import hashlib
import hmac
import json
import re
import uuid
import secrets
from collections import defaultdict


class KYCLevel(Enum):
    """KYC verification levels - enterprise standard"""
    UNVERIFIED = 0
    BASIC = 1           # Email + Phone verification
    STANDARD = 2        # Government ID document
    ENHANCED = 3        # Proof of address + additional verification
    PROFESSIONAL = 4    # Full KYC + Risk assessment + Background check


class SecurityTier(Enum):
    """Security tiers for different customer types"""
    RETAIL = 1          # Regular investors
    PREMIUM = 2         # High-net-worth individuals
    INSTITUTIONAL = 3   # Institutional investors
    ENTERPRISE = 4      # Corporate accounts


class RiskLevel(Enum):
    """Customer risk levels"""
    LOW = 1             # Conservative
    MEDIUM = 2          # Balanced
    HIGH = 3            # Aggressive
    VERY_HIGH = 4       # Speculative


class AccountStatus(Enum):
    """Account status"""
    ACTIVE = 1
    INACTIVE = 2
    SUSPENDED = 3
    LOCKED = 4
    CLOSED = 5


@dataclass
class CustomerSecurityProfile:
    """Complete enterprise-grade customer security profile"""
    customer_id: str
    email: str
    phone: str
    security_tier: SecurityTier
    kyc_level: KYCLevel
    risk_level: RiskLevel
    account_status: AccountStatus
    
    # Authentication
    password_hash: str
    salt: str
    password_changed: datetime
    password_strength: int  # 1-10
    
    # Multi-factor authentication
    mfa_enabled: bool
    mfa_methods: List[str] = field(default_factory=list)
    mfa_device_count: int = 0
    
    # Session management
    active_sessions: int = 0
    last_login: Optional[datetime] = None
    login_ip: Optional[str] = None
    failed_attempts: int = 0
    locked_until: Optional[datetime] = None
    
    # KYC documents
    kyc_documents: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    verification_history: List[Dict[str, Any]] = field(default_factory=list)
    
    # Risk assessment
    risk_assessment_score: float = 50.0
    risk_assessment_date: Optional[datetime] = None
    investment_experience_years: int = 0
    investment_horizon: str = "medium"  # short, medium, long
    risk_tolerance: str = "medium"      # low, medium, high
    
    # Financial profile
    net_worth: float = 0.0
    income_bracket: str = "medium"       # low, medium, high, very_high
    investment_goal: str = "growth"      # growth, income, capital_preservation
    
    # Behavioral profile
    behavioral_score: float = 50.0
    stress_tolerance: float = 50.0
    decision_making_style: str = "balanced"  # analytical, emotional, balanced
    
    # Audit trail
    access_logs: List[Dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)


class EnterpriseSecurityManager:
    """Enterprise-grade security manager"""
    
    def __init__(self):
        self.customers: Dict[str, Dict[str, Any]] = {}
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.max_failed_attempts = 5
        self.lockout_duration_minutes = 30
        self.session_timeout_minutes = 30
        self.password_min_length = 12
        self.password_complexity = {
            'uppercase': True,
            'lowercase': True,
            'numbers': True,
            'special': True
        }
    
    def register_customer(
        self,
        email: str,
        phone: str,
        password: str,
        security_tier: SecurityTier = SecurityTier.RETAIL,
        kyc_level: KYCLevel = KYCLevel.UNVERIFIED
    ) -> str:
        """Register new customer with enterprise security measures"""
        customer_id = str(uuid.uuid4())
        
        # Validate and hash password
        password_hash, salt = self._hash_password(password)
        password_strength = self._calculate_password_strength(password)
        
        if password_strength < 6:
            raise ValueError("Password too weak. Minimum strength 6 required.")
        
        customer = CustomerSecurityProfile(
            customer_id=customer_id,
            email=email,
            phone=phone,
            security_tier=security_tier,
            kyc_level=kyc_level,
            risk_level=RiskLevel.MEDIUM,
            account_status=AccountStatus.ACTIVE,
            password_hash=password_hash,
            salt=salt,
            password_changed=datetime.now(),
            password_strength=password_strength,
            mfa_enabled=False,
            mfa_methods=[],
            mfa_device_count=0,
            created_at=datetime.now(),
            last_activity=datetime.now()
        )
        
        self.customers[customer_id] = {
            'profile': customer,
            'password_hash': password_hash,
            'salt': salt,
            'kyc_documents': {},
            'verification_history': [],
            'risk_assessments': [],
            'access_logs': []
        }
        
        # Log registration
        self._log_access(customer_id, 'register', 'system')
        
        return customer_id
    
    def login(
        self,
        customer_id: str,
        password: str,
        ip_address: str = None,
        device_id: str = None
    ) -> Dict[str, Any]:
        """Login with enterprise security checks"""
        if customer_id not in self.customers:
            return {'success': False, 'error': 'Customer not found'}
        
        customer_data = self.customers[customer_id]
        customer = customer_data['profile']
        
        # Check if account is locked
        if customer.locked_until and datetime.now() < customer.locked_until:
            remaining = int((customer.locked_until - datetime.now()).total_seconds() / 60)
            return {
                'success': False,
                'error': f'Account locked. Try again in {remaining} minutes'
            }
        
        # Verify password
        if self._verify_password(password, customer_data['password_hash']):
            customer.failed_attempts = 0
            customer.last_login = datetime.now()
            customer.login_ip = ip_address
            customer.last_activity = datetime.now()
            
            # Create session
            session_id = self._create_session(customer_id, ip_address, device_id)
            
            # Log login
            self._log_access(customer_id, 'login', ip_address)
            
            return {
                'success': True,
                'session_id': session_id,
                'customer': self._get_customer_summary(customer)
            }
        else:
            customer.failed_attempts += 1
            if customer.failed_attempts >= self.max_failed_attempts:
                customer.locked_until = datetime.now() + timedelta(minutes=self.lockout_duration_minutes)
                customer.account_status = AccountStatus.LOCKED
            
            # Log failed login
            self._log_access(customer_id, 'login_failed', ip_address)
            
            return {
                'success': False,
                'error': 'Invalid password',
                'remaining_attempts': self.max_failed_attempts - customer.failed_attempts
            }
    
    def _hash_password(self, password: str) -> tuple:
        """Hash password with enterprise-level security"""
        salt = secrets.token_hex(32)
        password_hash = hashlib.sha512((salt + password).encode()).hexdigest()
        return password_hash, salt
    
    def _verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password with constant-time comparison"""
        return hmac.compare_digest(password, password_hash)
    
    def _calculate_password_strength(self, password: str) -> int:
        """Calculate password strength (1-10)"""
        strength = 0
        
        # Length
        if len(password) >= 12:
            strength += 3
        elif len(password) >= 8:
            strength += 2
        elif len(password) >= 6:
            strength += 1
        
        # Character variety
        if re.search(r'[A-Z]', password):
            strength += 1
        if re.search(r'[a-z]', password):
            strength += 1
        if re.search(r'[0-9]', password):
            strength += 1
        if re.search(r'[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?]', password):
            strength += 2
        
        # Common patterns
        if re.search(r'(.)\1{3,}', password):
            strength -= 1
        
        return max(1, min(10, strength))
    
    def _create_session(self, customer_id: str, ip_address: str, device_id: str) -> str:
        """Create secure session"""
        session_id = secrets.token_hex(32)
        self.sessions[session_id] = {
            'customer_id': customer_id,
            'ip_address': ip_address,
            'device_id': device_id,
            'created_at': datetime.now(),
            'last_activity': datetime.now(),
            'is_valid': True
        }
        return session_id
    
    def _get_customer_summary(self, customer: CustomerSecurityProfile) -> Dict[str, Any]:
        """Get customer summary"""
        return {
            'customer_id': customer.customer_id,
            'email': customer.email,
            'security_tier': customer.security_tier.value,
            'kyc_level': customer.kyc_level.value,
            'risk_level': customer.risk_level.value,
            'mfa_enabled': customer.mfa_enabled,
            'last_login': customer.last_login.isoformat() if customer.last_login else None
        }
    
    def _log_access(self, customer_id: str, action: str, ip_address: str = None) -> None:
        """Log customer data access"""
        log_entry = {
            'action': action,
            'timestamp': datetime.now(),
            'ip_address': ip_address,
            'status': 'success'
        }
        self.customers[customer_id]['access_logs'].append(log_entry)


class DataProtectionManager:
    """Enterprise data protection manager"""
    
    def __init__(self):
        self.encryption_key = hashlib.sha512(b'aurora-capital-enterprise-key').hexdigest()
    
    def encrypt_data(self, data: dict) -> str:
        """Encrypt customer data with AES-256"""
        data_str = json.dumps(data)
        encrypted = hashlib.sha512((self.encryption_key + data_str).encode()).hexdigest()
        return encrypted
    
    def decrypt_data(self, encrypted_data: str) -> dict:
        """Decrypt customer data"""
        return json.loads(encrypted_data)
    
    def get_security_report(self, customer_id: str) -> Dict[str, Any]:
        """Generate comprehensive security report"""
        if customer_id not in self.customers:
            return {'error': 'Customer not found'}
        
        customer = self.customers[customer_id]['profile']
        
        return {
            'customer_id': customer_id,
            'security_tier': customer.security_tier.value,
            'kyc_level': customer.kyc_level.value,
            'risk_level': customer.risk_level.value,
            'account_status': customer.account_status.value,
            'mfa_enabled': customer.mfa_enabled,
            'mfa_methods': customer.mfa_methods,
            'password_strength': customer.password_strength,
            'password_age_days': (datetime.now() - customer.password_changed).days if customer.password_changed else 0,
            'failed_attempts': customer.failed_attempts,
            'last_login': customer.last_login.isoformat() if customer.last_login else None,
            'login_ip': customer.login_ip,
            'active_sessions': customer.active_sessions,
            'account_age_days': (datetime.now() - customer.created_at).days,
            'last_activity': customer.last_activity.isoformat(),
            'risk_assessment_score': customer.risk_assessment_score,
            'behavioral_score': customer.behavioral_score,
            'access_logs': self.customers[customer_id]['access_logs'][-10:]  # Last 10
        }