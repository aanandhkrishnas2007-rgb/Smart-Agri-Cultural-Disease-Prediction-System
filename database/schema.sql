PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS crops (
    crop_id INTEGER PRIMARY KEY AUTOINCREMENT,
    crop_name TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE IF NOT EXISTS diseases (
    disease_id INTEGER PRIMARY KEY AUTOINCREMENT,
    crop_id INTEGER NOT NULL,
    class_label TEXT NOT NULL UNIQUE,
    disease_name TEXT NOT NULL,
    is_healthy INTEGER NOT NULL DEFAULT 0,
    symptoms TEXT NOT NULL,
    causes TEXT NOT NULL,
    reference_source TEXT NOT NULL,
    FOREIGN KEY (crop_id) REFERENCES crops(crop_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS treatments (
    treatment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    disease_id INTEGER NOT NULL UNIQUE,
    prevention TEXT NOT NULL,
    management_recommendations TEXT NOT NULL,
    safety_note TEXT NOT NULL,
    FOREIGN KEY (disease_id) REFERENCES diseases(disease_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS predictions (
    prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    disease_id INTEGER,
    crop_name TEXT NOT NULL,
    disease_name TEXT NOT NULL,
    confidence REAL NOT NULL,
    image_path TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (disease_id) REFERENCES diseases(disease_id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_diseases_class_label ON diseases(class_label);
CREATE INDEX IF NOT EXISTS idx_predictions_created_at ON predictions(created_at DESC);
