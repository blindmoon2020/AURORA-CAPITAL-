"""
AURORA Capital - Live Price Data Service
"""
import requests
from datetime import datetime, timedelta
import time
import json

class PriceService:
    """Live price data service with multiple data sources"""
    
    BASE_URLS = {
        'coingecko': 'https://api.coingecko.com/api/v3',
        'binance': 'https://api.binance.com/api/v3',
        'coinbase': 'https://api.coinbase.com/v2'
    }
    
    CRYPTO_IDS = {
        'BTC': 'bitcoin',
        'ETH': 'ethereum',
        'SOL': 'solana',
        'BNB': 'binancecoin',
        'XRP': 'ripple',
        'ADA': 'cardano',
        'DOGE': 'dogecoin',
        'MATIC': 'matic-network'
    }
    
    STOCKS = {
        'AAPL': 'Apple Inc.',
        'MSFT': 'Microsoft Corp.',
        'GOOGL': 'Alphabet Inc.',
        'AMZN': 'Amazon.com Inc.',
        'TSLA': 'Tesla Inc.',
        'NVDA': 'NVIDIA Corp.',
        'META': 'Meta Platforms Inc.',
        'NFLX': 'Netflix Inc.'
    }
    
    def __init__(self):
        self.cache = {}
        self.cache_ttl = 30  # seconds
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'AURORA-Capital/1.0',
            'Accept': 'application/json'
        })
    
    def get_crypto_price(self, symbol: str) -> dict:
        """Get live crypto price from CoinGecko"""
        cache_key = f"crypto_{symbol}"
        if cache_key in self.cache and time.time() - self.cache[cache_key]['timestamp'] < self.cache_ttl:
            return self.cache[cache_key]['data']
        
        coin_id = self.CRYPTO_IDS.get(symbol, symbol.lower())
        
        try:
            # CoinGecko API
            url = f"{self.BASE_URLS['coingecko']}/simple/price"
            params = {
                'ids': coin_id,
                'vs_currencies': 'usd',
                'include_24hr_change': 'true',
                'include_market_cap': 'true'
            }
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if coin_id not in data:
                return {'symbol': symbol, 'price': 0, 'change_24h': 0}
            
            result = {
                'symbol': symbol,
                'price': data[coin_id]['usd'],
                'change_24h': data[coin_id].get('usd_24h_change', 0),
                'market_cap': data[coin_id].get('usd_market_cap', 0),
                'timestamp': datetime.now().isoformat()
            }
            
            self.cache[cache_key] = {'data': result, 'timestamp': time.time()}
            return result
            
        except Exception as e:
            print(f"Error fetching crypto price for {symbol}: {e}")
            return {'symbol': symbol, 'price': 0, 'change_24h': 0}
    
    def get_stock_price(self, symbol: str) -> dict:
        """Get live stock price (simulated for demo)"""
        cache_key = f"stock_{symbol}"
        if cache_key in self.cache and time.time() - self.cache[cache_key]['timestamp'] < self.cache_ttl:
            return self.cache[cache_key]['data']
        
        # Simulated stock prices with realistic volatility
        base_prices = {
            'AAPL': 185, 'MSFT': 380, 'GOOGL': 140, 'AMZN': 165,
            'TSLA': 250, 'NVDA': 480, 'META': 350, 'NFLX': 450
        }
        
        import random
        base_price = base_prices.get(symbol, 100)
        volatility = random.uniform(-0.03, 0.03)  # 3% daily volatility
        current_price = base_price * (1 + volatility)
        change_24h = volatility * 100
        
        result = {
            'symbol': symbol,
            'name': self.STOCKS.get(symbol, symbol),
            'price': round(current_price, 2),
            'change_24h': round(change_24h, 2),
            'timestamp': datetime.now().isoformat()
        }
        
        self.cache[cache_key] = {'data': result, 'timestamp': time.time()}
        return result
    
    def get_all_prices(self, symbols: list) -> dict:
        """Get prices for multiple symbols"""
        result = {}
        for symbol in symbols:
            if symbol in self.CRYPTO_IDS:
                result[symbol] = self.get_crypto_price(symbol)
            else:
                result[symbol] = self.get_stock_price(symbol)
        return result
    
    def get_historical_data(self, symbol: str, days: int = 30) -> list:
        """Get historical price data"""
        # Simulated historical data
        import random
        base_price = 100 if symbol in self.STOCKS else 50000
        
        data = []
        for i in range(days, 0, -1):
            price = base_price * (1 + random.uniform(-0.05, 0.05) * (i / days))
            data.append({
                'date': (datetime.now() - timedelta(days=i)).isoformat(),
                'price': round(price, 2)
            })
        
        return data
    
    def clear_cache(self):
        """Clear the price cache"""
        self.cache = {}
    
    def get_cache_stats(self) -> dict:
        """Get cache statistics"""
        return {
            'cached_symbols': len(self.cache),
            'cache_ttl': self.cache_ttl,
            'cache_entries': list(self.cache.keys())
        }

# Test
if __name__ == '__main__':
    service = PriceService()
    
    print("=== Live Prices ===")
    symbols = ['BTC', 'ETH', 'AAPL', 'MSFT']
    prices = service.get_all_prices(symbols)
    
    for symbol, data in prices.items():
        change = data.get('change_24h', 0)
        color = '🟢' if change >= 0 else '🔴'
        print(f"{color} {symbol}: ${data['price']:,.2f} ({change:+.2f}%)")
    
    print("\n=== Historical Data ===")
    history = service.get_historical_data('BTC', 7)
    for day in history[-3:]:
        print(f"{day['date']}: ${day['price']:,.2f}")
