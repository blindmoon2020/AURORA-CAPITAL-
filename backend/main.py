"""
AURORA Capital - Main Backend API
"""
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import hashlib
import jwt
import time
from datetime import datetime

from auth import AuthService, AuthConfig
from user_management import UserProfile, UserManagementService
from ai_predictions import AIPredictionEngine
from risk_management import RiskManagementEngine
from enterprise_features import EnterpriseFeatures
from price_service import PriceService

# Initialize services
auth_service = AuthService(AuthConfig())
user_service = UserManagementService()
ai_engine = AIPredictionEngine()
risk_engine = RiskManagementEngine()
enterprise = EnterpriseFeatures()
price_service = PriceService()

app = FastAPI(title="AURORA Capital API", version="2.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Models
class RegisterRequest(BaseModel):
    email: str
    password: str
    first_name: str
    last_name: str
    phone: Optional[str] = None

class LoginRequest(BaseModel):
    email: str
    password: str
    otp_code: Optional[str] = None

class AssessmentRequest(BaseModel):
    user_id: int
    risk_profile: str
    scores: dict
    answers: dict

class CapitalRequest(BaseModel):
    user_id: int
    amount: float

class PortfolioCreateRequest(BaseModel):
    user_id: int
    name: str
    risk_profile: str
    total_value: float
    assets: list

# Auth Endpoints
@app.post("/api/auth/register")
async def register(req: RegisterRequest):
    """User registration with KYC"""
    try:
        token = auth_service.register(
            req.email,
            req.password,
            req.first_name,
            req.last_name,
            req.phone
        )
        return {"success": True, "token": token, "message": "Registration successful"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/auth/login")
async def login(req: LoginRequest):
    """User login with 2FA"""
    try:
        token = auth_service.login(req.email, req.password)
        if req.otp_code:
            auth_service.verify_otp(req.email, req.otp_code)
        return {"success": True, "token": token, "message": "Login successful"}
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

@app.post("/api/auth/verify-otp")
async def verify_otp(email: str, otp_code: str):
    """Verify OTP code"""
    try:
        valid = auth_service.verify_otp(email, otp_code)
        return {"success": valid, "message": "OTP verified" if valid else "Invalid OTP"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/auth/kyc-status")
async def get_kyc_status(email: str):
    """Get KYC status"""
    try:
        status = auth_service.get_kyc_status(email)
        return {"success": True, "status": status}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# User Management Endpoints
@app.get("/api/users/profile")
async def get_user_profile(email: str):
    """Get user profile"""
    try:
        profile = user_service.get_profile(email)
        return {"success": True, "profile": profile}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/users/profile")
async def update_user_profile(email: str, updates: dict):
    """Update user profile"""
    try:
        profile = user_service.update_profile(email, updates)
        return {"success": True, "profile": profile}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Psychological Assessment Endpoints
@app.post("/api/assessments")
async def save_assessment(req: AssessmentRequest):
    """Save psychological assessment results"""
    try:
        assessment = {
            "user_id": req.user_id,
            "risk_profile": req.risk_profile,
            "scores": req.scores,
            "answers": req.answers,
            "created_at": datetime.now().isoformat()
        }
        return {"success": True, "assessment": assessment}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/assessments/{user_id}")
async def get_assessment(user_id: int):
    """Get user's latest assessment"""
    try:
        assessment = user_service.get_latest_assessment(user_id)
        return {"success": True, "assessment": assessment}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Capital & Portfolio Endpoints
@app.post("/api/capital")
async def add_capital(req: CapitalRequest):
    """Add capital to user account"""
    try:
        balance = user_service.add_capital(req.user_id, req.amount)
        return {"success": True, "balance": balance, "message": "Capital added"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/portfolios")
async def create_portfolio(req: PortfolioCreateRequest):
    """Create a new portfolio"""
    try:
        portfolio = {
            "user_id": req.user_id,
            "name": req.name,
            "risk_profile": req.risk_profile,
            "total_value": req.total_value,
            "assets": req.assets,
            "created_at": datetime.now().isoformat()
        }
        return {"success": True, "portfolio": portfolio, "message": "Portfolio created"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/portfolios/{user_id}")
async def get_portfolio(user_id: int):
    """Get user's portfolio"""
    try:
        portfolio = user_service.get_portfolio(user_id)
        return {"success": True, "portfolio": portfolio}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# AI Prediction Endpoints
@app.get("/api/ai/predictions/{symbol}")
async def get_prediction(symbol: str):
    """Get AI prediction for a symbol"""
    try:
        prediction = ai_engine.predict(symbol)
        return {"success": True, "prediction": prediction}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/ai/analyze")
async def analyze_market(symbol: str, timeframe: str = "1h"):
    """Analyze market with AI"""
    try:
        analysis = ai_engine.analyze_market(symbol, timeframe)
        return {"success": True, "analysis": analysis}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Risk Management Endpoints
@app.get("/api/risk/rules/{portfolio_id}")
async def get_risk_rules(portfolio_id: int):
    """Get risk rules for portfolio"""
    try:
        rules = risk_engine.get_rules(portfolio_id)
        return {"success": True, "rules": rules}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/risk/rules")
async def set_risk_rules(portfolio_id: int, rules: dict):
    """Set risk rules for portfolio"""
    try:
        risk_engine.set_rules(portfolio_id, rules)
        return {"success": True, "message": "Risk rules updated"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/risk/check/{portfolio_id}")
async def check_risk(portfolio_id: int):
    """Check portfolio risk status"""
    try:
        status = risk_engine.check_portfolio(portfolio_id)
        return {"success": True, "status": status}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Price Data Endpoints
@app.get("/api/prices")
async def get_prices(symbols: str = "BTC,ETH,AAPL,MSFT"):
    """Get live prices for symbols"""
    symbol_list = [s.strip() for s in symbols.split(",")]
    prices = price_service.get_all_prices(symbol_list)
    return {"success": True, "prices": prices}

@app.get("/api/prices/{symbol}")
async def get_price(symbol: str):
    """Get live price for a single symbol"""
    if symbol in price_service.CRYPTO_IDS:
        price = price_service.get_crypto_price(symbol)
    else:
        price = price_service.get_stock_price(symbol)
    return {"success": True, "price": price}

@app.get("/api/prices/history/{symbol}")
async def get_price_history(symbol: str, days: int = 30):
    """Get historical price data"""
    history = price_service.get_historical_data(symbol, days)
    return {"success": True, "history": history}

# Enterprise Features Endpoints
@app.get("/api/enterprise/accounts")
async def get_enterprise_accounts():
    """Get enterprise accounts"""
    try:
        accounts = enterprise.get_accounts()
        return {"success": True, "accounts": accounts}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/enterprise/audit-logs")
async def get_audit_logs(limit: int = 100):
    """Get audit logs"""
    try:
        logs = enterprise.get_audit_logs(limit)
        return {"success": True, "logs": logs}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/enterprise/reports")
async def get_reports():
    """Get enterprise reports"""
    try:
        reports = enterprise.get_reports()
        return {"success": True, "reports": reports}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Health Check
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "AURORA Capital API", "version": "2.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
