"""
API Service for Bash Command Classification
This microservice loads the ML model and provides HTTP endpoints for classifying bash commands.
"""

import joblib
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Dict, Any
import re
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


MODEL_PATH = Path(__file__).parent.parent / "ml_engine" / "bash_classifier_v2.joblib"

def normalizeCommand(testo: str) -> str:
    """Apply the same RegEx used during training."""
    if not isinstance(testo, str):
        return ""
    # 1. URL normalization
    testo = re.sub(r'(https?|ftp)://[^\s/$.?#].[^\s]*', '<URL>', testo)
    # 2. IP normalization
    testo = re.sub(r'\b(?:\d{1,3}\.){3}\d{1,3}\b', '<IP>', testo)
    # 3. Email normalization
    testo = re.sub(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', '<EMAIL>', testo)
    # 4. Cleaning double spaces
    testo = re.sub(r'\s+', ' ', testo).strip()
    return testo

class PredictRequest(BaseModel):
    """Request model for the prediction endpoint."""
    command: str = Field(..., description="The bash command to classify", min_length=1)


class PredictResponse(BaseModel):
    """Response model for the prediction endpoint."""
    original_command: str = Field(..., description="The original command that was classified")
    category: str = Field(..., description="The predicted category")
    confidence: float = Field(..., description="The confidence score of the prediction (0-1)")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle manager for the FastAPI application.
    Loads the ML model on startup and cleans up on shutdown.
    """
    # Startup: Load the ML model into memory
    print(f"Loading ML model from {MODEL_PATH}...")
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model file not found at {MODEL_PATH}")

    model_data = joblib.load(MODEL_PATH)
    app.state.model = model_data['model']
    app.state.vectorizer = model_data['vectorizer']
    print("ML model loaded successfully!")

    yield

    # Shutdown: Clean up resources
    print("API Service shutting down...")
    del app.state.model
    del app.state.vectorizer


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    """
    app = FastAPI(
        title="Bash Command Classifier API",
        description="Microservice for classifying bash commands using ML model",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["Health"])
    async def health_check():
        """Health check endpoint."""
        return {"status": "healthy", "service": "bash-classifier-api"}

    @app.get("/", tags=["Root"])
    async def root():
        """Root endpoint."""
        return {
            "message": "Bash Command Classifier API",
            "version": "1.0.0",
            "docs": "/docs",
        }

    @app.post("/predict", response_model=PredictResponse, tags=["Prediction"])
    async def predict(request: PredictRequest):
        """
        Classify a bash command into a category.

        Returns the predicted category along with confidence score.
        """
        try:
            command = normalizeCommand(request.command)
            print(f"🔎 DEBUG - Comando Originale: {request.command}")
            print(f"🔎 DEBUG - Comando Normalizzato: {command}")
            # Vectorize the input command using the trained vectorizer
            command_vectorized = app.state.vectorizer.transform([command])

            # Get prediction
            prediction = app.state.model.predict(command_vectorized)[0]

            # Get prediction probabilities for confidence score
            probabilities = app.state.model.predict_proba(command_vectorized)[0]
            confidence = float(max(probabilities))

            return PredictResponse(
                original_command=request.command,
                category=prediction,
                confidence=confidence
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

    return app


# Create the application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)