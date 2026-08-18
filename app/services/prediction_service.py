import sys
import os
import joblib
import numpy as np
from collections import Counter
from typing import Dict, Any, Tuple

# Valid options
VALID_SOIL_TYPES = ["Clay", "Loamy", "Peaty", "Sandy", "Silty"]
VALID_REGIONS = ["East", "North", "South", "West"]
VALID_CROPS = ["banana", "chickpea", "coffee", "cotton", "maize", "rice", "sugarcane", "wheat"]

# 1. Custom model classes required for unpickling custom tree/forest structures
class Node:
    def __init__(self, *args, **kwargs):
        pass

class DecisionTreeCustom:
    def predict_sample(self, x: np.ndarray) -> Any:
        node = getattr(self, 'root_', None)
        while node is not None:
            if getattr(node, 'left', None) is None and getattr(node, 'right', None) is None:
                return getattr(node, 'value', None)
            feat_idx = getattr(node, 'feature_index', None)
            if feat_idx is None:
                return getattr(node, 'value', None)
            val = x[feat_idx]
            if val <= getattr(node, 'threshold', 0.0):
                node = getattr(node, 'left', None)
            else:
                node = getattr(node, 'right', None)
        return None

class RandomForestCustom:
    def predict_sample(self, x: np.ndarray) -> Any:
        trees = getattr(self, 'trees_', [])
        if not trees:
            return None
        preds = [t.predict_sample(x) for t in trees if t is not None]
        counts = Counter(preds)
        most_common = counts.most_common(1)[0][0]
        return most_common

def impurity_entropy(y):
    pass

def impurity_mse(y):
    pass


def _register_custom_classes():
    """Inject required stub classes into sys.modules['__main__'] before unpickling."""
    main_mod = sys.modules['__main__']
    if not hasattr(main_mod, 'Node'):
        setattr(main_mod, 'Node', Node)
    if not hasattr(main_mod, 'DecisionTreeCustom'):
        setattr(main_mod, 'DecisionTreeCustom', DecisionTreeCustom)
    if not hasattr(main_mod, 'RandomForestCustom'):
        setattr(main_mod, 'RandomForestCustom', RandomForestCustom)
    if not hasattr(main_mod, 'impurity_entropy'):
        setattr(main_mod, 'impurity_entropy', impurity_entropy)
    if not hasattr(main_mod, 'impurity_mse'):
        setattr(main_mod, 'impurity_mse', impurity_mse)


