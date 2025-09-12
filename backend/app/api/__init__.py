"""
API routes package for Credify application
"""

from .auth import router as auth_router
from .certificates import router as certificates_router
from .admin import router as admin_router
from .public import router as public_router
from .ai import router as ai_router

__all__ = [
    "auth_router",
    "certificates_router", 
    "admin_router",
    "public_router",
    "ai_router"
]
