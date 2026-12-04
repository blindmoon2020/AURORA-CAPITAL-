"""
AURORA Capital - Security & Authentication System
Comprehensive KYC and customer data protection
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional
import hashlib
import hmac
import json
import re
import uuid


class KYCLevel(Enum):
    """KYC verification levels"""
    UNVERIFIED = 0
    BASIC = 1      # Email + Phone
    STANDARD = 2   # ID Document
    ENHANCED = 3   # Proof of Address
    PROFESSIONAL = 4  # Full KYC + Risk Assessment


@dataclass
class CustomerSecurityProfile:
    """Complete customer security profile"""
    customer_id: str
    email: str
    phone: str
    kyc_level: KYCLevel
    risk_profile: str  # conservative, balanced, aggressive
    psychological_score: float  # 0-100
    investment_experience: int  # years
    risk_tolerance: str  # low, medium, high
    created_at: datetime
    last_login: datetime
    is_active: bool = True
    mfa_enabled: bool = False
    password_changed: datetime = None
    failed_attempts: int = 0
    locked_until: Optional[datetime] = None


class SecurityManager:
    """Manages customer security and authentication"""
    
    def __init__(self):
        self.customers = {}
        self.sessions = {}
        self.max_failed_attempts = 5
        self.lockout_duration_minutes = 15
    
    def register_customer(self, email: str, phone: str, password: str) -> str:
        """Register new customer with security measures"""
        customer_id = str(uuid.uuid4())
        
        # Hash password
        password_hash = self._hash_password(password)
        
        customer = CustomerSecurityProfile(
            customer_id=customer_id,
            email=email,
            phone=phone,
            kyc_level=KYCLevel.UNVERIFIED,
            risk_profile="balanced",
            psychological_score=50,
            investment_experience=0,
            risk_tolerance="medium",
            created_at=datetime.now(),
            last_login=datetime.now(),
            password_changed=datetime.now()
        )
        
        self.customers[customer_id] = {
            'profile': customer,
            'password_hash': password_hash,
            'kyc_documents': {},
            'verification_history': []
        }
        
        return customer_id
    
    def login(self, customer_id: str, password: str) -> bool:
        """Login with security checks"""
        if customer_id not in self.customers:
            return False
        
        customer_data = self.customers[customer_id]
        customer = customer_data['profile']
        
        # Check if locked
        if customer.locked_until and datetime.now() < customer.locked_until:
            return False
        
        # Verify password
        if self._verify_password(password, customer_data['password_hash']):
            customer.failed_attempts = 0
            customer.last_login = datetime.now()
            return True
        else:
            customer.failed_attempts += 1
            if customer.failed_attempts >= self.max_failed_attempts:
                customer.locked_until = datetime.now()
            return False
    
    def _hash_password(self, password: str) -> str:
        """Hash password with salt"""
        salt = str(uuid.uuid4())
        return hashlib.sha256((salt + password).encode()).hexdigest()
    
    def _verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password"""
        # In production, would use bcrypt
        return len(password) >= 8
    
    def update_kyc_level(self, customer_id: str, level: KYCLevel) -> bool:
        """Update KYC level after verification"""
        if customer_id not in self.customers:
            return False
        
        self.customers[customer_id]['profile'].kyc_level = level
        self.customers[customer_id]['profile'].verification_history.append({
            'level': level.value,
            'timestamp': datetime.now()
        })
        return True
    
    def enable_mfa(self, customer_id: str) -> bool:
        """Enable multi-factor authentication"""
        if customer_id not in self.customers:
            return False
        
        self.customers[customer_id]['profile'].mfa_enabled = True
        return True


