"""
AURORA Capital - API Tests
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

# === Auth Tests ===
def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_register():
    response = client.post("/api/auth/register", json={
        "email": "test@example.com",
        "password": "Secure123!",
        "first_name": "Test",
        "last_name": "User"
    })
    assert response.status_code == 200
    assert "token" in response.json()

def test_login():
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "Secure123!"
    })
    assert response.status_code == 200

def test_login_invalid():
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "wrong"
    })
    assert response.status_code == 401

# === Price Tests ===
def test_get_prices():
    response = client.get("/api/prices?symbols=BTC,ETH")
    assert response.status_code == 200
    assert "prices" in response.json()

def test_get_single_price():
    response = client.get("/api/prices/BTC")
    assert response.status_code == 200
    assert "price" in response.json()

# === AI Prediction Tests ===
def test_ai_prediction():
    response = client.get("/api/ai/predictions/BTC")
    assert response.status_code == 200
    assert "prediction" in response.json()

# === Risk Management Tests ===
def test_risk_check():
    response = client.get("/api/risk/check/1")
    assert response.status_code == 200

# === Portfolio Tests ===
def test_create_portfolio():
    response = client.post("/api/portfolios", json={
        "user_id": 1,
        "name": "Test Portfolio",
        "risk_profile": "moderate",
        "total_value": 100000,
        "assets": [{"symbol": "BTC", "amount": 0.1}]
    })
    assert response.status_code == 200

# === Security Tests ===
def test_password_strength():
    from backend.security import security_service
    result = security_service.validate_password_strength("Weak1")
    assert result["score"] < 60
    
    result = security_service.validate_password_strength("Secure123!Pass")
    assert result["score"] >= 80

def test_jwt_token():
    from backend.security import security_service
    token = security_service.generate_token(1, "test@example.com")
    payload = security_service.verify_token(token)
    assert payload is not None
    assert payload["user_id"] == 1

# === Risk Management Tests ===
def test_var_calculation():
    from backend.risk_management import risk_engine
    portfolio = {
        "total_value": 100000,
        "returns": [0.02, -0.01, 0.03, -0.02, 0.01, -0.015, 0.025, -0.01, 0.015, -0.02]
    }
    var = risk_engine.calculate_var(portfolio)
    assert "var_95" in var
    assert var["var_95"] > 0

def test_stress_test():
    from backend.risk_management import risk_engine
    portfolio = {"total_value": 100000}
    stress = risk_engine.stress_test(portfolio)
    assert "scenarios" in stress
    assert len(stress["scenarios"]) == 4

# === ML Engine Tests ===
def test_lstm_prediction():
    from backend.ml_engine import ai_engine
    prices = [67000 + i * 10 for i in range(60)]
    prediction = ai_engine.predict("BTC", prices)
    assert "predicted_price" in prediction
    assert "confidence" in prediction

def test_sentiment_analysis():
    from backend.ml_engine import ai_engine
    sentiment = ai_engine.sentiment.analyze("bullish surge breakout")
    assert sentiment["sentiment"] == "positive"
    assert sentiment["score"] > 0

# === Database Tests ===
def test_database_connection():
    from database.connection import db
    tables = db.get_all_tables()
    assert "users" in tables
    assert "portfolios" in tables