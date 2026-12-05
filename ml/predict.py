"""Local MobileNetV2 inference, preprocessing, and image suitability checks."""

import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np
from PIL import Image
import tensorflow as tf
from tensorflow import keras

_MODEL_CACHE: Dict[Tuple[str, str], Tuple[keras.Model, Dict[int, str]]] = {}


class ModelNotReadyError(RuntimeError):
    """Raised when the trained .keras model or class labels file is missing or unreadable."""


def clear_model_cache() -> None:
    """Clear the in-memory model cache (useful for testing)."""
    _MODEL_CACHE.clear()


def load_model_and_labels(model_path: str, labels_path: str) -> Tuple[keras.Model, Dict[int, str]]:
    """Load and cache the saved Keras model and index-to-label dictionary."""
    cache_key = (str(Path(model_path).resolve()), str(Path(labels_path).resolve()))
    if cache_key in _MODEL_CACHE:
        return _MODEL_CACHE[cache_key]

    model_file = Path(model_path)
    labels_file = Path(labels_path)
    if not model_file.is_file() or not labels_file.is_file():
        raise ModelNotReadyError(
            "Trained AI model or class labels file is missing. "
            "Please complete Stage 7 model training first."
        )

    try:
        model = keras.models.load_model(model_file)
        labels_data = json.loads(labels_file.read_text(encoding="utf-8"))
        raw_map = labels_data.get("index_to_label", {})
        index_to_label = {int(k): str(v) for k, v in raw_map.items()}
        if not index_to_label:
            raise ValueError("Empty index_to_label mapping in class_labels.json.")
    except Exception as exc:
        raise ModelNotReadyError(f"Unable to load AI model artifacts: {exc}") from exc

    _MODEL_CACHE[cache_key] = (model, index_to_label)
    return model, index_to_label


def parse_class_label(raw_label: str) -> Tuple[str, str]:
    """Convert a PlantVillage label like 'Tomato___Early_blight' into (crop, disease)."""
    if "___" in raw_label:
        raw_crop, raw_disease = raw_label.split("___", 1)
    else:
        raw_crop, raw_disease = "Unknown", raw_label

    crop_name = raw_crop.replace("_", " ").strip()
    disease_clean = raw_disease.replace("_", " ").strip()

    # Preserve readability while cleaning prefix duplication like 'Tomato Tomato mosaic virus'.
    if disease_clean.lower().startswith(crop_name.lower() + " "):
        disease_clean = disease_clean[len(crop_name) + 1 :].strip()

    if disease_clean.lower() == "healthy":
        disease_name = f"Healthy ({crop_name} Leaf)"
    else:
        disease_name = disease_clean.title()

    return crop_name, disease_name


def check_image_suitability(image_path: str) -> Tuple[bool, Optional[str]]:
    """Check basic resolution and visual variance to reject unsuitable leaf images."""
    img_bgr = cv2.imread(str(image_path))
    if img_bgr is None:
        return False, "Unable to decode the uploaded image with OpenCV."

    height, width = img_bgr.shape[:2]
    if height < 50 or width < 50:
        return (
            False,
            f"Image resolution ({width}x{height}) is too small. Please upload a clearer leaf photo.",
        )

    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    std_dev = float(np.std(gray))
    if std_dev < 8.0:
        return (
            False,
            "The uploaded image appears nearly blank or uniform and is unsuitable for leaf analysis.",
        )

    return True, None


def preprocess_leaf_image(image_path: str, image_size: Tuple[int, int] = (224, 224)) -> np.ndarray:
    """Load an RGB image, resize to 224x224, and apply MobileNetV2 preprocessing."""
    with Image.open(image_path) as img:
        resized = img.convert("RGB").resize(image_size, Image.Resampling.LANCZOS)
        arr = np.asarray(resized, dtype=np.float32)

    batch = np.expand_dims(arr, axis=0)
    return tf.keras.applications.mobilenet_v2.preprocess_input(batch)


def predict_leaf_disease(
    image_path: str,
    model_path: str,
    labels_path: str,
    image_size: Tuple[int, int] = (224, 224),
    confidence_threshold: float = 60.0,
) -> Dict[str, Any]:
    """Run local MobileNetV2 prediction and evaluate confidence & suitability."""
    model, index_to_label = load_model_and_labels(model_path, labels_path)

    suitable, reason = check_image_suitability(image_path)
    if not suitable:
        return {
            "is_suitable": False,
            "error_message": reason,
        }

    input_tensor = preprocess_leaf_image(image_path, image_size=image_size)
    probs = model.predict(input_tensor, verbose=0)[0]

    top_idx = int(np.argmax(probs))
    top_prob = float(probs[top_idx])
    confidence_pct = round(top_prob * 100.0, 2)

    raw_label = index_to_label.get(top_idx, f"Class_{top_idx}")
    crop_name, disease_name = parse_class_label(raw_label)

    # Check top-2 margin as an extra ambiguity signal alongside confidence threshold.
    sorted_probs = np.sort(probs)
    margin_pct = float((sorted_probs[-1] - sorted_probs[-2]) * 100.0) if len(sorted_probs) >= 2 else 100.0
    is_low_confidence = confidence_pct < confidence_threshold or (confidence_pct < 75.0 and margin_pct < 15.0)

    warning_message = None
    if is_low_confidence:
        warning_message = (
            f"Low confidence prediction ({confidence_pct:.2f}%). This image may be blurry, "
            "taken in poor lighting, have a cluttered background, or show a crop outside "
            "the supported PlantVillage classes (Tomato, Potato, Grape, Corn). "
            "This uncertain result was not saved to prediction history."
        )

    return {
        "is_suitable": True,
        "raw_label": raw_label,
        "crop_name": crop_name,
        "disease_name": disease_name,
        "confidence": confidence_pct,
        "is_low_confidence": is_low_confidence,
        "warning_message": warning_message,
    }
