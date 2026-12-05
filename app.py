"""Main Flask application for the Smart Agricultural Disease Prediction System."""

from datetime import datetime, timezone
import json
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config
from database.db import (
    delete_prediction_by_id,
    get_all_predictions,
    get_disease_info_by_label,
    get_prediction_by_id,
    init_db,
    save_prediction,
)
from ml.predict import ModelNotReadyError, predict_leaf_disease
from services.weather_service import WeatherServiceError, fetch_weather
from utils.file_validation import validate_and_save_image


def _attach_image_url(record: dict) -> dict:
    """Return a copy of a prediction record with a resolved static image_url."""
    item = dict(record)
    rel_path = item.get("image_path") or ""
    item["image_url"] = url_for("static", filename=rel_path) if rel_path else None
    return item


def create_app(config_object=Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_object)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    init_db(app.config["DATABASE_PATH"])

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/detect", methods=["GET", "POST"])
    def detect():
        if request.method == "GET":
            return render_template("detect.html")

        uploaded_file = request.files.get("leaf_image")
        success, result_or_error, static_rel_path = validate_and_save_image(
            file_storage=uploaded_file,
            upload_folder=app.config["UPLOAD_FOLDER"],
            allowed_extensions=app.config["ALLOWED_EXTENSIONS"],
            max_bytes=app.config["MAX_CONTENT_LENGTH"],
        )

        if not success or static_rel_path is None:
            flash(result_or_error, "error")
            return render_template("detect.html"), 400

        saved_image_path = Path(app.config["UPLOAD_FOLDER"]) / result_or_error

        try:
            outcome = predict_leaf_disease(
                image_path=str(saved_image_path),
                model_path=app.config["MODEL_PATH"],
                labels_path=app.config["CLASS_LABELS_PATH"],
                image_size=app.config["IMAGE_SIZE"],
                confidence_threshold=app.config["CONFIDENCE_THRESHOLD"],
            )
        except ModelNotReadyError as exc:
            saved_image_path.unlink(missing_ok=True)
            flash(str(exc), "error")
            return render_template("detect.html"), 503

        if not outcome.get("is_suitable"):
            saved_image_path.unlink(missing_ok=True)
            flash(
                outcome.get("error_message")
                or "The uploaded image is unsuitable for plant leaf disease analysis.",
                "warning",
            )
            return render_template("detect.html"), 400

        raw_label = outcome["raw_label"]
        crop_name = outcome["crop_name"]
        disease_name = outcome["disease_name"]
        confidence = outcome["confidence"]
        is_low_confidence = outcome["is_low_confidence"]

        disease_info = get_disease_info_by_label(app.config["DATABASE_PATH"], raw_label)
        if disease_info is not None:
            crop_name = disease_info["crop_name"]
            disease_name = disease_info["disease_name"]

        created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        prediction_id = None

        if not is_low_confidence:
            prediction_id = save_prediction(
                db_path=app.config["DATABASE_PATH"],
                crop_name=crop_name,
                disease_name=disease_name,
                confidence=confidence,
                image_path=static_rel_path,
                disease_id=disease_info["disease_id"] if disease_info else None,
                created_at=created_at,
            )

        prediction_context = {
            "prediction_id": prediction_id,
            "crop_name": crop_name,
            "disease_name": disease_name,
            "confidence": confidence,
            "image_url": url_for("static", filename=static_rel_path),
            "created_at": created_at,
            "is_low_confidence": is_low_confidence,
            "warning_message": outcome.get("warning_message"),
        }

        return render_template(
            "result.html",
            prediction=prediction_context,
            disease_info=disease_info,
        )

    @app.route("/result")
    def result():
        return render_template("result.html", prediction=None, disease_info=None)

    @app.route("/weather")
    def weather():
        location_query = request.args.get("location", "").strip()
        weather_data = None
        advisories = None
        weather_error = None

        if location_query:
            try:
                weather_data, advisories = fetch_weather(location_query)
                session["latest_weather"] = {
                    "resolved_location": weather_data["resolved_location"],
                    "temperature": weather_data["temperature"],
                    "humidity": weather_data["humidity"],
                    "precipitation": weather_data["precipitation"],
                    "wind_speed": weather_data["wind_speed"],
                    "condition_label": weather_data["condition_label"],
                    "advisories": advisories,
                }
            except WeatherServiceError as exc:
                weather_error = str(exc)

        return render_template(
            "weather.html",
            location_query=location_query,
            weather_data=weather_data,
            advisories=advisories,
            weather_error=weather_error,
        )

    @app.route("/history")
    def history():
        rows = get_all_predictions(app.config["DATABASE_PATH"])
        predictions = [_attach_image_url(row) for row in rows]
        return render_template("history.html", predictions=predictions)

    @app.route("/history/<int:prediction_id>")
    def history_detail(prediction_id: int):
        record = get_prediction_by_id(app.config["DATABASE_PATH"], prediction_id)
        if record is None:
            flash(f"Prediction record #{prediction_id} was not found.", "warning")
            return render_template("history_detail.html", prediction=None, disease_info=None), 404

        formatted = _attach_image_url(record)
        disease_info = {
            "symptoms": record.get("symptoms"),
            "causes": record.get("causes"),
            "prevention": record.get("prevention"),
            "management_recommendations": record.get("management_recommendations"),
            "reference_source": record.get("reference_source"),
            "safety_note": record.get("safety_note"),
        }
        return render_template(
            "history_detail.html",
            prediction=formatted,
            disease_info=disease_info,
        )

    @app.route("/history/<int:prediction_id>/delete", methods=["POST"])
    def delete_prediction(prediction_id: int):
        deleted_rel_path = delete_prediction_by_id(
            app.config["DATABASE_PATH"], prediction_id
        )
        if deleted_rel_path is None:
            flash(f"Prediction record #{prediction_id} was not found.", "warning")
            return redirect(url_for("history"))

        upload_root = Path(app.config["UPLOAD_FOLDER"]).resolve()
        candidate_path = (Path(app.root_path) / "static" / deleted_rel_path).resolve()
        if upload_root in candidate_path.parents and candidate_path.is_file():
            candidate_path.unlink(missing_ok=True)

        flash(f"Prediction record #{prediction_id} was deleted.", "success")
        return redirect(url_for("history"))

    @app.route("/report/<int:prediction_id>")
    def download_report(prediction_id: int):
        flash(
            f"PDF report generation for #{prediction_id} will be enabled in Stage 11.",
            "info",
        )
        return redirect(url_for("history"))

    @app.route("/about")
    def about():
        metrics = None
        metrics_file = Path(app.config["EVALUATION_DIR"]) / "evaluation_metrics.json"
        if metrics_file.is_file():
            try:
                raw = json.loads(metrics_file.read_text(encoding="utf-8"))
                training_rel = raw.get("training_plot_static")
                cm_rel = raw.get("confusion_matrix_static")
                metrics = {
                    "test_accuracy": raw.get("test_accuracy", 0.0),
                    "test_loss": raw.get("test_loss", 0.0),
                    "num_classes": raw.get("num_classes", 0),
                    "training_plot_url": url_for("static", filename=training_rel) if training_rel else None,
                    "confusion_matrix_url": url_for("static", filename=cm_rel) if cm_rel else None,
                }
            except (OSError, ValueError):
                metrics = None
        return render_template("about.html", metrics=metrics)

    @app.errorhandler(413)
    def handle_file_too_large(_error: RequestEntityTooLarge):
        flash("Uploaded file exceeds the 5 MB limit.", "error")
        return redirect(url_for("detect"))

    @app.errorhandler(404)
    def handle_not_found(_error):
        flash("The requested page was not found.", "warning")
        return render_template("index.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
