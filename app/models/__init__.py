"""app/models/__init__.py — import all models so Alembic can discover them."""
from app.models.document import Document
from app.models.interaction import Interaction
from app.models.prediction import Prediction
from app.models.session import Session
from app.models.user import User

__all__ = ["User", "Session", "Interaction", "Prediction", "Document"]