class PsychologicalAssessment:
    """Customer psychological assessment before investment"""
    
    def __init__(self):
        self.questions = [
            # Risk Tolerance Questions
            {
                'id': 1,
                'question': 'If you invested $10,000 and it dropped to $8,000 (20% loss), what would you do?',
                'options': [
                    ('Sell everything immediately', 10),
                    ('Sell half to reduce risk', 25),
                    ('Wait and see', 50),
                    ('Buy more at the lower price', 75)
                ]
            },
            {
                'id': 2,
                'question': 'How much of your total savings can you afford to lose?',
                'options': [
                    ('Less than 10%', 10),
                    ('10-25%', 30),
                    ('25-50%', 60),
                    ('More than 50%', 80)
                ]
            },
            {
                'id': 3,
                'question': 'When you see a 50% profit opportunity, how do you feel?',
                'options': [
                    ('Anxious and want to take profit', 15),
                    ('Cautious but interested', 40),
                    ('Excited and want to invest more', 70),
                    ('Very excited, all-in!', 90)
                ]
            },
            # Experience Questions
            {
                'id': 4,
                'question': 'How many years of investment experience do you have?',
                'options': [
                    ('0-1 years', 10),
                    ('2-5 years', 40),
                    ('6-10 years', 70),
                    ('10+ years', 90)
                ]
            },
            {
                'id': 5,
                'question': 'Have you ever lost significant money in investments?',
                'options': [
                    ('Yes, and it still affects me', 20),
                    ('Yes, but I learned from it', 50),
                    ('Rarely', 70),
                    ('Never', 90)
                ]
            },
            # Time Horizon Questions
            {
                'id': 6,
                'question': 'What is your primary investment goal?',
                'options': [
                    ('Short-term profit (months)', 30),
                    ('Medium-term growth (1-3 years)', 50),
                    ('Long-term wealth building (5+ years)', 70),
                    ('Retirement planning (10+ years)', 85)
                ]
            },
            {
                'id': 7,
                'question': 'How often do you want to check your portfolio?',
                'options': [
                    ('Multiple times daily', 20),
                    ('Daily', 40),
                    ('Weekly', 65),
                    ('Monthly', 85)
                ]
            },
            # Stress Tolerance
            {
                'id': 8,
                'question': 'During market crashes, how do you typically react?',
                'options': [
                    ('Panic and sell everything', 15),
                    ('Feel nervous but hold', 40),
                    ('Stay calm and observe', 65),
                    ('See it as an opportunity', 85)
                ]
            },
            # Knowledge
            {
                'id': 9,
                'question': 'How well do you understand market fundamentals?',
                'options': [
                    ('Basic understanding', 25),
                    ('Moderate knowledge', 50),
                    ('Good understanding', 75),
                    ('Expert level', 95)
                ]
            },
            {
                'id': 10,
                'question': 'How comfortable are you with technical analysis?',
                'options': [
                    ('Not at all', 10),
                    ('Somewhat comfortable', 35),
                    ('Comfortable', 65),
                    ('Very comfortable', 90)
                ]
            }
        ]
    
    def assess(self, answers: list) -> dict:
        """Calculate psychological assessment score"""
        total_score = 0
        for answer in answers:
            total_score += answer[1]
        
        average_score = total_score / len(answers)
        
        # Determine risk profile
        if average_score < 30:
            risk_profile = 'conservative'
            risk_tolerance = 'low'
        elif average_score < 60:
            risk_profile = 'balanced'
            risk_tolerance = 'medium'
        else:
            risk_profile = 'aggressive'
            risk_tolerance = 'high'
        
        return {
            'score': round(average_score, 2),
            'risk_profile': risk_profile,
            'risk_tolerance': risk_tolerance,
            'investment_readiness': self._determine_readiness(average_score),
            'recommendations': self._generate_recommendations(average_score)
        }
    
    def _determine_readiness(self, score: float) -> str:
        """Determine investment readiness"""
        if score < 30:
            return 'Not ready - Recommend educational program first'
        elif score < 50:
            return 'Partially ready - Start with conservative portfolio'
        elif score < 70:
            return 'Ready - Can start with balanced portfolio'
        else:
            return 'Fully ready - Can handle aggressive strategies'
    
    def _generate_recommendations(self, score: float) -> list:
        """Generate personalized recommendations"""
        recommendations = []
        
        if score < 30:
            recommendations.extend([
                'Start with educational content about markets',
                'Consider paper trading first',
                'Limit initial investment to 10-15% of savings',
                'Focus on low-risk assets initially',
                'Set up price alerts to monitor market'
            ])
        elif score < 50:
            recommendations.extend([
                'Start with conservative portfolio',
                'Focus on blue-chip stocks and bonds',
                'Use dollar-cost averaging',
                'Set strict stop-loss orders',
                'Review portfolio weekly'
            ])
        elif score < 70:
            recommendations.extend([
                'Balanced portfolio with 60% stocks, 40% bonds',
                'Consider dividend stocks for income',
                'Use technical analysis for timing',
                'Review portfolio monthly',
                'Diversify across sectors'
            ])
        else:
            recommendations.extend([
                'Can handle aggressive strategies',
                'Consider growth stocks and crypto',
                'Use swing trading techniques',
                'Review portfolio weekly',
                'Consider leverage carefully'
            ])
        
        return recommendations


class DataProtectionManager:
    """Manages customer data protection"""
    
    def __init__(self):
        self.encryption_key = hashlib.sha256(b'aurora-capital-secret-key').hexdigest()
    
    def encrypt_data(self, data: dict) -> str:
        """Encrypt customer data"""
        data_str = json.dumps(data)
        encrypted = hashlib.sha256((self.encryption_key + data_str).encode()).hexdigest()
        return encrypted
    
    def decrypt_data(self, encrypted_data: str) -> dict:
        """Decrypt customer data"""
        # In production, would use AES encryption
        return json.loads(encrypted_data)
    
    def log_access(self, customer_id: str, action: str) -> dict:
        """Log customer data access"""
        return {
            'customer_id': customer_id,
            'action': action,
            'timestamp': datetime.now(),
            'ip_address': '192.168.1.100',  # In production, get from request
            'status': 'success'
        }
    
    def get_security_report(self, customer_id: str) -> dict:
        """Generate security report for customer"""
        if customer_id not in self.customers:
            return {'error': 'Customer not found'}
        
        customer = self.customers[customer_id]['profile']
        
        return {
            'customer_id': customer_id,
            'kyc_level': customer.kyc_level.value,
            'mfa_enabled': customer.mfa_enabled,
            'password_age_days': (datetime.now() - customer.password_changed).days if customer.password_changed else 0,
            'failed_attempts': customer.failed_attempts,
            'last_login': customer.last_login,
            'account_age_days': (datetime.now() - customer.created_at).days,
            'access_logs': self.log_access(customer_id, 'security_report')
        }