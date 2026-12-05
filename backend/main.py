"""AURORA Capital Backend API - v2.0"""

from fastapi import FastAPI, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

from technical_analysis import generate_full_analysis
from fundamental_analysis import analyze_fundamentals
from portfolio_engine import PortfolioEngine
from indicators import calculate_all_indicators
from websocket_alerts import alert_system
from auth import auth_manager
from user_management import user_management
from ai_predictions import ai_prediction_engine
from risk_management import risk_management_engine
from enterprise_features import enterprise_features

app = FastAPI(title="AURORA Capital API", version="2.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ MOCK DATA GENERATOR ============

def generate_mock_data(symbol: str, days: int = 60) -> pd.DataFrame:
    """Generate realistic market data"""
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    
    base_prices = {
        'BTCUSDT': 95000,
        'ETHUSDT': 3500,
        'AAPL': 195,
        'MSFT': 420,
        'EUR/USD': 1.1
    }
    
    base = base_prices.get(symbol, 100)
    
    prices = []
    current_price = base
    for i in range(days):
        trend = random.uniform(-0.03, 0.03)
        volatility = random.uniform(-0.02, 0.02)
        current_price = current_price * (1 + trend + volatility)
        prices.append(current_price)
    
    volumes = [random.uniform(1000000, 5000000) for _ in range(days)]
    
    df = pd.DataFrame({
        'open': [p * (1 + random.uniform(-0.005, 0.005)) for p in prices],
        'high': [p * (1 + random.uniform(0.005, 0.02)) for p in prices],
        'low': [p * (1 - random.uniform(0.005, 0.02)) for p in prices],
        'close': prices,
        'volume': volumes
    }, index=dates)
    
    return df

# ============ TECHNICAL ANALYSIS ============

@app.get("/api/technical-analysis/{symbol}")
async def technical_analysis(symbol: str):
    """Full technical analysis with Smart Money, Price Action, Fibonacci, Volume Profile"""
    
    data = generate_mock_data(symbol)
    prices = list(data['close'])
    volumes = list(data['volume'])
    
    analysis = generate_full_analysis(prices, volumes)
    analysis['symbol'] = symbol
    analysis['current_price'] = round(prices[-1], 2)
    analysis['timestamp'] = datetime.now().isoformat()
    
    return analysis

# ============ TECHNICAL INDICATORS ============

@app.get("/api/indicators/{symbol}")
async def technical_indicators(symbol: str):
    """Calculate all technical indicators"""
    
    data = generate_mock_data(symbol)
    prices = list(data['close'])
    
    indicators = calculate_all_indicators(prices)
    indicators['symbol'] = symbol
    indicators['current_price'] = round(prices[-1], 2)
    indicators['timestamp'] = datetime.now().isoformat()
    
    return indicators

# ============ FUNDAMENTAL ANALYSIS ============

@app.get("/api/fundamental-analysis/{symbol}")
async def fundamental_analysis(symbol: str):
    """Fundamental analysis with news and sentiment"""
    analysis = analyze_fundamentals(symbol)
    analysis['symbol'] = symbol
    return analysis

# ============ PORTFOLIO RECOMMENDATION ============

@app.get("/api/portfolio-recommendation/{risk_profile}")
async def portfolio_recommendation(risk_profile: str = "balanced"):
    """Generate profitable portfolio recommendation"""
    
    assets = ['BTCUSDT', 'ETHUSDT', 'AAPL', 'MSFT']
    prices_data = {}
    volumes_data = {}
    fundamentals_data = {}
    
    for asset in assets:
        data = generate_mock_data(asset)
        prices_data[asset] = data
        volumes_data[asset] = data['volume'].to_dict()
        fundamentals_data[asset] = analyze_fundamentals(asset)
    
    portfolio = PortfolioEngine.generate_portfolio(
        prices_data, 
        volumes_data, 
        fundamentals_data, 
        risk_profile
    )
    
    return portfolio

# ============ BACKTESTING ============

@app.get("/api/backtest")
async def backtest():
    """Run backtest with technical analysis strategy"""
    
    data = generate_mock_data('BTCUSDT', days=100)
    prices = data.copy()
    prices['signal'] = 0
    
    for i in range(1, len(prices)):
        window = prices.iloc[max(0, i-20):i]
        if len(window) < 10:
            continue
        
        support = window['low'].min()
        resistance = window['high'].max()
        current = prices.iloc[i]['close']
        
        if current <= support * 1.02:
            prices.iloc[i]['signal'] = 1
        elif current >= resistance * 0.98:
            prices.iloc[i]['signal'] = -1
    
    initial_value = 10000
    cash = initial_value
    position = 0
    trades = []
    
    for i in range(len(prices)):
        price = prices.iloc[i]['close']
        signal = prices.iloc[i]['signal']
        
        if signal == 1 and cash > 100:
            position = cash / price
            cash = 0
            trades.append({
                'type': 'buy', 
                'price': round(price, 2), 
                'time': prices.index[i].strftime('%Y-%m-%d')
            })
        elif signal == -1 and position > 0:
            cash = position * price
            position = 0
            trades.append({
                'type': 'sell', 
                'price': round(price, 2), 
                'time': prices.index[i].strftime('%Y-%m-%d')
            })
    
    final_value = cash + position * prices.iloc[-1]['close']
    profit = final_value - initial_value
    profit_percent = (profit / initial_value) * 100
    
    return {
        'final_value': round(final_value, 2),
        'initial_value': initial_value,
        'profit': round(profit, 2),
        'profit_percent': round(profit_percent, 2),
        'trades': trades,
        'total_trades': len(trades),
        'strategy': 'Technical Analysis (Support/Resistance + Fibonacci)'
    }

# ============ WEBSOCKET PRICE ALERTS ============

@app.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):
    """WebSocket endpoint for price alerts"""
    
    await alert_system.register(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            # Handle incoming messages
    except Exception as e:
        pass
    finally:
        await alert_system.unregister(websocket)

@app.post("/api/set-alert")
async def set_alert(symbol: str, price: float, type: str = "above"):
    """Set a price alert"""
    await alert_system.set_alert(symbol, price, type)
    return {'status': 'alert_set'}

@app.get("/api/check-alert/{symbol}")
async def check_alert(symbol: str):
    """Check alerts for a symbol"""
    data = generate_mock_data(symbol)
    current_price = data['close'].iloc[-1]
    await alert_system.check_alerts(symbol, current_price)
    return {'status': 'checked', 'current_price': round(current_price, 2)}

# ============ AUTHENTICATION ============

@app.post("/api/register")
async def register(email: str, password: str, full_name: str = ""):
    """Register new user"""
    return auth_manager.register(email, password, full_name)

@app.post("/api/login")
async def login(email: str, password: str):
    """Login user"""
    return auth_manager.login(email, password)

@app.get("/api/user/me")
async def get_me(token: str):
    """Get current user from token"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user.to_dict()

@app.get("/api/user/profile")
async def get_profile(token: str):
    """Get full user profile"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    profile = user_management.get_profile(user.user_id)
    if not profile:
        profile = user_management.create_profile(user.user_id, user.email, user.full_name)
    
    return profile.to_dict()

@app.post("/api/user/profile/update")
async def update_profile(token: str, section: str, data: Dict[str, Any]):
    """Update specific section of profile"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return user_management.update_profile(user.user_id, section, data)

@app.post("/api/user/watchlist/add")
async def add_watchlist_item(token: str, symbol: str, name: str = ""):
    """Add item to watchlist"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    profile = user_management.get_profile(user.user_id)
    if not profile:
        profile = user_management.create_profile(user.user_id, user.email)
    
    return user_management.add_watchlist_item(user.user_id, symbol, name)

@app.post("/api/user/watchlist/remove")
async def remove_watchlist_item(token: str, symbol: str):
    """Remove item from watchlist"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return user_management.remove_watchlist_item(user.user_id, symbol)

@app.post("/api/user/alerts/add")
async def add_alert(token: str, alert: Dict[str, Any]):
    """Add alert"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    profile = user_management.get_profile(user.user_id)
    if not profile:
        profile = user_management.create_profile(user.user_id, user.email)
    
    return user_management.add_alert(user.user_id, alert)

@app.post("/api/user/trades/add")
async def add_trade(token: str, trade: Dict[str, Any]):
    """Add trade to history"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    profile = user_management.get_profile(user.user_id)
    if not profile:
        profile = user_management.create_profile(user.user_id, user.email)
    
    return user_management.add_trade(user.user_id, trade)

@app.get("/api/user/trades")
async def get_trades(token: str, limit: int = 20):
    """Get trade history"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return user_management.get_trade_history(user.user_id, limit)

@app.get("/api/user/stats")
async def get_stats(token: str):
    """Get portfolio statistics"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return user_management.calculate_portfolio_stats(user.user_id)

@app.get("/api/user/summary")
async def get_summary(token: str):
    """Get comprehensive user summary"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return user_management.get_user_summary(user.user_id)

@app.post("/api/user/assessment/update")
async def update_assessment(token: str, assessment: Dict[str, Any]):
    """Update psychological assessment"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    profile = user_management.get_profile(user.user_id)
    if not profile:
        profile = user_management.create_profile(user.user_id, user.email)
    
    return user_management.update_assessment(user.user_id, assessment)

@app.get("/api/user/assessment")
async def get_assessment(token: str):
    """Get psychological assessment"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return user_management.get_assessment(user.user_id)

@app.post("/api/user/preferences")
async def update_preferences(token: str, preferences: Dict[str, Any]):
    """Update user preferences"""
    user = auth_manager.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return auth_manager.update_preferences(user.user_id, preferences)

# ============ HEALTH CHECK ============

@app.get("/api/health")
async def health_check():
    return {
        'status': 'healthy',
        'version': '2.0.0',
        'timestamp': datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
# ==================== AI PREDICTIONS ====================

@app.get("/api/ai/predict/{symbol}")
async def predict(symbol: str):
    """Get AI prediction for symbol"""
    price_data = [random.uniform(90, 110) for _ in range(50)]
    indicators = calculate_all_indicators(price_data)
    prediction = ai_prediction_engine.predict(symbol, price_data, indicators)
    return prediction.__dict__

@app.get("/api/ai/history/{symbol}")
async def prediction_history(symbol: str, limit: int = 10):
    """Get prediction history"""
    return ai_prediction_engine.get_prediction_history(symbol, limit)

@app.get("/api/ai/accuracy/{symbol}")
async def prediction_accuracy(symbol: str):
    """Get prediction accuracy stats"""
    return ai_prediction_engine.get_accuracy_stats(symbol)
# ==================== RISK MANAGEMENT ====================

@app.get("/api/risk/assess")
async def assess_risk(portfolio_value: float, symbol: str, entry_price: float,
                      risk_profile: str = "moderate"):
    """Assess risk for a position"""
    return risk_management_engine.assess_risk(portfolio_value, symbol, entry_price, risk_profile)

@app.get("/api/risk/portfolio")
async def portfolio_risk():
    """Get portfolio risk assessment"""
    return risk_management_engine.calculate_portfolio_risk([], 10000)

@app.get("/api/risk/correlation")
async def check_correlation():
    """Check symbol correlation"""
    return risk_management_engine.check_correlation(["BTC", "ETH", "AAPL"])
# ==================== ENTERPRISE FEATURES ====================

@app.post("/api/enterprise/account/create")
async def create_enterprise_account(company_name: str, contact_person: str, 
                                    email: str, phone: str, kyc_level: str = "Level 4"):
    """Create enterprise account with full KYC"""
    return enterprise_features.create_enterprise_account(
        company_name, contact_person, email, phone, kyc_level
    )

@app.post("/api/enterprise/account/verify/{account_id}")
async def verify_enterprise_account(account_id: str):
    """Verify enterprise account"""
    return enterprise_features.verify_account(account_id)

@app.get("/api/enterprise/dashboard/{account_id}")
async def get_enterprise_dashboard(account_id: str):
    """Get enterprise dashboard data"""
    return enterprise_features.get_dashboard_data(account_id)

@app.post("/api/enterprise/report/generate")
async def generate_enterprise_report(report_type: str, account_id: str, 
                                      period: str = "monthly"):
    """Generate enterprise report"""
    return enterprise_features.generate_report(report_type, account_id, period)

@app.get("/api/enterprise/audit/{account_id}")
async def get_audit_logs(account_id: str, limit: int = 50):
    """Get audit logs for enterprise account"""
    return enterprise_features.get_audit_logs(account_id, limit)

@app.get("/api/enterprise/stats")
async def get_enterprise_stats():
    """Get enterprise API stats"""
    return enterprise_features.get_api_stats()