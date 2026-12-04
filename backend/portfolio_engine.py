"""AURORA Capital Portfolio Recommendation Engine"""

import numpy as np
import pandas as pd
from datetime import datetime

class PortfolioEngine:
    """Generate profitable portfolio recommendations based on technical and fundamental analysis"""
    
    @staticmethod
    def generate_portfolio(prices: dict, volumes: dict, fundamentals: dict, risk_profile: str = 'balanced') -> dict:
        """Generate portfolio recommendation"""
        
        # Calculate technical scores for each asset
        from technical_analysis import generate_full_analysis
        from fundamental_analysis import analyze_fundamentals
        
        asset_scores = {}
        
        for symbol, price_data in prices.items():
            prices_list = list(price_data['close'].values)
            volumes_list = list(price_data['volume'].values)
            
            # Technical analysis
            technical = generate_full_analysis(prices_list, volumes_list)
            
            # Fundamental analysis
            fundamental = analyze_fundamentals(symbol)
            
            # Calculate composite score
            score = PortfolioEngine._calculate_score(technical, fundamental)
            
            asset_scores[symbol] = {
                'score': score,
                'technical': technical,
                'fundamental': fundamental,
                'recommendation': PortfolioEngine._get_recommendation(score, risk_profile)
            }
        
        # Allocate weights based on scores
        weights = PortfolioEngine._allocate_weights(asset_scores, risk_profile)
        
        return {
            'assets': asset_scores,
            'allocation': weights,
            'expected_return': PortfolioEngine._estimate_return(asset_scores, risk_profile),
            'risk_level': risk_profile,
            'generated_at': datetime.now().isoformat()
        }
    
    @staticmethod
    def _calculate_score(technical: dict, fundamental: dict) -> float:
        """Calculate composite score from 0-100"""
        score = 0
        
        # Technical score (60%)
        # Fibonacci levels proximity
        if technical.get('fibonacci'):
            score += 20
        
        # Support/Resistance
        if technical.get('support_resistance'):
            score += 15
        
        # Volume Profile POC proximity
        if technical.get('volume_profile'):
            score += 15
        
        # Price Action patterns
        if technical.get('price_action', {}).get('patterns'):
            score += 10
        
        # Smart Money signal
        if technical.get('smart_money', {}).get('smart_money_signal') == 'bullish':
            score += 10
        
        # Fundamental score (40%)
        # Sentiment
        if fundamental.get('sentiment') == 'bullish':
            score += 20
        elif fundamental.get('sentiment') == 'neutral':
            score += 10
        
        # News impact
        high_impact_news = [n for n in fundamental.get('news', []) if n.get('impact') == 'high']
        score += min(len(high_impact_news) * 5, 10)
        
        return min(score, 100)
    
    @staticmethod
    def _get_recommendation(score: float, risk_profile: str) -> str:
        """Get recommendation based on score and risk profile"""
        if risk_profile == 'conservative':
            if score >= 70:
                return 'BUY'
            elif score >= 50:
                return 'HOLD'
            else:
                return 'SELL'
        elif risk_profile == 'balanced':
            if score >= 60:
                return 'BUY'
            elif score >= 40:
                return 'HOLD'
            else:
                return 'SELL'
        else:  # aggressive
            if score >= 50:
                return 'BUY'
            elif score >= 30:
                return 'HOLD'
            else:
                return 'SELL'
    
    @staticmethod
    def _allocate_weights(asset_scores: dict, risk_profile: str) -> dict:
        """Allocate portfolio weights"""
        weights = {}
        
        if risk_profile == 'conservative':
            # Equal weight with slight preference for high scores
            for symbol, data in asset_scores.items():
                weights[symbol] = 1.0 / len(asset_scores)
        elif risk_profile == 'balanced':
            # Weight by score
            total_score = sum(d['score'] for d in asset_scores.values())
            for symbol, data in asset_scores.items():
                weights[symbol] = data['score'] / total_score
        else:  # aggressive
            # Concentrate in top performers
            sorted_scores = sorted(asset_scores.items(), key=lambda x: x[1]['score'], reverse=True)
            weights = {sorted_scores[0][0]: 0.5}
            weights[sorted_scores[1][0]] = 0.3
            weights[sorted_scores[2][0]] = 0.15
            weights[sorted_scores[3][0]] = 0.05
        
        return weights
    
    @staticmethod
    def _estimate_return(asset_scores: dict, risk_profile: str) -> float:
        """Estimate portfolio return"""
        if risk_profile == 'conservative':
            base_return = 0.05
        elif risk_profile == 'balanced':
            base_return = 0.10
        else:
            base_return = 0.15
        
        # Adjust based on average score
        avg_score = sum(d['score'] for d in asset_scores.values()) / len(asset_scores)
        return base_return * (avg_score / 50)