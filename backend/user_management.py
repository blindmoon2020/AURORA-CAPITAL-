"""AURORA CAPITAL — User Management System
Features: Profile, Preferences, Watchlist, Trade History, Assessment"""

from datetime import datetime
from typing import Optional, Dict, Any, List
import json
import hashlib

class UserProfile:
    """User profile with all personal information"""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.basic_info: Dict[str, Any] = {
            "full_name": "",
            "email": "",
            "phone": "",
            "date_of_birth": None,
            "nationality": "",
            "country": "",
            "city": "",
            "address": "",
            "occupation": "",
            "income_range": ""
        }
        self.investment_profile: Dict[str, Any] = {
            "risk_profile": "MODERATE",  # CONSERVATIVE, MODERATE, AGGRESSIVE
            "investment_horizon": "MEDIUM",  # SHORT, MEDIUM, LONG
            "investment_goal": "GROWTH",  # GROWTH, INCOME, BALANCED
            "annual_investment_amount": 0,
            "emergency_fund_months": 0,
            "retirement_age": 60,
            "current_savings": 0
        }
        self.preferences: Dict[str, Any] = {
            "language": "en",
            "theme": "dark",
            "currency": "USD",
            "notifications": {
                "price_alerts": True,
                "news_alerts": True,
                "technical_signals": True,
                "portfolio_updates": True,
                "email_notifications": False,
                "push_notifications": True
            },
            "chart_settings": {
                "chart_type": "candlestick",
                "timeframe": "1D",
                "show_indicators": True,
                "show_volume": True,
                "show_trendlines": False
            },
            "display_settings": {
                "show_pnl": True,
                "show_percent": True,
                "show_fees": True,
                "compact_view": False
            }
        }
        self.watchlist: List[Dict[str, Any]] = []
        self.alerts: List[Dict[str, Any]] = []
        self.trade_history: List[Dict[str, Any]] = []
        self.assessment_results: Optional[Dict[str, Any]] = None
        self.security_settings: Dict[str, Any] = {
            "two_factor_enabled": False,
            "two_factor_secret": None,
            "backup_codes": [],
            "anti_phishing_code": None,
            "trusted_devices": [],
            "session_timeout_minutes": 30,
            "auto_logout": True
        }
        self.created_at: datetime = datetime.now()
        self.updated_at: datetime = datetime.now()
        self.last_login: Optional[datetime] = None
        self.last_login_ip: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "basic_info": self.basic_info,
            "investment_profile": self.investment_profile,
            "preferences": self.preferences,
            "watchlist": self.watchlist,
            "alerts": self.alerts,
            "trade_history": self.trade_history,
            "assessment_results": self.assessment_results,
            "security_settings": self.security_settings,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "last_login_ip": self.last_login_ip
        }

    def to_public_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "basic_info": self.basic_info,
            "investment_profile": self.investment_profile,
            "preferences": self.preferences,
            "watchlist": self.watchlist,
            "alerts": self.alerts,
            "trade_history": self.trade_history[:20],
            "assessment_results": self.assessment_results,
            "created_at": self.created_at.isoformat(),
            "last_login": self.last_login.isoformat() if self.last_login else None
        }


