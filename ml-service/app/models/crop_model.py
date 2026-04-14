"""
KrishiSahayak - Model Loader with SHAP Explainability
Loads trained model and provides prediction interface with feature explanations.
Designed as a singleton so the model loads once at startup.
"""

import pickle
import json
import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False

# ── Crop metadata (images, growing info, etc.) ──────────────────
CROP_INFO: Dict[str, Dict] = {
    "Rice": {
        "emoji": "🌾",
        "season": "Kharif (June-November)",
        "duration_days": 100,
        "water_need": "High",
        "market_price_range": "₹1800-2200/quintal",
        "growth_stages": ["Germination (0-7d)", "Seedling (7-25d)", "Tillering (25-65d)", "Heading (65-90d)", "Maturity (90-110d)"],
        "tips": "Requires standing water. Transplant when seedlings are 25-30 days old.",
        "image_url": "/images/crops/rice.jpg",
    },
    "Wheat": {
        "emoji": "🌿",
        "season": "Rabi (November-March)",
        "duration_days": 110,
        "water_need": "Medium",
        "market_price_range": "₹2015-2400/quintal",
        "growth_stages": ["Germination (0-8d)", "Tillering (8-35d)", "Jointing (35-65d)", "Heading (65-90d)", "Grain Fill (90-110d)"],
        "tips": "Sow in well-drained loamy soil. Irrigate 6 times at critical stages.",
        "image_url": "/images/crops/wheat.jpg",
    },
    "Cotton": {
        "emoji": "🌼",
        "season": "Kharif (May-December)",
        "duration_days": 180,
        "water_need": "Medium",
        "market_price_range": "₹6000-7500/quintal",
        "growth_stages": ["Germination (0-10d)", "Vegetative (10-50d)", "Flowering (50-90d)", "Boll Formation (90-140d)", "Harvest (140-180d)"],
        "tips": "Maharashtra's most important cash crop. Spray for bollworm regularly.",
        "image_url": "/images/crops/cotton.jpg",
    },
    "Sugarcane": {
        "emoji": "🎋",
        "season": "Year-round (12-18 months)",
        "duration_days": 365,
        "water_need": "Very High",
        "market_price_range": "₹3000-3500/tonne",
        "growth_stages": ["Germination (0-30d)", "Tillering (30-90d)", "Grand Growth (90-270d)", "Maturation (270-365d)"],
        "tips": "Maharashtra is India's largest sugarcane producer. Drip irrigation saves 40% water.",
        "image_url": "/images/crops/sugarcane.jpg",
    },
    "Soybean": {
        "emoji": "🟡",
        "season": "Kharif (June-October)",
        "duration_days": 95,
        "water_need": "Medium",
        "market_price_range": "₹4000-5000/quintal",
        "growth_stages": ["Germination (0-7d)", "Vegetative (7-35d)", "Flowering (35-60d)", "Pod Fill (60-85d)", "Maturity (85-100d)"],
        "tips": "Maharashtra's most widely grown pulse. Fixes nitrogen - good for soil health.",
        "image_url": "/images/crops/soybean.jpg",
    },
    "Jowar": {
        "emoji": "🌿",
        "season": "Kharif & Rabi",
        "duration_days": 100,
        "water_need": "Low",
        "market_price_range": "₹2740-3000/quintal",
        "growth_stages": ["Germination (0-8d)", "Vegetative (8-40d)", "Heading (40-70d)", "Grain Fill (70-95d)"],
        "tips": "Drought tolerant. Maharashtra grows both Kharif and Rabi Jowar.",
        "image_url": "/images/crops/jowar.jpg",
    },
    "Bajra": {
        "emoji": "🌱",
        "season": "Kharif (June-September)",
        "duration_days": 85,
        "water_need": "Low",
        "market_price_range": "₹2350-2600/quintal",
        "growth_stages": ["Germination (0-7d)", "Vegetative (7-35d)", "Heading (35-70d)", "Maturity (70-90d)"],
        "tips": "Best for arid regions. Very drought resistant.",
        "image_url": "/images/crops/bajra.jpg",
    },
    "Maize": {
        "emoji": "🌽",
        "season": "Kharif (June-October)",
        "duration_days": 90,
        "water_need": "Medium",
        "market_price_range": "₹1962-2200/quintal",
        "growth_stages": ["Germination (0-7d)", "Vegetative (7-45d)", "Tasseling (45-65d)", "Grain Fill (65-85d)", "Maturity (85-100d)"],
        "tips": "High yield potential. Critical irrigation needed during tasseling.",
        "image_url": "/images/crops/maize.jpg",
    },
    "Tur": {
        "emoji": "🟤",
        "season": "Kharif (June-January)",
        "duration_days": 180,
        "water_need": "Low-Medium",
        "market_price_range": "₹7000-8500/quintal",
        "growth_stages": ["Germination (0-10d)", "Vegetative (10-80d)", "Flowering (80-130d)", "Pod Fill (130-160d)", "Maturity (160-180d)"],
        "tips": "Maharashtra's most important pulse. Intercrop with cotton or soybean.",
        "image_url": "/images/crops/tur.jpg",
    },
    "Gram": {
        "emoji": "🟡",
        "season": "Rabi (October-February)",
        "duration_days": 95,
        "water_need": "Low",
        "market_price_range": "₹5440-6500/quintal",
        "growth_stages": ["Germination (0-8d)", "Vegetative (8-35d)", "Flowering (35-60d)", "Pod Fill (60-85d)", "Maturity (85-100d)"],
        "tips": "Cool weather crop. Avoid waterlogged conditions.",
        "image_url": "/images/crops/gram.jpg",
    },
    "Onion": {
        "emoji": "🧅",
        "season": "Rabi & Kharif",
        "duration_days": 120,
        "water_need": "Medium",
        "market_price_range": "₹1000-3000/quintal (varies)",
        "growth_stages": ["Nursery (0-40d)", "Transplant-Bulbing (40-90d)", "Bulb Maturity (90-120d)"],
        "tips": "Nashik district produces 30% of India's onions. Stop irrigation 2 weeks before harvest.",
        "image_url": "/images/crops/onion.jpg",
    },
    "Tomato": {
        "emoji": "🍅",
        "season": "Year-round",
        "duration_days": 90,
        "water_need": "High",
        "market_price_range": "₹500-2000/quintal (varies)",
        "growth_stages": ["Nursery (0-30d)", "Vegetative (30-55d)", "Flowering (55-70d)", "Fruiting (70-90d)"],
        "tips": "Drip irrigation essential. Stake plants for better yield.",
        "image_url": "/images/crops/tomato.jpg",
    },
    "Mango": {
        "emoji": "🥭",
        "season": "Summer (March-June)",
        "duration_days": 120,
        "water_need": "Medium",
        "market_price_range": "₹4000-15000/quintal",
        "growth_stages": ["Flowering (Dec-Jan)", "Fruit Set (Jan-Feb)", "Development (Feb-May)", "Maturity (May-Jun)"],
        "tips": "Konkan region's Alphonso is world-famous. No irrigation during flowering.",
        "image_url": "/images/crops/mango.jpg",
    },
    "Grapes": {
        "emoji": "🍇",
        "season": "January-June",
        "duration_days": 180,
        "water_need": "Medium",
        "market_price_range": "₹3000-10000/quintal",
        "growth_stages": ["Pruning (Oct)", "Shoot Growth (Nov-Dec)", "Flowering (Dec-Jan)", "Berry Growth (Jan-Mar)", "Harvest (Feb-May)"],
        "tips": "Nashik is India's wine capital. Drip irrigation and training system are essential.",
        "image_url": "/images/crops/grapes.jpg",
    },
    "Orange": {
        "emoji": "🍊",
        "season": "November-January",
        "duration_days": 240,
        "water_need": "Medium",
        "market_price_range": "₹2000-5000/quintal",
        "growth_stages": ["Mrig Bahar (Jun-Jul)", "Vegetative (Jul-Oct)", "Flowering (Oct-Nov)", "Fruit Development (Nov-Jan)"],
        "tips": "Vidarbha (Nagpur) Oranges have GI Tag. Regular micronutrient spray essential.",
        "image_url": "/images/crops/orange.jpg",
    },
}


