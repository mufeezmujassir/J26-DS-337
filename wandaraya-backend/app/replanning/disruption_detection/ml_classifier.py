"""Inference wrapper around the trained disruption-detection presence classifier."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np

from app.replanning.disruption_detection.classifiers import FEATURE_NAMES

LOGGER = logging.getLogger(__name__)

DEFAULT_MODEL_DIR = Path(__file__).resolve().parent / "model_files"
DISRUPTION_MODEL_FILE = "disruption_classifier.pkl"
SCALER_FILE = "disruption_scaler.pkl"

# Decision threshold on P(disruption) for the standalone presence model.
DISRUPTION_THRESHOLD = 0.5


class MLClassifier:
    """Serve predictions from the trained disruption presence model.

    Severity is owned by rule-based logic (see trigger_rules/classify_severity);
    this classifier only estimates disruption presence probability.
    """

    def __init__(self, model_dir: str | Path = "model_files") -> None:
        """Store the model directory; call :meth:`load_models` to load them."""
        candidate = Path(model_dir)
        if not candidate.is_absolute():
            candidate = DEFAULT_MODEL_DIR.parent / candidate
        self.model_dir: Path = candidate

        self.disruption_model: Optional[Any] = None
        self.scaler: Optional[Any] = None
        self._loaded = False

    def load_models(self) -> None:
        """Load the presence model and scaler from disk.

        Raises:
            FileNotFoundError: if any expected artefact is missing.
        """
        disruption_path = self.model_dir / DISRUPTION_MODEL_FILE
        scaler_path = self.model_dir / SCALER_FILE

        missing = [
            path.name
            for path in (disruption_path, scaler_path)
            if not path.is_file()
        ]
        if missing:
            raise FileNotFoundError(
                "Missing ML model file(s) in "
                f"{self.model_dir}: {', '.join(missing)}. "
                "Train the presence model first with:\n"
                "  python -m app.replanning.disruption_detection.classifiers."
                "train_disruption_classifier"
            )

        self.disruption_model = joblib.load(disruption_path)
        self.scaler = joblib.load(scaler_path)
        self._loaded = True
        LOGGER.info("Loaded ML presence model from %s", self.model_dir)

    def _ensure_loaded(self) -> None:
        """Load models on first use if the caller forgot to call load."""
        if not self._loaded:
            self.load_models()

    @staticmethod
    def _vectorize(features: Dict[str, Any]) -> np.ndarray:
        """Build a single-row feature matrix in the canonical feature order."""
        row: List[float] = []
        for name in FEATURE_NAMES:
            value = features.get(name, 0.0)
            if isinstance(value, bool):
                row.append(float(int(value)))
            else:
                try:
                    row.append(float(value))
                except (TypeError, ValueError):
                    LOGGER.warning(
                        "Feature %s=%r is not numeric; using 0.0",
                        name,
                        value,
                    )
                    row.append(0.0)
        return np.asarray([row], dtype=float)

    def predict_disruption(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Predict whether ``features`` describe a disruption.

        Returns:
            ``{"is_disruption": bool, "probability": float}`` where
            ``probability`` is P(disruption).
        """
        self._ensure_loaded()
        vector = self._vectorize(features)
        scaled = self.scaler.transform(vector)
        probability = float(
            self.disruption_model.predict_proba(scaled)[0, 1]
        )
        is_disruption = probability >= DISRUPTION_THRESHOLD

        LOGGER.info(
            "ML disruption prediction: p=%.4f is_disruption=%s",
            probability,
            is_disruption,
        )
        return {
            "is_disruption": bool(is_disruption),
            "probability": round(probability, 4),
        }

    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Run the presence model and return a prediction payload.

        Returns:
            ``{"is_disruption", "probability"}``.
        """
        return self.predict_disruption(features)


__all__ = [
    "MLClassifier",
    "DEFAULT_MODEL_DIR",
    "DISRUPTION_THRESHOLD",
]