class UserManagementService:
    """Service for managing user data"""
    
    def __init__(self):
        self.profiles: Dict[str, UserProfile] = {}
    
    def create_profile(self, user_id: str, email: str, full_name: str = "") -> UserProfile:
        """Create new user profile"""
        profile = UserProfile(user_id)
        profile.basic_info["email"] = email
        profile.basic_info["full_name"] = full_name
        self.profiles[user_id] = profile
        return profile
    
    def get_profile(self, user_id: str) -> Optional[UserProfile]:
        """Get user profile"""
        return self.profiles.get(user_id)
    
    def update_profile(self, user_id: str, section: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update specific section of profile"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        if section == "basic_info":
            profile.basic_info.update(data)
        elif section == "investment_profile":
            profile.investment_profile.update(data)
        elif section == "preferences":
            profile.preferences.update(data)
        elif section == "security_settings":
            profile.security_settings.update(data)
        else:
            return {"success": False, "error": f"Unknown section: {section}"}
        
        profile.updated_at = datetime.now()
        return {"success": True, "section": section, "data": data}
    
    def update_watchlist(self, user_id: str, watchlist: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Update user watchlist"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        profile.watchlist = watchlist
        profile.updated_at = datetime.now()
        return {"success": True, "watchlist": watchlist}
    
    def add_watchlist_item(self, user_id: str, symbol: str, name: str = "") -> Dict[str, Any]:
        """Add item to watchlist"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        # Check if already exists
        for item in profile.watchlist:
            if item["symbol"] == symbol:
                return {"success": False, "error": "Symbol already in watchlist"}
        
        profile.watchlist.append({
            "symbol": symbol,
            "name": name or symbol,
            "added_at": datetime.now().isoformat()
        })
        profile.updated_at = datetime.now()
        return {"success": True, "watchlist": profile.watchlist}
    
    def remove_watchlist_item(self, user_id: str, symbol: str) -> Dict[str, Any]:
        """Remove item from watchlist"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        profile.watchlist = [item for item in profile.watchlist if item["symbol"] != symbol]
        profile.updated_at = datetime.now()
        return {"success": True, "watchlist": profile.watchlist}
    
    def add_alert(self, user_id: str, alert: Dict[str, Any]) -> Dict[str, Any]:
        """Add alert to user's alert list"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        alert["id"] = len(profile.alerts)
        alert["created_at"] = datetime.now().isoformat()
        alert["active"] = True
        profile.alerts.append(alert)
        profile.updated_at = datetime.now()
        return {"success": True, "alert": alert}
    
    def remove_alert(self, user_id: str, alert_id: int) -> Dict[str, Any]:
        """Remove alert from user's alert list"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        profile.alerts = [alert for alert in profile.alerts if alert.get("id") != alert_id]
        profile.updated_at = datetime.now()
        return {"success": True, "alerts": profile.alerts}
    
    def add_trade(self, user_id: str, trade: Dict[str, Any]) -> Dict[str, Any]:
        """Add trade to user's trade history"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        trade["id"] = len(profile.trade_history)
        trade["date"] = datetime.now().isoformat()
        profile.trade_history.append(trade)
        profile.updated_at = datetime.now()
        return {"success": True, "trade": trade}
    
    def get_trade_history(self, user_id: str, limit: int = 20) -> Dict[str, Any]:
        """Get user's trade history"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        return {"success": True, "trades": profile.trade_history[-limit:]}
    
    def update_assessment(self, user_id: str, assessment: Dict[str, Any]) -> Dict[str, Any]:
        """Update user's psychological assessment"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        profile.assessment_results = assessment
        profile.updated_at = datetime.now()
        return {"success": True, "assessment": assessment}
    
    def get_assessment(self, user_id: str) -> Dict[str, Any]:
        """Get user's psychological assessment"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        return {"success": True, "assessment": profile.assessment_results}
    
    def calculate_portfolio_stats(self, user_id: str) -> Dict[str, Any]:
        """Calculate portfolio statistics from trade history"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        trades = profile.trade_history
        if not trades:
            return {"success": True, "stats": {}}
        
        total_trades = len(trades)
        winning_trades = sum(1 for t in trades if t.get("pnl", 0) > 0)
        losing_trades = sum(1 for t in trades if t.get("pnl", 0) < 0)
        total_pnl = sum(t.get("pnl", 0) for t in trades)
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        return {
            "success": True,
            "stats": {
                "total_trades": total_trades,
                "winning_trades": winning_trades,
                "losing_trades": losing_trades,
                "win_rate": round(win_rate, 2),
                "total_pnl": round(total_pnl, 2),
                "avg_win": round(sum(t.get("pnl", 0) for t in trades if t.get("pnl", 0) > 0) / winning_trades, 2) if winning_trades > 0 else 0,
                "avg_loss": round(sum(t.get("pnl", 0) for t in trades if t.get("pnl", 0) < 0) / losing_trades, 2) if losing_trades > 0 else 0
            }
        }
    
    def get_user_summary(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive user summary"""
        profile = self.get_profile(user_id)
        if not profile:
            return {"success": False, "error": "Profile not found"}
        
        stats = self.calculate_portfolio_stats(user_id)["stats"]
        
        return {
            "success": True,
            "summary": {
                "user": profile.to_public_dict(),
                "stats": stats,
                "watchlist_count": len(profile.watchlist),
                "alerts_count": len(profile.alerts),
                "trades_count": len(profile.trade_history),
                "assessment_completed": profile.assessment_results is not None
            }
        }


# Export for use in main.py
user_management = UserManagementService()