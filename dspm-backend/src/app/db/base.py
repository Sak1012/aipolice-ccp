from sqlalchemy.orm import declarative_base

Base = declarative_base()

# Import models for Alembic
from app.models import tenant, user, api_token, policy, audit  # noqa: F401,E402
