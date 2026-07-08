"""
Configuration file for the ML Pipeline.
Contains all paths, hyperparameters, and regex patterns.
"""
from pathlib import Path

# DIRECTORIES & PATHS
BASE_DIR = Path(__file__).resolve().parent
RAW_DATA_PATH = BASE_DIR / "commands.csv"
PROCESSED_DATA_PATH = BASE_DIR / "augmented_commands.csv"
MODEL_OUTPUT_PATH = BASE_DIR / "bash_classifier_v2.joblib"

# DATA AUGMENTATION PARAMETERS
NUM_EVASION_VARIANTS = 100
NUM_NOISE_VARIANTS = 100

# MODEL HYPERPARAMETERS
RANDOM_STATE = 42
CV_FOLDS = 5
MAX_FEATURES_PER_NGRAM = 3000
RF_ESTIMATORS = 100

# REGEX PATTERNS FOR PREPROCESSING
REGEX_PATTERNS = {
    'url': r'(https?|ftp)://[^\s/$.?#].[^\s]*',
    'ip': r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
    'email': r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+',
    'spaces': r'\s+'
}