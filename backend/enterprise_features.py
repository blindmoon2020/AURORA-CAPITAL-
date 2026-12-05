"""
AURORA Capital - Enterprise Features
Institutional-grade features: API, dashboard, reporting, audit
"""
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json


@dataclass
class EnterpriseAccount:
    account_id: str
    company_name: str
    contact_person: str
    email: str
    phone: str
    kyc_level: str
    verification_status: str
    created_at: str
    permissions: List[str] = field(default_factory=list)


class EnterpriseFeatures:
    def __init__(self):
        self.accounts: Dict[str, EnterpriseAccount] = {}
        self.audit_logs: List[Dict] = []
        self.api_keys: Dict[str, str] = {}
        self.reports: List[Dict] = []

    def create_enterprise_account(self, company_name: str, contact_person: str, 
                                  email: str, phone: str, kyc_level: str = "Level 4") -> Dict:
        """Create enterprise account with full KYC"""
        account_id = f"ENT-{len(self.accounts) + 1:04d}"
        
        account = EnterpriseAccount(
            account_id=account_id,
            company_name=company_name,
            contact_person=contact_person,
            email=email,
            phone=phone,
            kyc_level=kyc_level,
            verification_status="pending",
            created_at=datetime.utcnow().isoformat(),
            permissions=["admin", "trading", "reporting", "api"]
        )
        
        self.accounts[account_id] = account
        
        # Generate API key
        api_key = f"aurora_ent_{account_id}_{hash(email) % 100000}"
        self.api_keys[api_key] = account_id
        
        self._log_audit("create_account", account_id, company_name)
        
        return {
            "account_id": account_id,
            "company_name": company_name,
            "kyc_level": kyc_level,
            "verification_status": "pending",
            "api_key": api_key,
            "permissions": account.permissions,
            "created_at": account.created_at
        }

    def verify_account(self, account_id: str) -> Dict:
        """Verify enterprise account"""
        if account_id not in self.accounts:
            return {"error": "Account not found"}
        
        self.accounts[account_id].verification_status = "verified"
        self._log_audit("verify_account", account_id, "verified")
        
        return self.accounts[account_id].__dict__

    def generate_report(self, report_type: str, account_id: str, period: str = "monthly") -> Dict:
        """Generate enterprise report"""
        if account_id not in self.accounts:
            return {"error": "Account not found"}
        
        report = {
            "report_id": f"RPT-{len(self.reports) + 1:05d}",
            "account_id": account_id,
            "type": report_type,
            "period": period,
            "generated_at": datetime.utcnow().isoformat(),
            "data": {
                "total_trades": 150,
                "total_volume": 2500000,
                "average_return": 12.5,
                "max_drawdown": 8.2,
                "win_rate": 65.0,
                "profit_factor": 1.8,
                "sharpe_ratio": 1.5,
                "sortino_ratio": 2.1
            },
            "recommendations": [
                "Consider increasing allocation to crypto assets",
                "Review stop-loss settings for TSLA positions",
                "Add more diversification with bonds"
            ]
        }
        
        self.reports.append(report)
        self._log_audit("generate_report", account_id, report_type)
        
        return report

    def get_audit_logs(self, account_id: str, limit: int = 50) -> List[Dict]:
        """Get audit logs for account"""
        return [log for log in self.audit_logs 
                if log.get('account_id') == account_id][-limit:]

    def get_all_logs(self, limit: int = 100) -> List[Dict]:
        """Get all audit logs"""
        return self.audit_logs[-limit:]

    def _log_audit(self, action: str, account_id: str, details: str):
        """Log audit event"""
        self.audit_logs.append({
            "action": action,
            "account_id": account_id,
            "details": details,
            "timestamp": datetime.utcnow().isoformat()
        })

    def get_api_stats(self) -> Dict:
        """Get API usage stats"""
        return {
            "total_api_keys": len(self.api_keys),
            "active_accounts": len([a for a in self.accounts.values() 
                                   if a.verification_status == "verified"]),
            "pending_verification": len([a for a in self.accounts.values() 
                                        if a.verification_status == "pending"]),
            "total_reports_generated": len(self.reports),
            "total_audit_events": len(self.audit_logs)
        }

    def get_dashboard_data(self, account_id: str) -> Dict:
        """Get dashboard data for enterprise account"""
        if account_id not in self.accounts:
            return {"error": "Account not found"}
        
        account = self.accounts[account_id]
        reports = [r for r in self.reports if r.get('account_id') == account_id]
        
        return {
            "account": account.__dict__,
            "stats": {
                "total_reports": len(reports),
                "latest_report": reports[-1] if reports else None,
                "audit_events": len([l for l in self.audit_logs if l.get('account_id') == account_id])
            }
        }


enterprise_features = EnterpriseFeatures()