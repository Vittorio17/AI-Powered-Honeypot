"""
Model Training Module.
Handles Vectorization, K-Fold Cross Validation, Training, and Export.
"""
import pandas as pd
import logging
import joblib
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import classification_report

import config

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ModelTrainer:
    def __init__(self):
        self.vectorizer = None
        self.best_model = None

    def _create_vectorizer(self) -> FeatureUnion:
        """Combines Word and Char N-Grams."""
        return FeatureUnion([
            ('word_ngrams', TfidfVectorizer(
                analyzer='word', ngram_range=(1, 3), max_features=config.MAX_FEATURES_PER_NGRAM)),
            ('char_ngrams', TfidfVectorizer(
                analyzer='char_wb', ngram_range=(2, 5), max_features=config.MAX_FEATURES_PER_NGRAM))
        ])

    def run_training_pipeline(self):
        """Executes the full training and evaluation process."""
        logging.info(f"Loading processed dataset from {config.PROCESSED_DATA_PATH}...")
        try:
            df = pd.read_csv(config.PROCESSED_DATA_PATH, header=None, names=['normalized_command', 'Target', 'bash_command'])
        except FileNotFoundError:
            logging.error("Processed data not found. Run data_preparation.py first.")
            return

        X = df['normalized_command'].fillna('')
        y = df['Target']

        logging.info("Initializing and fitting Vectorizer...")
        self.vectorizer = self._create_vectorizer()
        X_vectorized = self.vectorizer.fit_transform(X)

        logging.info("Initializing models...")
        models = {
            "Random Forest": RandomForestClassifier(
                n_estimators=config.RF_ESTIMATORS, random_state=config.RANDOM_STATE),
            "Linear SVC (Calibrated)": CalibratedClassifierCV(
                LinearSVC(class_weight='balanced', random_state=config.RANDOM_STATE, dual=False), cv=3)
        }

        skf = StratifiedKFold(n_splits=config.CV_FOLDS, shuffle=True, random_state=config.RANDOM_STATE)
        results = {}

        logging.info("Starting Stratified K-Fold Cross Validation...")
        for name, model in models.items():
            scores = cross_validate(model, X_vectorized, y, cv=skf, scoring=['f1_macro', 'accuracy'], n_jobs=-1)
            results[name] = scores['test_f1_macro'].mean()
            logging.info(f"[{name}] F1 Macro Score: {results[name]:.4f} | Accuracy: {scores['test_accuracy'].mean():.4f}")

        best_model_name = max(results, key=results.get)
        logging.info(f"\n WINNING MODEL: {best_model_name}\n")

        logging.info("Training winning model on full dataset...")
        self.best_model = models[best_model_name]
        self.best_model.fit(X_vectorized, y)

        # Sanity Check
        y_pred = self.best_model.predict(X_vectorized)
        logging.info("\n" + classification_report(y, y_pred, zero_division=0))

        # Save Artifacts
        logging.info(f"Exporting model artifacts to {config.MODEL_OUTPUT_PATH}...")
        joblib.dump({'model': self.best_model, 'vectorizer': self.vectorizer}, config.MODEL_OUTPUT_PATH)
        logging.info("Export complete. Pipeline finished successfully.")

if __name__ == "__main__":
    trainer = ModelTrainer()
    trainer.run_training_pipeline()