class PredictionService:
    """Shared Model Prediction Service for Crop Recommendation, Plantation Day, and Harvest Days."""
    
    _instance = None
    _models_loaded = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PredictionService, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._models_loaded:
            self.load_models()

    def load_models(self):
        _register_custom_classes()
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        crop_model_path = os.path.join(base_dir, "crop_recommendation_rf.pkl")
        plant_model_path = os.path.join(base_dir, "plantation_day_tree.pkl")
        harvest_model_path = os.path.join(base_dir, "harvest_days_tree.pkl")
        metadata_path = os.path.join(base_dir, "model_metadata.pkl")

        try:
            self.crop_model = joblib.load(crop_model_path)
            self.plantation_model = joblib.load(plant_model_path)
            self.harvest_model = joblib.load(harvest_model_path)
            self.metadata = joblib.load(metadata_path)
            self._models_loaded = True
            print("[PredictionService] All 3 pre-trained ML models and metadata successfully loaded into memory.")
        except Exception as e:
            print(f"[PredictionService] CRITICAL ERROR loading ML models: {e}")
            raise RuntimeError(f"Failed to load pre-trained ML models: {e}")

    def _validate_common_inputs(self, N: float, P: float, K: float, temp: float, humidity: float, ph: float, rainfall: float, soil_type: str, region: str) -> Tuple[str, str]:
        if not isinstance(N, (int, float)) or not isinstance(P, (int, float)) or not isinstance(K, (int, float)):
            raise ValueError("NPK soil values (N, P, K) must be numeric.")
        if not isinstance(temp, (int, float)) or not isinstance(humidity, (int, float)) or not isinstance(ph, (int, float)) or not isinstance(rainfall, (int, float)):
            raise ValueError("Climate/soil parameters (temperature, humidity, ph, rainfall) must be numeric.")
        
        if ph < 0.0 or ph > 14.0:
            raise ValueError("Soil pH must be between 0.0 and 14.0.")
        if rainfall < 0.0:
            raise ValueError("Rainfall cannot be negative.")

        normalized_soil = soil_type.strip().capitalize()
        if normalized_soil not in VALID_SOIL_TYPES:
            raise ValueError(f"Invalid soil_type '{soil_type}'. Must be one of: {VALID_SOIL_TYPES}")

        normalized_region = region.strip().capitalize()
        if normalized_region not in VALID_REGIONS:
            raise ValueError(f"Invalid region '{region}'. Must be one of: {VALID_REGIONS}")

        return normalized_soil, normalized_region

    def _validate_crop(self, crop: str) -> str:
        if not crop or not isinstance(crop, str):
            raise ValueError("Crop name is required and must be a string.")
        normalized_crop = crop.strip().lower()
        if normalized_crop not in VALID_CROPS:
            raise ValueError(f"Invalid crop '{crop}'. Must be one of: {VALID_CROPS}")
        return normalized_crop

    def _encode_crop_features(self, N: float, P: float, K: float, temp: float, humidity: float, ph: float, rainfall: float, soil_type: str, region: str) -> np.ndarray:
        vec = [float(N), float(P), float(K), float(temp), float(humidity), float(ph), float(rainfall)]
        for s in VALID_SOIL_TYPES:
            vec.append(1.0 if s == soil_type else 0.0)
        for r in VALID_REGIONS:
            vec.append(1.0 if r == region else 0.0)
        return np.array(vec, dtype=float)

    def _encode_reg_features(self, N: float, P: float, K: float, temp: float, humidity: float, ph: float, rainfall: float, soil_type: str, region: str, crop: str) -> np.ndarray:
        crop_features = list(self._encode_crop_features(N, P, K, temp, humidity, ph, rainfall, soil_type, region))
        for c in VALID_CROPS:
            crop_features.append(1.0 if c == crop else 0.0)
        return np.array(crop_features, dtype=float)

    def predict_crop(self, N: float, P: float, K: float, temperature: float, humidity: float, ph: float, rainfall: float, soil_type: str, region: str) -> Dict[str, Any]:
        """MODEL 1: Given soil/climate conditions, predict the recommended crop."""
        norm_soil, norm_region = self._validate_common_inputs(N, P, K, temperature, humidity, ph, rainfall, soil_type, region)
        x_vec = self._encode_crop_features(N, P, K, temperature, humidity, ph, rainfall, norm_soil, norm_region)
        
        pred_idx = self.crop_model.predict_sample(x_vec)
        if pred_idx is None:
            raise RuntimeError("Crop recommendation model failed to produce a prediction.")
        
        crop_classes = self.metadata.get('crop_classes', VALID_CROPS)
        recommended_crop = str(crop_classes[pred_idx])

        inputs_used = {
            "N": N, "P": P, "K": K,
            "temperature": temperature, "humidity": humidity,
            "ph": ph, "rainfall": rainfall,
            "soil_type": norm_soil, "region": norm_region
        }

        return {
            "recommended_crop": recommended_crop,
            "inputs_used": inputs_used,
            "model": "crop_recommendation_rf"
        }

    def predict_plantation_day(self, N: float, P: float, K: float, temperature: float, humidity: float, ph: float, rainfall: float, soil_type: str, region: str, crop: str) -> Dict[str, Any]:
        """MODEL 2: Given soil/climate conditions AND crop, predict recommended plantation day."""
        norm_soil, norm_region = self._validate_common_inputs(N, P, K, temperature, humidity, ph, rainfall, soil_type, region)
        norm_crop = self._validate_crop(crop)

        x_vec = self._encode_reg_features(N, P, K, temperature, humidity, ph, rainfall, norm_soil, norm_region, norm_crop)
        pred_day = self.plantation_model.predict_sample(x_vec)
        if pred_day is None:
            raise RuntimeError("Plantation day model failed to produce a prediction.")

        inputs_used = {
            "N": N, "P": P, "K": K,
            "temperature": temperature, "humidity": humidity,
            "ph": ph, "rainfall": rainfall,
            "soil_type": norm_soil, "region": norm_region, "crop": norm_crop
        }

        return {
            "recommended_plantation_day": round(float(pred_day), 1),
            "inputs_used": inputs_used,
            "model": "plantation_day_tree"
        }

    def predict_harvest_days(self, N: float, P: float, K: float, temperature: float, humidity: float, ph: float, rainfall: float, soil_type: str, region: str, crop: str) -> Dict[str, Any]:
        """MODEL 3: Given soil/climate conditions AND crop, predict estimated days until harvest."""
        norm_soil, norm_region = self._validate_common_inputs(N, P, K, temperature, humidity, ph, rainfall, soil_type, region)
        norm_crop = self._validate_crop(crop)

        x_vec = self._encode_reg_features(N, P, K, temperature, humidity, ph, rainfall, norm_soil, norm_region, norm_crop)
        pred_days = self.harvest_model.predict_sample(x_vec)
        if pred_days is None:
            raise RuntimeError("Harvest days model failed to produce a prediction.")

        inputs_used = {
            "N": N, "P": P, "K": K,
            "temperature": temperature, "humidity": humidity,
            "ph": ph, "rainfall": rainfall,
            "soil_type": norm_soil, "region": norm_region, "crop": norm_crop
        }

        return {
            "estimated_harvest_days": round(float(pred_days), 1),
            "inputs_used": inputs_used,
            "model": "harvest_days_tree"
        }


# Global singleton instance accessor
prediction_service = PredictionService()
