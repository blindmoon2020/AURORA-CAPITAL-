"""Async API handlers for better performance."""
from __future__ import annotations

import asyncio
import json
from typing import Dict, Any, Optional

from aurora.web import api
from aurora.saas.auth import AuthService

async def handle_request(
    method: str,
    path: str,
    body: str = "",
    headers: Optional[Dict[str, str]] = None,
    auth: Optional[AuthService] = None
) -> Dict[str, Any]:
    """Handle API request asynchronously."""
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    
    if method == "GET" and path == "/api/health":
        return api.health()
    
    if method == "POST" and path == "/api/login":
        try:
            payload = json.loads(body or "{}")
            return await asyncio.to_thread(
                api.login,
                payload,
                auth
            )
        except Exception as e:
            raise ValueError(str(e))
    
    if method == "POST" and path == "/api/assess":
        try:
            payload = json.loads(body or "{}")
            return await asyncio.to_thread(
                api.assess,
                payload
            )
        except Exception as e:
            raise ValueError(str(e))
    
    raise ValueError(f"Unknown endpoint: {method} {path}")
