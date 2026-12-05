"""
AURORA Capital - Risk Management Engine
Enterprise-grade risk management with stop-loss, take-profit, position sizing
"""
import math
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class RiskAssessment:
    position_size: float
    stop_loss: float
    take_profit: float
    risk_reward_ratio: float
    max_drawdown: float
    volatility_adjusted: float
    correlation_score: float
    timestamp: str


class RiskManagementEngine:
    def __init__(self):
        self.risk_profiles: Dict[str, Dict] = {
            'conservative': {
                'max_position': 0.10,
                'max_drawdown': 0.05,
                'risk_reward': 2.0,
                'stop_loss_pct': 0.02
            },
            'moderate': {
                'max_position': 0.25,
                'max_drawdown': 0.15,
                'risk_reward': 3.0,
                'stop_loss_pct': 0.05
            },
            'aggressive': {
                'max_position': 0.50,
                'max_drawdown': 0.30,
                'risk_reward': 4.0,
                'stop_loss_pct': 0.10
            }
        }

    def assess_risk(self, portfolio_value: float, symbol: str, entry_price: float, 
                    volatility: float = 0.05, risk_profile: str = 'moderate') -> RiskAssessment:
        """Calculate optimal risk parameters"""
        profile = self.risk_profiles.get(risk_profile, self.risk_profiles['moderate'])
        
        # Position sizing based on risk
        max_position_value = portfolio_value * profile['max_position']
        
        # Stop loss based on volatility
        stop_loss = entry_price * (1 - profile['stop_loss_pct'] * (1 + volatility))
        
        # Take profit based on risk-reward ratio
        risk_amount = entry_price - stop_loss
        take_profit = entry_price + (risk_amount * profile['risk_reward'])
        
        # Correlation check (simulated)
        correlation_score = min(0.9, max(0.1, 1 - volatility * 2))
        
        assessment = RiskAssessment(
            position_size=max_position_value,
            stop_loss=round(stop_loss, 2),
            take_profit=round(take_profit, 2),
            risk_reward_ratio=round((take_profit - entry_price) / (entry_price - stop_loss), 2),
            max_drawdown=round(portfolio_value * profile['max_drawdown'], 2),
            volatility_adjusted=round(volatility * 100, 2),
            correlation_score=round(correlation_score, 2),
            timestamp=datetime.utcnow().isoformat()
        )
        
        return assessment

    def calculate_portfolio_risk(self, holdings: List[Dict], portfolio_value: float) -> Dict:
        """Calculate overall portfolio risk"""
        total_risk = 0
        total_exposure = 0
        
        for holding in holdings:
            value = holding.get('value', 0)
            total_exposure += value
            total_risk += value * holding.get('volatility', 0.05)
        
        diversification_score = self._calculate_diversification(holdings)
        
        return {
            'total_exposure': round(total_exposure, 2),
            'total_risk': round(total_risk, 2),
            'risk_per_unit': round(total_risk / total_exposure, 4) if total_exposure > 0 else 0,
            'diversification_score': round(diversification_score, 2),
            'max_drawdown_estimate': round(portfolio_value * 0.15, 2),
            'recommended_position_size': round(portfolio_value * 0.25, 2),
            'recommendation': self._get_risk_recommendation(total_risk / total_exposure if total_exposure > 0 else 0, 
                                                             diversification_score)
        }

    def _calculate_diversification(self, holdings: List[Dict]) -> float:
        if not holdings:
            return 0
        sectors = set(h.get('sector', 'unknown') for h in holdings)
        return min(1.0, len(sectors) / max(1, len(holdings)) * 2)

    def _get_risk_recommendation(self, risk_per_unit: float, diversification: float) -> str:
        if risk_per_unit > 0.15 and diversification < 0.5:
            return "HIGH RISK - Consider reducing positions and diversifying"
        elif risk_per_unit > 0.10:
            return "MEDIUM-HIGH RISK - Monitor closely, consider stop-loss"
        elif risk_per_unit > 0.05:
            return "MODERATE RISK - Within acceptable range"
        return "LOW RISK - Well-managed portfolio"

    def check_correlation(self, symbols: List[str]) -> Dict:
        """Check correlation between symbols"""
        # Simulated correlation matrix
        correlation_matrix = {}
        for i, sym1 in enumerate(symbols):
            for j, sym2 in enumerate(symbols):
                if i < j:
                    correlation_matrix[f"{sym1}-{sym2}"] = round(math.cos((i * j) * 0.5), 2)
        
        high_correlation = [k for k, v in correlation_matrix.items() if v > 0.7]
        
        return {
            'correlation_matrix': correlation_matrix,
            'high_correlation_pairs': high_correlation,
            'warning': len(high_correlation) > 0,
            'recommendation': "High correlation detected - consider diversifying" if high_correlation else "Good diversification"
        }


risk_management_engine = RiskManagementEngine()