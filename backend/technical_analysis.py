import numpy as np
import pandas as pd
from datetime import datetime

class TechnicalAnalyzer:
    """AURORA Capital Technical Analysis Engine"""
    
    @staticmethod
    def fibonacci_levels(prices: list) -> dict:
        """Calculate Fibonacci retracement levels"""
        if len(prices) < 2:
            return {}
        
        high = max(prices)
        low = min(prices)
        diff = high - low
        
        levels = {
            '0.0': high,
            '0.236': high - (diff * 0.236),
            '0.382': high - (diff * 0.382),
            '0.5': high - (diff * 0.5),
            '0.618': high - (diff * 0.618),
            '0.786': high - (diff * 0.786),
            '1.0': low,
            '1.272': high + (diff * 0.272),
            '1.618': high + (diff * 0.618)
        }
        
        return {k: round(v, 2) for k, v in levels.items()}
    
    @staticmethod
    def support_resistance(prices: list, window: int = 20) -> dict:
        """Identify support and resistance levels"""
        if len(prices) < window:
            return {}
        
        # Find local maxima and minima
        resistance_levels = []
        support_levels = []
        
        for i in range(window, len(prices) - window):
            segment = prices[i-window:i+window]
            if prices[i] == max(segment):
                resistance_levels.append(prices[i])
            if prices[i] == min(segment):
                support_levels.append(prices[i])
        
        # Cluster levels within 1% of each other
        def cluster_levels(levels, threshold=0.01):
            if not levels:
                return []
            levels = sorted(levels)
            clusters = [levels[0]]
            for level in levels[1:]:
                if abs(level - clusters[-1]) / clusters[-1] > threshold:
                    clusters.append(level)
                else:
                    clusters[-1] = (clusters[-1] + level) / 2
            return [round(c, 2) for c in clusters[:5]]
        
        return {
            'support': cluster_levels(support_levels),
            'resistance': cluster_levels(resistance_levels)
        }
    
    @staticmethod
    def volume_profile(prices: list, volumes: list) -> dict:
        """Calculate volume profile"""
        if len(prices) == 0 or len(volumes) == 0:
            return {}
        
        # Calculate volume by price level
        price_levels = np.linspace(min(prices), max(prices), 20)
        volume_by_price = []
        
        for i in range(len(price_levels) - 1):
            mask = (np.array(prices) >= price_levels[i]) & (np.array(prices) < price_levels[i+1])
            volume_by_price.append(np.sum(np.array(volumes)[mask]))
        
        # Find POC (Point of Control)
        poc_index = np.argmax(volume_by_price)
        poc_price = (price_levels[poc_index] + price_levels[poc_index+1]) / 2
        
        # Find Value Area (70% of volume)
        total_volume = sum(volume_by_price)
        value_area_volume = total_volume * 0.7
        value_area_prices = []
        cumulative = 0
        
        for i in range(len(volume_by_price)):
            cumulative += volume_by_price[i]
            if cumulative >= value_area_volume:
                value_area_prices = [price_levels[0], price_levels[i+1]]
                break
        
        return {
            'poc': round(poc_price, 2),
            'value_area_high': round(value_area_prices[1], 2) if value_area_prices else 0,
            'value_area_low': round(value_area_prices[0], 2) if value_area_prices else 0
        }
    
    @staticmethod
    def price_action(prices: list) -> dict:
        """Advanced Price Action Analysis"""
        if len(prices) < 10:
            return {}
        
        current_price = prices[-1]
        
        # Candlestick patterns
        patterns = []
        
        # Doji (indecision)
        if abs(prices[-1] - prices[-2]) < 0.005:
            patterns.append('doji')
        
        # Bullish engulfing
        if len(prices) >= 3:
            if prices[-2] < prices[-3] and prices[-1] > prices[-2] and prices[-1] > prices[-3]:
                patterns.append('bullish_engulfing')
            if prices[-2] > prices[-3] and prices[-1] < prices[-2] and prices[-1] < prices[-3]:
                patterns.append('bearish_engulfing')
        
        # Hammer
        if len(prices) >= 2:
            if prices[-1] > prices[-2] and (prices[-1] - prices[-2]) > 0.02:
                patterns.append('hammer')
        
        # Shooting Star
        if len(prices) >= 2:
            if prices[-1] < prices[-2] and (prices[-2] - prices[-1]) > 0.02:
                patterns.append('shooting_star')
        
        # Trend
        if prices[-1] > prices[-5] * 1.05:
            trend = 'strong_bullish'
        elif prices[-1] > prices[-5] * 1.02:
            trend = 'bullish'
        elif prices[-1] < prices[-5] * 0.95:
            trend = 'strong_bearish'
        elif prices[-1] < prices[-5] * 0.98:
            trend = 'bearish'
        else:
            trend = 'sideways'
        
        return {
            'patterns': patterns,
            'trend': trend,
            'current_price': round(current_price, 2)
        }
    
    @staticmethod
    def smart_money_analysis(prices: list, volumes: list) -> dict:
        """Smart Money Concepts (SMC)"""
        if len(prices) < 20:
            return {}
        
        # Identify order blocks
        order_blocks = []
        for i in range(5, len(prices) - 5):
            # Bullish order block: price drops then rises
            if prices[i] < min(prices[i-5:i]) and prices[i+1] > prices[i]:
                order_blocks.append({
                    'type': 'bullish',
                    'price': round(prices[i], 2),
                    'time': i
                })
            # Bearish order block: price rises then drops
            if prices[i] > max(prices[i-5:i]) and prices[i+1] < prices[i]:
                order_blocks.append({
                    'type': 'bearish',
                    'price': round(prices[i], 2),
                    'time': i
                })
        
        # Liquidity pools (where stop losses likely are)
        liquidity_pools = []
        for i in range(5, len(prices) - 5):
            if prices[i] == max(prices[i-5:i+1]) and i > 5:
                liquidity_pools.append({
                    'type': 'buy_stop',
                    'price': round(prices[i], 2),
                    'time': i
                })
            if prices[i] == min(prices[i-5:i+1]) and i > 5:
                liquidity_pools.append({
                    'type': 'sell_stop',
                    'price': round(prices[i], 2),
                    'time': i
                })
        
        return {
            'order_blocks': order_blocks[:10],
            'liquidity_pools': liquidity_pools[:10],
            'smart_money_signal': 'bullish' if len([ob for ob in order_blocks if ob['type'] == 'bullish']) > len([ob for ob in order_blocks if ob['type'] == 'bearish']) else 'bearish'
        }

def generate_full_analysis(prices: list, volumes: list = None) -> dict:
    """Generate complete technical analysis"""
    if volumes is None:
        volumes = [1000000] * len(prices)
    
    analyzer = TechnicalAnalyzer()
    
    return {
        'fibonacci': analyzer.fibonacci_levels(prices),
        'support_resistance': analyzer.support_resistance(prices),
        'volume_profile': analyzer.volume_profile(prices, volumes),
        'price_action': analyzer.price_action(prices),
        'smart_money': analyzer.smart_money_analysis(prices, volumes)
    }