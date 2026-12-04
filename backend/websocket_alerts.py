"""AURORA Capital - WebSocket Price Alerts"""

import asyncio
import json
import websockets
from datetime import datetime

class PriceAlertSystem:
    """WebSocket-based price alert system"""
    
    def __init__(self):
        self.clients = set()
        self.alerts = {}
    
    async def register(self, websocket):
        """Register a new client"""
        self.clients.add(websocket)
        await websocket.send(json.dumps({
            'type': 'connected',
            'message': 'Connected to AURORA Capital Alert System',
            'timestamp': datetime.now().isoformat()
        }))
    
    async def unregister(self, websocket):
        """Unregister a client"""
        self.clients.remove(websocket)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all clients"""
        if self.clients:
            await asyncio.gather(
                *[client.send(json.dumps(message)) for client in self.clients]
            )
    
    async def set_alert(self, symbol: str, price: float, type: str):
        """Set a price alert"""
        alert_id = f"{symbol}_{type}_{price}"
        self.alerts[alert_id] = {
            'symbol': symbol,
            'price': price,
            'type': type,
            'created': datetime.now().isoformat()
        }
        
        message = {
            'type': 'alert_set',
            'alert_id': alert_id,
            'symbol': symbol,
            'price': price,
            'type': type,
            'timestamp': datetime.now().isoformat()
        }
        
        await self.broadcast(message)
    
    async def check_alerts(self, symbol: str, current_price: float):
        """Check if any alerts should be triggered"""
        for alert_id, alert in self.alerts.items():
            if alert['symbol'] != symbol:
                continue
            
            if alert['type'] == 'above' and current_price >= alert['price']:
                await self.broadcast({
                    'type': 'alert_triggered',
                    'alert_id': alert_id,
                    'symbol': symbol,
                    'price': current_price,
                    'alert_price': alert['price'],
                    'type': 'above',
                    'message': f'{symbol} crossed above ${alert["price"]}',
                    'timestamp': datetime.now().isoformat()
                })
            elif alert['type'] == 'below' and current_price <= alert['price']:
                await self.broadcast({
                    'type': 'alert_triggered',
                    'alert_id': alert_id,
                    'symbol': symbol,
                    'price': current_price,
                    'alert_price': alert['price'],
                    'type': 'below',
                    'message': f'{symbol} crossed below ${alert["price"]}',
                    'timestamp': datetime.now().isoformat()
                })

alert_system = PriceAlertSystem()