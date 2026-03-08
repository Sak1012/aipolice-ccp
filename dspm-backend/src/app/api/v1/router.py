from fastapi import APIRouter

from app.api.v1 import auth, tenants, users, tokens, policies, enforce, audit

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["tenants"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(tokens.router, prefix="/tokens", tags=["tokens"])
api_router.include_router(policies.router, prefix="/policies", tags=["policies"])
api_router.include_router(enforce.router, prefix="/enforce", tags=["enforce"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
