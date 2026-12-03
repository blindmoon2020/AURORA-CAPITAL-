"""Custom exceptions for better error handling."""
from __future__ import annotations

class AuroraError(Exception):
    """Base exception for AURORA Capital."""
    pass

class AuthenticationError(AuroraError):
    """Authentication failed."""
    pass

class AuthorizationError(AuroraError):
    """Authorization denied."""
    pass

class ValidationError(AuroraError):
    """Data validation failed."""
    pass

class DataNotFoundError(AuroraError):
    """Required data not found."""
    pass

class StrategyError(AuroraError):
    """Strategy execution failed."""
    pass

class RiskError(AuroraError):
    """Risk check failed."""
    pass

class ExecutionError(AuroraError):
    """Order execution failed."""
    pass

class ExternalServiceError(AuroraError):
    """External service (broker, data) failed."""
    pass

class DatabaseError(AuroraError):
    """Database operation failed."""
    pass

def handle_exception(exc: Exception) -> dict:
    """Convert exception to JSON-serializable error response."""
    if isinstance(exc, AuthenticationError):
        return {"code": 401, "error": "Authentication failed"}
    elif isinstance(exc, AuthorizationError):
        return {"code": 403, "error": "Authorization denied"}
    elif isinstance(exc, ValidationError):
        return {"code": 400, "error": str(exc)}
    elif isinstance(exc, DataNotFoundError):
        return {"code": 404, "error": str(exc)}
    elif isinstance(exc, StrategyError):
        return {"code": 500, "error": "Strategy execution failed"}
    elif isinstance(exc, RiskError):
        return {"code": 422, "error": "Risk check failed"}
    elif isinstance(exc, ExecutionError):
        return {"code": 500, "error": "Order execution failed"}
    elif isinstance(exc, ExternalServiceError):
        return {"code": 502, "error": "External service error"}
    elif isinstance(exc, DatabaseError):
        return {"code": 500, "error": "Database error"}
    else:
        return {"code": 500, "error": "Internal server error"}
