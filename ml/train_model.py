"""MobileNetV2 transfer learning training and evaluation script for PlantVillage.

Trains on the prepared 70% / 15% / 15% dataset splits in data/plantvillage_split/,
applies data augmentation only to the training set, uses MobileNetV2 preprocessing,
early stopping, and model checkpointing, evaluates strictly on the held-out test set,
and saves the .keras model, class labels JSON, and real evaluation plots/metrics.
"""

import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

# Ensure matplotlib uses a writable config/cache directory on Windows.
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "agri_mpl_cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.utils.class_weight import compute_class_weight
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

BASE_DIR = Path(__file__).resolve().parent.parent
SPLIT_DIR = BASE_DIR / "data" / "plantvillage_split"
MODELS_DIR = BASE_DIR / "models"
EVAL_DIR = MODELS_DIR / "evaluation"
STATIC_EVAL_DIR = BASE_DIR / "static" / "images" / "evaluation"

MODEL_PATH = MODELS_DIR / "plant_disease_mobilenetv2.keras"
CLASS_LABELS_PATH = MODELS_DIR / "class_labels.json"
METRICS_PATH = EVAL_DIR / "evaluation_metrics.json"
TRAINING_PLOT_PATH = EVAL_DIR / "training_curves.png"
CONFUSION_MATRIX_PATH = EVAL_DIR / "confusion_matrix.png"

IMAGE_SIZE = (224, 224)
SEED = 42


def _build_datasets(batch_size: int) -> Tuple[tf.data.Dataset, tf.data.Dataset, tf.data.Dataset, List[str]]:
    """Load train, validation, and test datasets from prepared split directories."""
    for split_name in ("train", "val", "test"):
        if not (SPLIT_DIR / split_name).is_dir():
            raise FileNotFoundError(
                f"Prepared dataset split not found: {SPLIT_DIR / split_name}. "
                "Run ml/prepare_dataset.py first."
            )

    train_raw = keras.utils.image_dataset_from_directory(
        SPLIT_DIR / "train",
        labels="inferred",
        label_mode="int",
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        shuffle=True,
        seed=SEED,
    )
    val_raw = keras.utils.image_dataset_from_directory(
        SPLIT_DIR / "val",
        labels="inferred",
        label_mode="int",
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        shuffle=False,
    )
    test_raw = keras.utils.image_dataset_from_directory(
        SPLIT_DIR / "test",
        labels="inferred",
        label_mode="int",
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        shuffle=False,
    )

    class_names = list(train_raw.class_names)
    if not (class_names == list(val_raw.class_names) == list(test_raw.class_names)):
        raise ValueError("Class order mismatch across train/val/test splits.")

    # Apply light data augmentation ONLY to the training dataset.
    data_augmentation = keras.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.08),
            layers.RandomZoom(0.10),
        ],
        name="train_augmentation",
    )

    preprocess = keras.applications.mobilenet_v2.preprocess_input
    autotune = tf.data.AUTOTUNE

    def prep_train(images, labels):
        images = data_augmentation(images, training=True)
        images = preprocess(tf.cast(images, tf.float32))
        return images, labels

    def prep_eval(images, labels):
        images = preprocess(tf.cast(images, tf.float32))
        return images, labels

    train_ds = train_raw.map(prep_train, num_parallel_calls=autotune).prefetch(autotune)
    val_ds = val_raw.map(prep_eval, num_parallel_calls=autotune).prefetch(autotune)
    test_ds = test_raw.map(prep_eval, num_parallel_calls=autotune).prefetch(autotune)

    return train_ds, val_ds, test_ds, class_names


def _compute_clipped_class_weights(class_names: List[str]) -> Dict[int, float]:
    """Compute balanced class weights clipped to [0.5, 4.0] for training stability."""
    counts = []
    labels = []
    for idx, cls_name in enumerate(class_names):
        n_files = len(list((SPLIT_DIR / "train" / cls_name).glob("*.jpg")))
        counts.append(n_files)
        labels.extend([idx] * n_files)

    raw_weights = compute_class_weight(
        class_weight="balanced",
        classes=np.arange(len(class_names)),
        y=np.array(labels),
    )
    clipped = np.clip(raw_weights, 0.5, 4.0)
    return {idx: float(w) for idx, w in enumerate(clipped)}


def _build_model(num_classes: int) -> Tuple[keras.Model, keras.Model]:
    """Create MobileNetV2 transfer learning model with a classification head."""
    base_model = keras.applications.MobileNetV2(
        input_shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = keras.Input(shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 3), name="leaf_input")
    x = base_model(inputs, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.30)(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.25)(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="disease_probs")(x)

    model = keras.Model(inputs=inputs, outputs=outputs, name="plantvillage_mobilenetv2")
    return model, base_model


