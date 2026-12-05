"""
AURORA Capital - Advanced Risk Management
VaR, Stress Testing, Portfolio Rebalancing, Risk Dashboard
"""
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RiskManagementEngine:
    """Advanced risk management with VaR, stress testing, and rebalancing"""
    
    def __init__(self):
        self.var_confidence = 0.95
        self.var_window = 30  # days
    
    # === Value at Risk ===
    def calculate_var(self, portfolio: Dict, confidence: float = 0.95) -> Dict:
        """Calculate Value at Risk"""
        returns = portfolio.get('returns', [])
        if not returns:
            return {'var_95': 0, 'var_99': 0, 'method': 'none'}
        
        # Historical VaR
        sorted_returns = np.sort(returns)
        var_95_index = int(len(sorted_returns) * 0.05)
        var_99_index = int(len(sorted_returns) * 0.01)
        
        var_95 = -sorted_returns[var_95_index]
        var_99 = -sorted_returns[var_99_index]
        
        # Parametric VaR
        mean = np.mean(returns)
        std = np.std(returns)
        parametric_var_95 = -(mean - 1.645 * std)
        parametric_var_99 = -(mean - 2.326 * std)
        
        return {
            'var_95': float(var_95),
            'var_99': float(var_99),
            'parametric_var_95': float(parametric_var_95),
            'parametric_var_99': float(parametric_var_99),
            'confidence': confidence,
            'window': self.var_window,
            'method': 'historical'
        }
    
    # === Stress Testing ===
    def stress_test(self, portfolio: Dict, scenarios: List[str] = None) -> Dict:
        """Run stress tests on portfolio"""
        if scenarios is None:
            scenarios = ['market_crash', 'volatility_spike', 'interest_rate_hike', 'currency_crisis']
        
        results = {}
        for scenario in scenarios:
            if scenario == 'market_crash':
                impact = -portfolio.get('total_value', 0) * 0.30
                description = "30% market crash"
            elif scenario == 'volatility_spike':
                impact = -portfolio.get('total_value', 0) * 0.15
                description = "Volatility spike 50%"
            elif scenario == 'interest_rate_hike':
                impact = -portfolio.get('total_value', 0) * 0.10
                description = "Interest rate hike 1%"
            elif scenario == 'currency_crisis':
                impact = -portfolio.get('total_value', 0) * 0.20
                description = "Currency crisis"
            else:
                impact = -portfolio.get('total_value', 0) * 0.25
                description = scenario
            
            results[scenario] = {
                'impact': float(impact),
                'description': description,
                'severity': 'high' if abs(impact) > 0.2 * portfolio.get('total_value', 0) else 'medium'
            }
        
        return {
            'scenarios': results,
            'worst_case': min(results.values(), key=lambda x: x['impact']),
            'timestamp': datetime.now().isoformat()
        }
    
    # === Portfolio Rebalancing ===
    def calculate_rebalancing(self, portfolio: Dict, target_allocation: Dict) -> Dict:
        """Calculate rebalancing needs"""
        current_allocation = portfolio.get('assets', {})
        rebalancing = {}
        
        for asset, target_pct in target_allocation.items():
            current_pct = current_allocation.get(asset, 0)
            difference = target_pct - current_pct
            
            if abs(difference) > 0.05:  # 5% threshold
                rebalancing[asset] = {
                    'current_pct': float(current_pct),
                    'target_pct': float(target_pct),
                    'difference': float(difference),
                    'action': 'buy' if difference > 0 else 'sell',
                    'amount': float(portfolio.get('total_value', 0) * difference)
                }
        
        return {
            'needs_rebalancing': len(rebalancing) > 0,
            'actions': rebalancing,
            'total_value': float(portfolio.get('total_value', 0)),
            'timestamp': datetime.now().isoformat()
        }
    
    # === Risk Dashboard Data ===
    def get_risk_dashboard(self, portfolio: Dict) -> Dict:
        """Get comprehensive risk dashboard data"""
        var = self.calculate_var(portfolio)
        stress = self.stress_test(portfolio)
        
        return {
            'var': var,
            'stress_test': stress,
            'risk_level': self._calculate_risk_level(var, stress),
            'alerts': self._generate_alerts(var, stress),
            'recommendations': self._generate_risk_recommendations(var, stress),
            'timestamp': datetime.now().isoformat()
        }
    
    def _calculate_risk_level(self, var: Dict, stress: Dict) -> str:
        """Calculate overall risk level"""
        var_95 = var.get('var_95', 0)
        worst_stress = stress.get('worst_case', {}).get('impact', 0)
        
        if var_95 < 0.1 and worst_stress > -0.2:
            return 'low'
        elif var_95 < 0.2 and worst_stress > -0.4:
            return 'medium'
        else:
            return 'high'
    
    def _generate_alerts(self, var: Dict, stress: Dict) -> List[Dict]:
        """Generate risk alerts"""
        alerts = []
        
        if var.get('var_95', 0) > 0.2:
            alerts.append({
                'type': 'warning',
                'message': 'High VaR detected',
                'severity': 'medium'
            })
        
        if stress.get('worst_case', {}).get('impact', 0) < -0.3:
            alerts.append({
                'type': 'critical',
                'message': 'Portfolio vulnerable to stress scenarios',
                'severity': 'high'
            })
        
        return alerts
    
    def _generate_risk_recommendations(self, var: Dict, stress: Dict) -> List[str]:
        """Generate risk recommendations"""
        recommendations = []
        
        if var.get('var_95', 0) > 0.15:
            recommendations.append("Consider reducing portfolio exposure")
        
        if stress.get('worst_case', {}).get('impact', 0) < -0.25:
            recommendations.append("Hedge against market crash scenario")
        
        recommendations.append("Monitor portfolio daily")
        
        return recommendations
    
    # === Stop-Loss / Take-Profit ===
    def set_risk_rules(self, portfolio_id: int, rules: Dict) -> Dict:
        """Set risk rules for portfolio"""
        return {
            'portfolio_id': portfolio_id,
            'rules': rules,
            'updated_at': datetime.now().isoformat()
        }
    
    def check_portfolio(self, portfolio_id: int, current_prices: Dict) -> Dict:
        """Check portfolio risk status"""
        # Simulated check
        return {
            'portfolio_id': portfolio_id,
            'status': 'healthy',
            'stop_loss_triggered': False,
            'take_profit_triggered': False,
            'check_time': datetime.now().isoformat()
        }


# Singleton instance
risk_engine = RiskManagementEngine()