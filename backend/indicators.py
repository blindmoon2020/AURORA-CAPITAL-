"""AURORA Capital - Technical Indicators"""

import numpy as np
import pandas as pd

class TechnicalIndicators:
    """Calculate technical indicators"""
    
    @staticmethod
    def rsi(prices: list, period: int = 14) -> list:
        """Calculate RSI (Relative Strength Index)"""
        if len(prices) < period + 1:
            return []
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = pd.Series(gains).rolling(window=period).mean().values
        avg_loss = pd.Series(losses).rolling(window=period).mean().values
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        rsi = np.where(np.isinf(rsi), 100, rsi)
        rsi = np.where(np.isnan(rsi), 50, rsi)
        
        return [round(x, 2) for x in rsi]
    
    @staticmethod
    def macd(prices: list, fast: int = 12, slow: int = 26, signal: int = 9) -> dict:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        prices_series = pd.Series(prices)
        
        ema_fast = prices_series.ewm(span=fast, adjust=False).mean()
        ema_slow = prices_series.ewm(span=slow, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line
        
        return {
            'macd': round(macd_line.iloc[-1], 4),
            'signal': round(signal_line.iloc[-1], 4),
            'histogram': round(histogram.iloc[-1], 4),
            'trend': 'bullish' if macd_line.iloc[-1] > signal_line.iloc[-1] else 'bearish'
        }
    
    @staticmethod
    def bollinger_bands(prices: list, period: int = 20, std_dev: int = 2) -> dict:
        """Calculate Bollinger Bands"""
        prices_series = pd.Series(prices)
        
        middle = prices_series.rolling(window=period).mean()
        std = prices_series.rolling(window=period).std()
        
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        current_price = prices[-1]
        if current_price >= upper.iloc[-1]:
            position = 'above_upper'
        elif current_price <= lower.iloc[-1]:
            position = 'below_lower'
        elif current_price > middle.iloc[-1]:
            position = 'above_middle'
        else:
            position = 'below_middle'
        
        return {
            'upper': round(upper.iloc[-1], 2),
            'middle': round(middle.iloc[-1], 2),
            'lower': round(lower.iloc[-1], 2),
            'position': position,
            'bandwidth': round((upper.iloc[-1] - lower.iloc[-1]) / middle.iloc[-1] * 100, 2)
        }
    
    @staticmethod
    def stochastic_oscillator(prices: list, period: int = 14, smooth_k: int = 3, smooth_d: int = 3) -> dict:
        """Calculate Stochastic Oscillator"""
        prices_series = pd.Series(prices)
        
        low_min = prices_series.rolling(window=period).min()
        high_max = prices_series.rolling(window=period).max()
        
        k = (prices_series - low_min) / (high_max - low_min) * 100
        k_smooth = k.rolling(window=smooth_k).mean()
        d = k_smooth.rolling(window=smooth_d).mean()
        
        if k_smooth.iloc[-1] < 20:
            signal = 'oversold'
        elif k_smooth.iloc[-1] > 80:
            signal = 'overbought'
        else:
            signal = 'neutral'
        
        return {
            'k': round(k_smooth.iloc[-1], 2),
            'd': round(d.iloc[-1], 2),
            'signal': signal
        }
    
    @staticmethod
    def atr(prices: list, period: int = 14) -> float:
        """Calculate Average True Range (ATR) for volatility"""
        prices_series = pd.Series(prices)
        
        high_low = prices_series.diff().abs()
        tr = high_low.rolling(window=period).mean()
        
        return round(tr.iloc[-1], 2)

def calculate_all_indicators(prices: list) -> dict:
    """Calculate all technical indicators"""
    indicators = TechnicalIndicators()
    
    return {
        'rsi': indicators.rsi(prices),
        'macd': indicators.macd(prices),
        'bollinger_bands': indicators.bollinger_bands(prices),
        'stochastic': indicators.stochastic_oscillator(prices),
        'atr': indicators.atr(prices)
    }