def _save_training_curves(history_dict: Dict[str, List[float]]) -> None:
    """Plot and save training & validation accuracy and loss curves."""
    epochs = range(1, len(history_dict["accuracy"]) + 1)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))

    axes[0].plot(epochs, history_dict["accuracy"], marker="o", label="Train Accuracy")
    axes[0].plot(epochs, history_dict["val_accuracy"], marker="s", label="Val Accuracy")
    axes[0].set_title("Training & Validation Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Accuracy")
    axes[0].grid(True, linestyle="--", alpha=0.4)
    axes[0].legend()

    axes[1].plot(epochs, history_dict["loss"], marker="o", label="Train Loss")
    axes[1].plot(epochs, history_dict["val_loss"], marker="s", label="Val Loss")
    axes[1].set_title("Training & Validation Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Loss")
    axes[1].grid(True, linestyle="--", alpha=0.4)
    axes[1].legend()

    fig.tight_layout()
    fig.savefig(TRAINING_PLOT_PATH, dpi=150)
    plt.close(fig)


def _save_confusion_matrix(cm: np.ndarray, class_names: List[str]) -> None:
    """Render and save a labelled confusion matrix figure."""
    short_names = [name.replace("___", " | ").replace("_", " ") for name in class_names]
    fig, ax = plt.subplots(figsize=(14, 12))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Greens)
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ax.set(
        xticks=np.arange(len(short_names)),
        yticks=np.arange(len(short_names)),
        xticklabels=short_names,
        yticklabels=short_names,
        ylabel="True Label",
        xlabel="Predicted Label",
        title="PlantVillage Test Set Confusion Matrix (MobileNetV2)",
    )
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor", fontsize=8)
    plt.setp(ax.get_yticklabels(), fontsize=8)

    thresh = cm.max() / 2.0 if cm.size else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j,
                i,
                format(cm[i, j], "d"),
                ha="center",
                va="center",
                fontsize=7,
                color="white" if cm[i, j] > thresh else "black",
            )

    fig.tight_layout()
    fig.savefig(CONFUSION_MATRIX_PATH, dpi=150)
    plt.close(fig)


def _merge_histories(h1: Dict[str, List[float]], h2: Dict[str, List[float]]) -> Dict[str, List[float]]:
    """Combine phase-1 and phase-2 Keras training histories."""
    merged: Dict[str, List[float]] = {}
    for key in ("accuracy", "val_accuracy", "loss", "val_loss"):
        merged[key] = [float(v) for v in h1.get(key, [])] + [float(v) for v in h2.get(key, [])]
    return merged