class CropPredictor:
    """
    Singleton model loader and predictor with SHAP explainability.
    Loads model files once at application startup.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._load_models()

    def _load_models(self):
        """Load all saved model files."""
        model_dir = Path("saved_models")

        if not (model_dir / "model.pkl").exists():
            logger.warning("No trained model found. Using demo mode.")
            self._demo_mode = True
            self._shap_explainer = None
            return

        self._demo_mode = False

        try:
            with open(model_dir / "model.pkl", "rb") as f:
                self.model = pickle.load(f)

            with open(model_dir / "label_encoder.pkl", "rb") as f:
                self.label_encoder = pickle.load(f)

            with open(model_dir / "district_encoder.pkl", "rb") as f:
                self.district_encoder = pickle.load(f)

            with open(model_dir / "scaler.pkl", "rb") as f:
                self.scaler = pickle.load(f)

            with open(model_dir / "metadata.json", "r") as f:
                self.metadata = json.load(f)

            self.feature_cols = self.metadata["feature_columns"]
            logger.info(f"Model loaded: {self.metadata['model_name']} ({self.metadata['accuracy_pct']} accuracy)")

            # Load SHAP analysis if available
            self._shap_data = None
            shap_path = model_dir / "shap_analysis.json"
            if shap_path.exists():
                with open(shap_path, "r") as f:
                    self._shap_data = json.load(f)
                logger.info("SHAP analysis data loaded")

            # Initialize SHAP explainer for real-time explanations
            self._shap_explainer = None
            if SHAP_AVAILABLE:
                try:
                    self._shap_explainer = shap.TreeExplainer(self.model)
                    logger.info("SHAP TreeExplainer initialized for real-time explanations")
                except Exception as e:
                    logger.warning(f"Could not initialize SHAP explainer: {e}")

        except Exception as e:
            logger.error(f"Error loading model: {e}")
            self._demo_mode = True
            self._shap_explainer = None

    def _engineer_features(self, N, P, K, pH, temperature, humidity, rainfall, district_encoded):
        """Apply same feature engineering as training (conference paper v2)."""
        NPK_total = N + P + K
        NP_ratio = N / (P + 1)
        NK_ratio = N / (K + 1)
        PK_ratio = P / (K + 1)
        temp_humidity = temperature * humidity / 100
        rainfall_per_degree = rainfall / (temperature + 1)
        N_squared = N ** 2
        pH_deviation = abs(pH - 6.5)
        moisture_index = rainfall * humidity / 1000
        nutrient_balance = abs(N - P) + abs(P - K)

        return [
            N, P, K, pH, temperature, humidity, rainfall,
            district_encoded,
            NPK_total, NP_ratio, NK_ratio, PK_ratio,
            temp_humidity, rainfall_per_degree,
            N_squared, pH_deviation, moisture_index, nutrient_balance
        ]

    def _get_shap_explanation(self, features_df) -> List[Dict]:
        """Get SHAP-based feature contributions for a prediction."""
        if self._shap_explainer is None:
            return []

        try:
            shap_values = self._shap_explainer.shap_values(features_df)

            # For the predicted class, get feature contributions
            if isinstance(shap_values, list):
                # Multi-class: average absolute across classes
                mean_abs = np.mean([np.abs(sv[0]) for sv in shap_values], axis=0)
            else:
                mean_abs = np.abs(shap_values[0])
                if mean_abs.ndim > 1:
                    mean_abs = mean_abs.mean(axis=1)

            # Map to readable feature names
            readable_names = {
                "N": "Nitrogen (N)",
                "P": "Phosphorus (P)",
                "K": "Potassium (K)",
                "pH": "Soil pH",
                "temperature": "Temperature",
                "humidity": "Humidity",
                "rainfall": "Rainfall",
                "district_encoded": "District",
                "NPK_total": "Total NPK",
                "NP_ratio": "N/P Ratio",
                "NK_ratio": "N/K Ratio",
                "PK_ratio": "P/K Ratio",
                "temp_humidity": "Temp-Humidity Index",
                "rainfall_per_degree": "Rainfall Intensity",
                "N_squared": "Nitrogen Effect",
                "pH_deviation": "pH Deviation",
                "moisture_index": "Moisture Index",
                "nutrient_balance": "Nutrient Balance",
            }

            explanations = []
            for i, col in enumerate(self.feature_cols):
                if i < len(mean_abs):
                    explanations.append({
                        "feature": readable_names.get(col, col),
                        "importance": round(float(mean_abs[i]), 4),
                    })

            explanations.sort(key=lambda x: x["importance"], reverse=True)
            return explanations[:6]  # Top 6 contributing features

        except Exception as e:
            logger.warning(f"SHAP explanation error: {e}")
            return []

    def predict(
        self,
        N: float, P: float, K: float,
        pH: float, temperature: float,
        humidity: float, rainfall: float,
        district: str,
        top_k: int = 3
    ) -> List[Dict]:
        """
        Predict top-k best crops with confidence scores and SHAP explanations.
        """

        if self._demo_mode:
            return self._demo_predict(district, top_k)

        # Encode district
        try:
            district_encoded = self.district_encoder.transform([district])[0]
        except ValueError:
            district_encoded = 0
            logger.warning(f"Unknown district: {district}")

        # Engineer features (same as training)
        features = self._engineer_features(
            N, P, K, pH, temperature, humidity, rainfall, district_encoded
        )

        # Scale
        features_scaled = self.scaler.transform([features])

        # Create DataFrame with feature names (required by XGBoost 2.0+)
        features_df = pd.DataFrame(features_scaled, columns=self.feature_cols)

        # Predict probabilities
        probabilities = self.model.predict_proba(features_df)[0]

        # Get SHAP explanations
        shap_explanation = self._get_shap_explanation(features_df)

        # Get top-k crop indices
        top_indices = np.argsort(probabilities)[::-1][:top_k]

        results = []
        for idx in top_indices:
            crop_name = self.label_encoder.classes_[idx]
            confidence = float(probabilities[idx])
            crop_details = CROP_INFO.get(crop_name, {})

            results.append({
                "crop": crop_name,
                "confidence": round(confidence * 100, 2),
                "emoji": crop_details.get("emoji", "🌱"),
                "season": crop_details.get("season", "Unknown"),
                "duration_days": crop_details.get("duration_days", 90),
                "water_need": crop_details.get("water_need", "Medium"),
                "market_price_range": crop_details.get("market_price_range", "N/A"),
                "growth_stages": crop_details.get("growth_stages", []),
                "tips": crop_details.get("tips", ""),
                "image_url": crop_details.get("image_url", "/images/crops/default.jpg"),
                "shap_explanation": shap_explanation,
            })

        return results

    def _demo_predict(self, district: str, top_k: int) -> List[Dict]:
        """Returns demo predictions when model is not trained yet."""
        demo_crops = ["Soybean", "Cotton", "Jowar"][:top_k]
        demo_confidences = [78.5, 65.2, 52.8][:top_k]

        results = []
        for crop, conf in zip(demo_crops, demo_confidences):
            crop_details = CROP_INFO.get(crop, {})
            results.append({
                "crop": crop,
                "confidence": conf,
                "emoji": crop_details.get("emoji", "🌱"),
                "season": crop_details.get("season", "Kharif"),
                "duration_days": crop_details.get("duration_days", 90),
                "water_need": crop_details.get("water_need", "Medium"),
                "market_price_range": crop_details.get("market_price_range", "N/A"),
                "growth_stages": crop_details.get("growth_stages", []),
                "tips": crop_details.get("tips", ""),
                "image_url": crop_details.get("image_url", "/images/crops/default.jpg"),
                "shap_explanation": [],
                "demo_mode": True,
            })

        return results

    def get_model_info(self) -> Dict:
        """Return model metadata and SHAP analysis summary."""
        if self._demo_mode:
            return {"status": "demo_mode", "model_loaded": False}

        info = {
            "status": "loaded",
            "model_loaded": True,
            "model_name": self.metadata.get("model_name", "Unknown"),
            "accuracy": self.metadata.get("accuracy_pct", "N/A"),
            "version": self.metadata.get("version", "1.0.0"),
            "methodology": self.metadata.get("methodology", "standard"),
            "shap_available": self._shap_explainer is not None,
        }

        if self._shap_data:
            info["shap_summary"] = {
                "top_features": self._shap_data.get("feature_importance", [])[:5],
                "attribution_stability": self._shap_data.get("top5_consistency", None),
            }

        return info

    @property
    def supported_districts(self) -> List[str]:
        if self._demo_mode:
            return ["Pune", "Nashik", "Aurangabad", "Nagpur", "Amravati"]
        return list(self.district_encoder.classes_)

    @property
    def supported_crops(self) -> List[str]:
        if self._demo_mode:
            return list(CROP_INFO.keys())
        return list(self.label_encoder.classes_)
