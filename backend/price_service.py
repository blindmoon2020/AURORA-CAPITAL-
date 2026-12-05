"""
Price Service - Live price data from Binance + Yahoo Finance + CoinGecko fallback
"""
import requests
import random
import time
import threading
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PriceService:
    def __init__(self):
        self.crypto_ids = {
            'BTC': 'bitcoin',
            'ETH': 'ethereum',
            'SOL': 'solana',
            'BNB': 'binancecoin',
            'XRP': 'ripple',
        }
        self.stock_symbols = {'AAPL', 'MSFT', 'TSLA', 'GOOGL', 'AMZN', 'NVDA'}
        self._cache = {}
        self._cache_expiry = 30  # seconds
        self._lock = threading.Lock()
        self._last_update = {}

    def get_price(self, symbol: str) -> Dict:
        """Get price with cache"""
        now = time.time()
        with self._lock:
            if symbol in self._cache and now - self._cache[symbol]['time'] < self._cache_expiry:
                return self._cache[symbol]['data']
        
        if symbol in self.crypto_ids:
            data = self._get_binance_price(symbol)
        else:
            data = self._get_stock_price(symbol)
        
        with self._lock:
            self._cache[symbol] = {'data': data, 'time': time.time()}
            self._last_update[symbol] = datetime.now().isoformat()
        
        return data

    def _get_binance_price(self, symbol: str) -> Dict:
        """Get crypto price from Binance API"""
        try:
            response = requests.get(
                f"https://api.binance.com/api/v3/ticker/price",
                params={'symbol': f'{symbol}USDT'},
                timeout=5
            )
            if response.status_code == 200:
                price = float(response.json()['price'])
                return {
                    'symbol': symbol,
                    'price': price,
                    'source': 'binance',
                    'timestamp': datetime.now().isoformat()
                }
        except Exception as e:
            logger.warning(f"Binance API failed: {e}")
        
        # Fallback to CoinGecko
        return self._get_coingecko_price(symbol)

    def _get_coingecko_price(self, symbol: str) -> Dict:
        """Get crypto price from CoinGecko API"""
        try:
            coingecko_id = self.crypto_ids.get(symbol)
            if not coingecko_id:
                return self._simulated_crypto(symbol)
            
            response = requests.get(
                "https://api.coingecko.com/api/v3/simple/price",
                params={'ids': coingecko_id, 'vs_currencies': 'usd', 'include_24hr_change': True},
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                if coingecko_id in data:
                    return {
                        'symbol': symbol,
                        'price': data[coingecko_id]['usd'],
                        'change_24h': data[coingecko_id].get('usd_24h_change', 0),
                        'source': 'coingecko',
                        'timestamp': datetime.now().isoformat()
                    }
        except Exception as e:
            logger.warning(f"CoinGecko API failed: {e}")
        
        return self._simulated_crypto(symbol)

    def _get_stock_price(self, symbol: str) -> Dict:
        """Get stock price from Yahoo Finance API"""
        try:
            response = requests.get(
                f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
                params={'range': '1d', 'interval': '1d'},
                headers={'User-Agent': 'Mozilla/5.0'},
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                chart = data['chart']['result'][0]
                price = chart['meta']['regularMarketPrice']
                prev_close = chart['meta'].get('chartPreviousClose', price)
                change_pct = ((price - prev_close) / prev_close) * 100
                return {
                    'symbol': symbol,
                    'price': price,
                    'change_24h': change_pct,
                    'source': 'yahoo_finance',
                    'timestamp': datetime.now().isoformat()
                }
        except Exception as e:
            logger.warning(f"Yahoo Finance API failed: {e}")
        
        return self._simulated_stock(symbol)

    def _simulated_crypto(self, symbol: str) -> Dict:
        """Simulated crypto price (fallback)"""
        base_prices = {
            'BTC': 67000, 'ETH': 3200, 'SOL': 150, 'BNB': 300, 'XRP': 0.5
        }
        price = base_prices.get(symbol, 100)
        return {
            'symbol': symbol,
            'price': round(price * random.uniform(0.95, 1.05), 2),
            'change_24h': round(random.uniform(-5, 5), 2),
            'source': 'simulated',
            'timestamp': datetime.now().isoformat()
        }

    def _simulated_stock(self, symbol: str) -> Dict:
        """Simulated stock price (fallback)"""
        base_prices = {
            'AAPL': 185, 'MSFT': 380, 'TSLA': 250, 'GOOGL': 140, 'AMZN': 175, 'NVDA': 450
        }
        price = base_prices.get(symbol, 100)
        return {
            'symbol': symbol,
            'price': round(price * random.uniform(0.95, 1.05), 2),
            'change_24h': round(random.uniform(-5, 5), 2),
            'source': 'simulated',
            'timestamp': datetime.now().isoformat()
        }

    def get_all_prices(self, symbols: List[str]) -> List[Dict]:
        """Get prices for multiple symbols"""
        return [self.get_price(s) for s in symbols]

    def get_historical_data(self, symbol: str, days: int = 30) -> List[Dict]:
        """Get historical price data"""
        try:
            if symbol in self.crypto_ids:
                response = requests.get(
                    "https://api.coingecko.com/api/v3/coins/bitcoin/market_chart",
                    params={'vs_currency': 'usd', 'days': days},
                    timeout=10
                )
                if response.status_code == 200:
                    data = response.json()
                    prices = data.get('prices', [])
                    result = []
                    for i in range(0, len(prices), max(1, len(prices)//days)):
                        ts, price = prices[i]
                        result.append({
                            'date': datetime.fromtimestamp(ts/1000).strftime('%Y-%m-%d'),
                            'price': price
                        })
                    return result
        except Exception as e:
            logger.warning(f"Historical data API failed: {e}")
        
        # Fallback: simulate historical data
        return self._simulated_history(symbol, days)

    def _simulated_history(self, symbol: str, days: int) -> List[Dict]:
        """Simulate historical data"""
        base_price = self.get_price(symbol)['price']
        data = []
        price = base_price * 0.8
        for i in range(days, 0, -1):
            price *= random.uniform(0.98, 1.02)
            data.append({
                'date': (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d'),
                'price': round(price, 2)
            })
        return data

    def get_orderbook(self, symbol: str) -> Dict:
        """Get order book data"""
        try:
            response = requests.get(
                f"https://api.binance.com/api/v3/depth",
                params={'symbol': f'{symbol}USDT', 'limit': 20},
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                return {
                    'symbol': symbol,
                    'bids': [[float(p), float(q)] for p, q in data['bids']],
                    'asks': [[float(p), float(q)] for p, q in data['asks']],
                    'source': 'binance',
                    'timestamp': datetime.now().isoformat()
                }
        except Exception as e:
            logger.warning(f"Orderbook API failed: {e}")
        
        return self._simulated_orderbook(symbol)

    def _simulated_orderbook(self, symbol: str) -> Dict:
        """Simulated order book"""
        base_price = self._simulated_crypto(symbol)['price']
        bids = [[base_price - i*10, random.uniform(1, 100)] for i in range(10)]
        asks = [[base_price + i*10, random.uniform(1, 100)] for i in range(10)]
        return {
            'symbol': symbol,
            'bids': bids,
            'asks': asks,
            'source': 'simulated',
            'timestamp': datetime.now().isoformat()
        }

# Singleton instance
price_service = PriceService()