"""Application configuration for the Smart Agricultural Disease Prediction System."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Default local configuration settings."""

    SECRET_KEY = os.environ.get("AGRI_SECRET_KEY", "agri-local-dev-secret-key")
    UPLOAD_FOLDER = str(BASE_DIR / "static" / "uploads")
    MODEL_PATH = str(BASE_DIR / "models" / "plant_disease_mobilenetv2.keras")
    CLASS_LABELS_PATH = str(BASE_DIR / "models" / "class_labels.json")
    EVALUATION_DIR = str(BASE_DIR / "models" / "evaluation")
    DATABASE_PATH = str(BASE_DIR / "database" / "agri_disease.db")

    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB
    IMAGE_SIZE = (224, 224)
    CONFIDENCE_THRESHOLD = 60.0
