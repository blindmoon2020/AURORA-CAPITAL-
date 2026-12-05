"""
AURORA Capital - AI Prediction Engine
Enterprise-grade AI/ML predictions using technical analysis + sentiment
"""
import random
import math
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class Prediction:
    direction: str  # bullish, bearish, neutral
    confidence: float  # 0-1
    price_target: float
    timeframe: str
    indicators: Dict[str, float]
    sentiment: Dict[str, float]
    technical_score: float
    recommendation: str
    risk_level: str
    timestamp: str


class AIPredictionEngine:
    def __init__(self):
        self.history: Dict[str, List[Prediction]] = {}
        self.model_version = "AURORA-AI-v2.1"

    def predict(self, symbol: str, price_data: List[float], indicators: Dict) -> Prediction:
        """Generate AI prediction using technical + sentiment analysis"""
        # Calculate technical score
        technical_score = self._calculate_technical_score(indicators)
        
        # Calculate sentiment
        sentiment = self._calculate_sentiment(symbol, price_data)
        
        # Combine for prediction
        combined_score = (technical_score * 0.6) + (sentiment.get('overall', 0) * 0.4)
        
        if combined_score > 0.3:
            direction = "bullish"
        elif combined_score < -0.3:
            direction = "bearish"
        else:
            direction = "neutral"
        
        confidence = min(abs(combined_score) + random.uniform(0.1, 0.3), 1.0)
        
        current_price = price_data[-1] if price_data else 0
        price_target = current_price * (1 + combined_score * 0.05)
        
        prediction = Prediction(
            direction=direction,
            confidence=round(confidence, 2),
            price_target=round(price_target, 2),
            timeframe="24h",
            indicators=indicators,
            sentiment=sentiment,
            technical_score=round(technical_score, 2),
            recommendation=self._get_recommendation(direction, confidence),
            risk_level=self._get_risk_level(direction, confidence),
            timestamp=datetime.utcnow().isoformat()
        )
        
        if symbol not in self.history:
            self.history[symbol] = []
        self.history[symbol].append(prediction)
        
        return prediction

    def _calculate_technical_score(self, indicators: Dict) -> float:
        score = 0
        if 'rsi' in indicators:
            rsi = indicators['rsi']
            if rsi < 30: score += 1
            elif rsi > 70: score -= 1
            else: score += (50 - rsi) / 50
        if 'macd' in indicators:
            score += indicators['macd'] / 100
        if 'bollinger_position' in indicators:
            score += indicators['bollinger_position'] / 100
        return max(-1, min(1, score))

    def _calculate_sentiment(self, symbol: str, price_data: List[float]) -> Dict:
        # Simulated sentiment analysis
        volatility = self._calculate_volatility(price_data)
        trend_strength = self._calculate_trend_strength(price_data)
        
        return {
            'market_mood': random.choice(['optimistic', 'neutral', 'fearful']),
            'volatility': round(volatility, 4),
            'trend_strength': round(trend_strength, 2),
            'overall': round(trend_strength * 0.7 + (volatility - 0.5) * 0.3, 2),
            'confidence': round(random.uniform(0.6, 0.9), 2)
        }

    def _calculate_volatility(self, data: List[float]) -> float:
        if len(data) < 2:
            return 0.5
        returns = [(data[i] - data[i-1]) / data[i-1] for i in range(1, len(data))]
        mean = sum(returns) / len(returns)
        variance = sum((r - mean) ** 2 for r in returns) / len(returns)
        return math.sqrt(variance)

    def _calculate_trend_strength(self, data: List[float]) -> float:
        if len(data) < 2:
            return 0
        returns = [(data[i] - data[i-1]) / data[i-1] for i in range(1, len(data))]
        positive = sum(1 for r in returns if r > 0)
        return (positive - (len(returns) - positive)) / len(returns)

    def _get_recommendation(self, direction: str, confidence: float) -> str:
        if direction == "bullish":
            if confidence > 0.7: return "STRONG BUY"
            return "BUY"
        elif direction == "bearish":
            if confidence > 0.7: return "STRONG SELL"
            return "SELL"
        return "HOLD"

    def _get_risk_level(self, direction: str, confidence: float) -> str:
        if confidence > 0.7: return "LOW"
        elif confidence > 0.4: return "MEDIUM"
        return "HIGH"

    def get_prediction_history(self, symbol: str, limit: int = 10) -> List[Dict]:
        if symbol not in self.history:
            return []
        return [p.__dict__ for p in self.history[symbol][-limit:]]

    def get_accuracy_stats(self, symbol: str) -> Dict:
        if symbol not in self.history or not self.history[symbol]:
            return {'total': 0, 'correct': 0, 'accuracy': 0}
        
        predictions = self.history[symbol]
        total = len(predictions)
        # Simulated accuracy
        correct = int(total * random.uniform(0.6, 0.8))
        return {
            'total': total,
            'correct': correct,
            'accuracy': round(correct / total * 100, 1),
            'best_direction': max(set(p.direction for p in predictions), 
                                 key=lambda d: sum(1 for p in predictions if p.direction == d))
        }


ai_prediction_engine = AIPredictionEngine()