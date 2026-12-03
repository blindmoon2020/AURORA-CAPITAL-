"""OpenAPI/Swagger documentation generator."""
from __future__ import annotations

import json
from typing import Dict, Any

def generate_spec() -> Dict[str, Any]:
    """Generate OpenAPI 3.0 specification."""
    return {
        "openapi": "3.0.0",
        "info": {
            "title": "AURORA Capital API",
            "version": "2.0.0",
            "description": "Smart investment platform with proven edge"
        },
        "servers": [
            {"url": "https://aurora-capital.com/api"}
        ],
        "paths": {
            "/api/health": {
                "get": {
                    "summary": "Health check",
                    "tags": ["System"],
                    "responses": {
                        "200": {
                            "description": "Service is healthy"
                        }
                    }
                }
            },
            "/api/login": {
                "post": {
                    "summary": "Login",
                    "tags": ["Auth"],
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "email": {"type": "string"},
                                        "password": {"type": "string"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Login successful"
                        },
                        "401": {
                            "description": "Invalid credentials"
                        }
                    }
                }
            },
            "/api/questionnaire": {
                "get": {
                    "summary": "Get psychometric questionnaire",
                    "tags": ["Onboarding"],
                    "responses": {
                        "200": {
                            "description": "Questionnaire data"
                        }
                    }
                }
            },
            "/api/assess": {
                "post": {
                    "summary": "Submit assessment",
                    "tags": ["Onboarding"],
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "answers": {
                                            "type": "array",
                                            "items": {
                                                "type": "object"
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Assessment result"
                        }
                    }
                }
            }
        },
        "components": {
            "securitySchemes": {
                "bearerAuth": {
                    "type": "http",
                    "scheme": "bearer"
                }
            }
        },
        "security": [
            {"bearerAuth": []}
        ]
    }

def render_swagger() -> str:
    """Render Swagger UI HTML."""
    spec = generate_spec()
    return f"""
<!DOCTYPE html>
<html>
<head>
    <title>AURORA Capital API</title>
    <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@latest/swagger-ui.css">
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="https://unpkg.com/swagger-ui-dist@latest/swagger-ui-bundle.js"></script>
    <script>
        window.onload = function() {{
            SwaggerUIBundle({{
                spec: {json.dumps(spec)},
                dom_id: '#swagger-ui'
            }});
        }};
    </script>
</body>
</html>
"""