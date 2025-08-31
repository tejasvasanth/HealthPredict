import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, average_precision_score
import pickle
import os

class RiskPredictionModel:
    """A simple risk prediction model for demonstration purposes."""
    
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
    
    def prepare_features(self, patient_data):
        """Prepare features from patient data for prediction."""
        features = {}
        
        # Patient demographics
        if 'patient' in patient_data:
            patient = patient_data['patient']
            # Calculate age from DOB
            if 'dob' in patient:
                from datetime import datetime
                dob = datetime.fromisoformat(patient['dob'].replace('Z', '+00:00'))
                age = (datetime.now() - dob).days / 365.25
                features['age'] = age
            else:
                features['age'] = 65  # Default age
            
            # Encode gender (0 for female, 1 for male)
            features['gender_encoded'] = 1 if patient.get('gender', '').lower() == 'male' else 0
        else:
            features['age'] = 65
            features['gender_encoded'] = 0
        
        # Latest vitals
        if 'vitals' in patient_data and patient_data['vitals']:
            latest_vitals = patient_data['vitals'][-1]  # Most recent
            
            if 'blood_pressure' in latest_vitals and latest_vitals['blood_pressure']:
                bp = latest_vitals['blood_pressure']
                features['systolic_bp'] = bp.get('systolic', 120)
                features['diastolic_bp'] = bp.get('diastolic', 80)
            else:
                features['systolic_bp'] = 120
                features['diastolic_bp'] = 80
            
            features['heart_rate'] = latest_vitals.get('heart_rate', 70)
            features['weight'] = latest_vitals.get('weight', 70)
            features['glucose'] = latest_vitals.get('glucose', 100)
        else:
            features.update({
                'systolic_bp': 120,
                'diastolic_bp': 80,
                'heart_rate': 70,
                'weight': 70,
                'glucose': 100
            })
        
        # Latest labs
        if 'labs' in patient_data and patient_data['labs']:
            latest_labs = patient_data['labs'][-1]  # Most recent
            features['cholesterol'] = latest_labs.get('cholesterol', 200)
            features['creatinine'] = latest_labs.get('creatinine', 1.0)
            features['hba1c'] = latest_labs.get('hba1c', 5.5)
        else:
            features.update({
                'cholesterol': 200,
                'creatinine': 1.0,
                'hba1c': 5.5
            })
        
        # Medication adherence
        if 'medications' in patient_data and patient_data['medications']:
            adherence_scores = [med.get('adherence', 0.8) for med in patient_data['medications']]
            features['medication_adherence'] = np.mean(adherence_scores)
        else:
            features['medication_adherence'] = 0.8
        
        # Convert to array in the correct order
        feature_array = np.array([features[name] for name in self.feature_names]).reshape(1, -1)
        return feature_array
    
    def generate_synthetic_data(self, n_samples=1000):
        """Generate synthetic training data for demonstration."""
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
        
        # Create risk scores based on realistic medical relationships
        risk_factors = (
            (data['age'] - 50) / 50 * 0.2 +  # Age factor
            (data['systolic_bp'] - 120) / 40 * 0.15 +  # BP factor
            (data['glucose'] - 100) / 50 * 0.15 +  # Glucose factor
            (data['cholesterol'] - 200) / 100 * 0.1 +  # Cholesterol factor
            (data['hba1c'] - 5.5) / 2 * 0.2 +  # HbA1c factor
            (1 - data['medication_adherence']) * 0.2  # Adherence factor
        )
        
        # Add some noise and convert to probabilities
        risk_scores = 1 / (1 + np.exp(-(risk_factors + np.random.normal(0, 0.1, n_samples))))
        
        # Create binary labels (high risk > 0.7)
        labels = (risk_scores > 0.7).astype(int)
        
        X = pd.DataFrame(data)
        y = labels
        
        return X, y, risk_scores
    
    def train(self, X=None, y=None):
        """Train the model with provided or synthetic data."""
        if X is None or y is None:
            print("Generating synthetic training data...")
            X, y, _ = self.generate_synthetic_data()
        
        # Split the data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train model
        print("Training model...")
        self.model.fit(X_train_scaled, y_train)
        
        # Evaluate
        train_pred = self.model.predict_proba(X_train_scaled)[:, 1]
        test_pred = self.model.predict_proba(X_test_scaled)[:, 1]
        
        train_auc = roc_auc_score(y_train, train_pred)
        test_auc = roc_auc_score(y_test, test_pred)
        train_auprc = average_precision_score(y_train, train_pred)
        test_auprc = average_precision_score(y_test, test_pred)
        
        print(f"Training AUC: {train_auc:.3f}, Test AUC: {test_auc:.3f}")
        print(f"Training AUPRC: {train_auprc:.3f}, Test AUPRC: {test_auprc:.3f}")
        
        self.is_fitted = True
        return {
            'train_auc': train_auc,
            'test_auc': test_auc,
            'train_auprc': train_auprc,
            'test_auprc': test_auprc
        }
    
    def predict_proba(self, patient_data):
        """Predict risk probability for a patient."""
        if not self.is_fitted:
            raise ValueError("Model must be trained before making predictions")
        
        features = self.prepare_features(patient_data)
        features_scaled = self.scaler.transform(features)
        
        # Get probability of high risk (class 1)
        risk_prob = self.model.predict_proba(features_scaled)[0, 1]
        return float(risk_prob)
    
    def get_feature_importance(self):
        """Get feature importance from the trained model."""
        if not self.is_fitted:
            return None
        
        importance = self.model.feature_importances_
        return dict(zip(self.feature_names, importance))
    
    def save(self, filepath):
        """Save the trained model to a file."""
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'is_fitted': self.is_fitted
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"Model saved to {filepath}")
    
    def load(self, filepath):
        """Load a trained model from a file."""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.feature_names = model_data['feature_names']
        self.is_fitted = model_data['is_fitted']
        
        print(f"Model loaded from {filepath}")


def create_and_save_model():
    """Create, train, and save a model for the application."""
    print("Creating and training risk prediction model...")
    
    model = RiskPredictionModel()
    metrics = model.train()
    
    # Save the model
    model_path = os.path.join(os.path.dirname(__file__), 'model.pkl')
    model.save(model_path)
    
    print("\nModel training completed!")
    print(f"Model saved to: {model_path}")
    print(f"Performance metrics: {metrics}")
    
    return model


if __name__ == "__main__":
    # Create and save the model when this script is run directly
    create_and_save_model()