def train_and_evaluate(
    batch_size: int = 64,
    phase1_epochs: int = 8,
    phase2_epochs: int = 4,
) -> Dict[str, object]:
    """Run two-phase transfer learning, test evaluation, and artifact generation."""
    tf.keras.utils.set_random_seed(SEED)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    STATIC_EVAL_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading prepared train/val/test datasets...", flush=True)
    train_ds, val_ds, test_ds, class_names = _build_datasets(batch_size=batch_size)
    num_classes = len(class_names)
    class_weights = _compute_clipped_class_weights(class_names)

    print(f"Building MobileNetV2 model for {num_classes} classes...", flush=True)
    model, base_model = _build_model(num_classes=num_classes)

    # Save class labels mapping immediately alongside model artifacts.
    labels_payload = {
        "num_classes": num_classes,
        "index_to_label": {str(idx): name for idx, name in enumerate(class_names)},
        "label_to_index": {name: idx for idx, name in enumerate(class_names)},
        "classes": class_names,
    }
    CLASS_LABELS_PATH.write_text(json.dumps(labels_payload, indent=2), encoding="utf-8")

    # Phase 1: Train classification head with frozen MobileNetV2 base.
    print(f"\n--- Phase 1: Training classification head (up to {phase1_epochs} epochs) ---", flush=True)
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    callbacks_p1 = [
        keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=3, restore_best_weights=True, verbose=1
        ),
        keras.callbacks.ModelCheckpoint(
            filepath=str(MODEL_PATH),
            monitor="val_accuracy",
            save_best_only=True,
            mode="max",
            verbose=1,
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6, verbose=1
        ),
    ]
    history_p1 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=phase1_epochs,
        class_weight=class_weights,
        callbacks=callbacks_p1,
        verbose=2,
    )

    # Phase 2: Fine-tune top MobileNetV2 layers while keeping BatchNormalization frozen.
    history_p2_dict: Dict[str, List[float]] = {}
    if phase2_epochs > 0:
        best_p1_val_acc = max(history_p1.history.get("val_accuracy", [0.0]))
        print(f"\n--- Phase 2: Fine-tuning top backbone layers (up to {phase2_epochs} epochs) ---", flush=True)
        base_model.trainable = True
        fine_tune_at = max(0, len(base_model.layers) - 30)
        for layer in base_model.layers[:fine_tune_at]:
            layer.trainable = False
        for layer in base_model.layers[fine_tune_at:]:
            if isinstance(layer, layers.BatchNormalization):
                layer.trainable = False

        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=3e-5),
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        callbacks_p2 = [
            keras.callbacks.EarlyStopping(
                monitor="val_loss", patience=2, restore_best_weights=True, verbose=1
            ),
            keras.callbacks.ModelCheckpoint(
                filepath=str(MODEL_PATH),
                monitor="val_accuracy",
                save_best_only=True,
                mode="max",
                initial_value_threshold=best_p1_val_acc,
                verbose=1,
            ),
        ]
        history_p2 = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=phase2_epochs,
            class_weight=class_weights,
            callbacks=callbacks_p2,
            verbose=2,
        )
        history_p2_dict = history_p2.history

    merged_history = _merge_histories(history_p1.history, history_p2_dict)
    _save_training_curves(merged_history)

    # Evaluate strictly using the best checkpointed model on the untouched test split.
    print("\n--- Evaluating best saved model on test split ---", flush=True)
    best_model = keras.models.load_model(MODEL_PATH)
    test_loss, test_accuracy = best_model.evaluate(test_ds, verbose=0)

    y_true: List[int] = []
    y_pred: List[int] = []
    for batch_images, batch_labels in test_ds:
        probs = best_model.predict(batch_images, verbose=0)
        y_true.extend(batch_labels.numpy().tolist())
        y_pred.extend(np.argmax(probs, axis=1).tolist())

    report_dict = classification_report(
        y_true,
        y_pred,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    report_text = classification_report(
        y_true,
        y_pred,
        target_names=class_names,
        digits=4,
        zero_division=0,
    )
    cm = confusion_matrix(y_true, y_pred)
    _save_confusion_matrix(cm, class_names)

    # Copy evaluation graphs into static/images/evaluation/ for web display on /about.
    shutil.copy2(TRAINING_PLOT_PATH, STATIC_EVAL_DIR / TRAINING_PLOT_PATH.name)
    shutil.copy2(CONFUSION_MATRIX_PATH, STATIC_EVAL_DIR / CONFUSION_MATRIX_PATH.name)

    metrics_payload = {
        "model_architecture": "MobileNetV2 (ImageNet Transfer Learning)",
        "image_size": list(IMAGE_SIZE),
        "num_classes": num_classes,
        "test_samples": len(y_true),
        "test_loss": float(test_loss),
        "test_accuracy": float(test_accuracy),
        "macro_f1": float(report_dict["macro avg"]["f1-score"]),
        "weighted_f1": float(report_dict["weighted avg"]["f1-score"]),
        "epochs_completed": len(merged_history["accuracy"]),
        "history": merged_history,
        "classification_report": report_dict,
        "training_plot_static": f"images/evaluation/{TRAINING_PLOT_PATH.name}",
        "confusion_matrix_static": f"images/evaluation/{CONFUSION_MATRIX_PATH.name}",
    }
    METRICS_PATH.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    print(f"\nTest Loss: {test_loss:.4f} | Test Accuracy: {test_accuracy * 100:.2f}%", flush=True)
    print(f"Macro F1: {metrics_payload['macro_f1']:.4f} | Weighted F1: {metrics_payload['weighted_f1']:.4f}", flush=True)
    print("\nClassification Report:\n" + report_text, flush=True)
    print(f"Saved model: {MODEL_PATH}", flush=True)
    print(f"Saved labels: {CLASS_LABELS_PATH}", flush=True)
    print(f"Saved metrics: {METRICS_PATH}", flush=True)
    return metrics_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Train MobileNetV2 on PlantVillage splits.")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--phase1-epochs", type=int, default=8)
    parser.add_argument("--phase2-epochs", type=int, default=4)
    args = parser.parse_args()

    train_and_evaluate(
        batch_size=args.batch_size,
        phase1_epochs=args.phase1_epochs,
        phase2_epochs=args.phase2_epochs,
    )


if __name__ == "__main__":
    main()
