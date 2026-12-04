import backtrader as bt
import pandas as pd
import numpy as np
from datetime import datetime

class AURORAStrategy(bt.Strategy):
    """AURORA Capital Trading Strategy"""
    
    params = (
        ('period', 14),  # RSI period
        ('buy_threshold', 30),  # Buy when RSI < 30
        ('sell_threshold', 70),  # Sell when RSI > 70
        ('position_size', 100),  # Position size
    )
    
    def __init__(self):
        self.rsi = bt.indicators.RSI(period=self.params.period)
        self.order = None
        self.trades = []
    
    def notify_order(self, order):
        if order.status in [order.Submitted, order.Accepted]:
            return  # Still pending
        
        if order.status == order.Completed:
            if order.isbuy():
                self.trades.append({
                    'type': 'buy',
                    'price': round(order.executed.price, 2),
                    'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                })
            else:
                self.trades.append({
                    'type': 'sell',
                    'price': round(order.executed.price, 2),
                    'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                })
        
        self.order = None
    
    def next(self):
        if not self.order:
            if self.rsi[0] < self.params.buy_threshold:
                self.order = self.buy(size=self.params.position_size)
            elif self.rsi[0] > self.params.sell_threshold:
                self.order = self.sell(size=self.params.position_size)

def generate_sample_data():
    """Generate sample price data"""
    np.random.seed(42)
    prices = []
    price = 100
    for i in range(100):
        price = price * (1 + np.random.normal(0, 0.02))
        prices.append(price)
    
    df = pd.DataFrame({
        'open': prices,
        'high': [p * 1.01 for p in prices],
        'low': [p * 0.99 for p in prices],
        'close': prices,
        'volume': [1000000] * len(prices)
    })
    
    df.set_index(pd.date_range('2024-01-01', periods=len(df), freq='h'), inplace=True)
    return df

def run_backtest(df):
    """Run backtest on given data"""
    cerebro = bt.Cerebro()
    
    # Convert DataFrame to backtrader data
    data = bt.feeds.PandasData(dataname=df)
    cerebro.adddata(data)
    cerebro.addstrategy(AURORAStrategy)
    
    # Set initial capital
    cerebro.broker.setcash(10000)
    
    # Run backtest
    results = cerebro.run()
    strategy = results[0]
    
    # Get results
    final_value = cerebro.broker.getvalue()
    initial_value = 10000
    profit = final_value - initial_value
    
    return {
        'final_value': round(final_value, 2),
        'initial_value': initial_value,
        'profit': round(profit, 2),
        'profit_percent': round((profit / initial_value) * 100, 2),
        'trades': strategy.trades,
        'total_trades': len(strategy.trades)
    }

def run_sample_backtest():
    """Run a sample backtest"""
    df = generate_sample_data()
    result = run_backtest(df)
    return result

if __name__ == '__main__':
    result = run_sample_backtest()
    print(json.dumps(result, indent=2))