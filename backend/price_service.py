"""
Price Service - Live price data from CoinGecko + fallback
"""
import requests
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

class PriceService:
    def __init__(self):
        self.base_url = "https://api.coingecko.com/api/v3"
        self.crypto_ids = {
            'BTC': 'bitcoin',
            'ETH': 'ethereum',
            'SOL': 'solana',
            'BNB': 'binancecoin',
        }
        self.stock_symbols = {'AAPL', 'MSFT', 'TSLA', 'GOOGL', 'AMZN'}
        self.fallback = True
    
    def get_crypto_price(self, symbol: str) -> Dict:
        try:
            coingecko_id = self.crypto_ids.get(symbol)
            if not coingecko_id:
                return self._fallback_crypto(symbol)
            
            response = requests.get(
                f"{self.base_url}/simple/price",
                params={'ids': coingecko_id, 'vs_currencies': 'usd', 'include_24hr_change': True},
                timeout=5
            )
            data = response.json()
            if coingecko_id in data:
                return {
                    'symbol': symbol,
                    'price': data[coingecko_id]['usd'],
                    'change_24h': data[coingecko_id].get('usd_24h_change', 0),
                    'source': 'coingecko'
                }
            return self._fallback_crypto(symbol)
        except Exception:
            return self._fallback_crypto(symbol)
    
    def get_stock_price(self, symbol: str) -> Dict:
        return self._fallback_stock(symbol)
    
    def _fallback_crypto(self, symbol: str) -> Dict:
        base_prices = {
            'BTC': 67000, 'ETH': 3200, 'SOL': 150, 'BNB': 300
        }
        price = base_prices.get(symbol, 100)
        return {
            'symbol': symbol,
            'price': round(price * random.uniform(0.95, 1.05), 2),
            'change_24h': round(random.uniform(-5, 5), 2),
            'source': 'simulated'
        }
    
    def _fallback_stock(self, symbol: str) -> Dict:
        base_prices = {
            'AAPL': 185, 'MSFT': 380, 'TSLA': 250, 'GOOGL': 140, 'AMZN': 175
        }
        price = base_prices.get(symbol, 100)
        return {
            'symbol': symbol,
            'price': round(price * random.uniform(0.95, 1.05), 2),
            'change_24h': round(random.uniform(-5, 5), 2),
            'source': 'simulated'
        }
    
    def get_all_prices(self, symbols: List[str]) -> List[Dict]:
        prices = []
        for symbol in symbols:
            if symbol in self.crypto_ids:
                prices.append(self.get_crypto_price(symbol))
            elif symbol in self.stock_symbols:
                prices.append(self.get_stock_price(symbol))
        return prices
    
    def get_historical_data(self, symbol: str, days: int = 30) -> List[Dict]:
        data = []
        base_price = self.get_price(symbol)['price']
        for i in range(days, 0, -1):
            date = datetime.now() - timedelta(days=i)
            price = base_price * random.uniform(0.8, 1.2)
            data.append({
                'date': date.strftime('%Y-%m-%d'),
                'price': round(price, 2)
            })
        return data
    
    def get_price(self, symbol: str) -> Dict:
        if symbol in self.crypto_ids:
            return self.get_crypto_price(symbol)
        return self.get_stock_price(symbol)

# Singleton instance
price_service = PriceService()