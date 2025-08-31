import os
import pickle
import logging
from datetime import datetime
from typing import Optional, Dict, Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, average_precision_score

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class RiskPredictionModel:
    def __init__(self):
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            class_weight='balanced'
        )
        self.scaler = StandardScaler()
        self.feature_names = [
            'age', 'gender_encoded', 'systolic_bp', 'diastolic_bp',
            'heart_rate', 'weight', 'glucose', 'cholesterol',
            'creatinine', 'hba1c', 'medication_adherence'
        ]
        self.is_fitted = False

    def prepare_features(self, patient_data: Dict[str, Any]) -> np.ndarray:
        features = {}

        # Patient demographics
        patient = patient_data.get('patient', {})
        dob = patient.get('dob')
        if dob:
            try:
                dob_dt = datetime.fromisoformat(dob.replace('Z', '+00:00'))
                features['age'] = (datetime.now() - dob_dt).days / 365.25
            except Exception:
                features['age'] = 65
        else:
            features['age'] = 65

        gender = patient.get('gender', '').lower()
        features['gender_encoded'] = 1 if gender == 'male' else 0

        # Latest vitals
        latest_vitals = patient_data.get('vitals', [{}])[-1]
        bp = latest_vitals.get('blood_pressure', {})
        features['systolic_bp'] = bp.get('systolic', 120)
        features['diastolic_bp'] = bp.get('diastolic', 80)
        features['heart_rate'] = latest_vitals.get('heart_rate', 70)
        features['weight'] = latest_vitals.get('weight', 70)
        features['glucose'] = latest_vitals.get('glucose', 100)

        # Latest labs
        latest_labs = patient_data.get('labs', [{}])[-1]
        features['cholesterol'] = latest_labs.get('cholesterol', 200)
        features['creatinine'] = latest_labs.get('creatinine', 1.0)
        features['hba1c'] = latest_labs.get('hba1c', 5.5)

        # Medication adherence
        medications = patient_data.get('medications', [])
        adherence_scores = [med.get('adherence', 0.8) for med in medications]
        features['medication_adherence'] = np.mean(adherence_scores) if adherence_scores else 0.8

        feature_array = np.array([features[name] for name in self.feature_names]).reshape(1, -1)
        return feature_array

    def generate_synthetic_data(self, n_samples: int = 1000):
        np.random.seed(42)
        data = {
            'age': np.random.normal(65, 15, n_samples),
            'gender_encoded': np.random.binomial(1, 0.5, n_samples),
            'systolic_bp': np.random.normal(130, 20, n_samples),
            'diastolic_bp': np.random.normal(85, 15, n_samples),
            'heart_rate': np.random.normal(75, 15, n_samples),
            'weight': np.random.normal(75, 20, n_samples),
            'glucose': np.random.normal(110, 30, n_samples),
            'cholesterol': np.random.normal(200, 50, n_samples),
            'creatinine': np.random.normal(1.2, 0.5, n_samples),
            'hba1c': np.random.normal(6.5, 1.5, n_samples),
            'medication_adherence': np.random.beta(8, 2, n_samples)
        }

        risk_factors = (
            (data['age'] - 50) / 50 * 0.2 +
            (data['systolic_bp'] - 120) / 40 * 0.15 +
            (data['glucose'] - 100) / 50 * 0.15 +
            (data['cholesterol'] - 200) / 100 * 0.1 +
            (data['hba1c'] - 5.5) / 2 * 0.2 +
            (1 - data['medication_adherence']) * 0.2
        )

        risk_scores = 1 / (1 + np.exp(-(risk_factors + np.random.normal(0, 0.1, n_samples))))
        labels = (risk_scores > 0.7).astype(int)

        return pd.DataFrame(data), labels, risk_scores

    def train(self, X: Optional[pd.DataFrame] = None, y: Optional[np.ndarray] = None) -> Dict[str, float]:
        if X is None or y is None:
            logging.info("Generating synthetic training data...")
            X, y, _ = self.generate_synthetic_data()

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        logging.info("Training model...")
        self.model.fit(X_train_scaled, y_train)

        train_pred = self.model.predict_proba(X_train_scaled)[:, 1]
        test_pred = self.model.predict_proba(X_test_scaled)[:, 1]

        metrics = {
            'train_auc': roc_auc_score(y_train, train_pred),
            'test_auc': roc_auc_score(y_test, test_pred),
            'train_auprc': average_precision_score(y_train, train_pred),
            'test_auprc': average_precision_score(y_test, test_pred)
        }

        logging.info(f"Training AUC: {metrics['train_auc']:.3f}, Test AUC: {metrics['test_auc']:.3f}")
        logging.info(f"Training AUPRC: {metrics['train_auprc']:.3f}, Test AUPRC: {metrics['test_auprc']:.3f}")

        self.is_fitted = True
        return metrics

    def predict_proba(self, patient_data: Dict[str, Any]) -> float:
        if not self.is_fitted:
            raise ValueError("Model must be trained before prediction.")
        features = self.prepare_features(patient_data)
        features_scaled = self.scaler.transform(features)
        return float(self.model.predict_proba(features_scaled)[0, 1])

    def get_feature_importance(self) -> Optional[Dict[str, float]]:
        if not self.is_fitted:
            return None
        return dict(zip(self.feature_names, self.model.feature_importances_))

    def save(self, filepath: str):
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'is_fitted': self.is_fitted
        }
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        logging.info(f"Model saved to {filepath}")

    def load(self, filepath: str):
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.feature_names = model_data['feature_names']
        self.is_fitted = model_data['is_fitted']
        logging.info(f"Model loaded from {filepath}")


def create_and_save_model() -> RiskPredictionModel:
    logging.info("Creating and training risk prediction model...")
    model = RiskPredictionModel()
    metrics = model.train()
    model_path = os.path.join(os.path.dirname(__file__), 'model.pkl')
    model.save(model_path)
    logging.info(f"Model saved to: {model_path}")
    logging.info(f"Performance metrics: {metrics}")
    return model


if __name__ == "__main__":
    create_and_save_model()
