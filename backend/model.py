import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, accuracy_score, classification_report
from sklearn.calibration import CalibratedClassifierCV
from sklearn.isotonic import IsotonicRegression
from typing import Dict, Any, Optional, List
import pickle
import os
import logging
import joblib
from datetime import datetime
import math

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RiskPredictionModel:
    """Generalized Health Deterioration Score Model using Logistic Regression"""
    
    def __init__(self):
        self.model = None
        self.calibrated_model = None  # Calibrated version for better probabilities
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_names = []
        self.is_fitted = False
        self.dataset_path = os.path.join(os.path.dirname(__file__), '..', 'patients_updated.csv')
        self.beta_coefficients = {}  # Learned weights for static features
        self.gamma_coefficients = {}  # Learned weights for time-based deltas
        self.beta_0 = 0.0  # Intercept/bias term
        self.risk_thresholds = {'low': 0.25, 'moderate': 0.65}  # Calibrated thresholds
        
        # Try to load pre-trained model to avoid training delay
        self._try_load_pretrained_model()
        
    def _try_load_pretrained_model(self):
        """Try to load a pre-trained model to avoid training delay"""
        try:
            # Check for pre-trained models in the root directory
            root_dir = os.path.join(os.path.dirname(__file__), '..')
            model_paths = [
                os.path.join(root_dir, 'health_deterioration_model.pkl'),
                os.path.join(root_dir, 'deterioration_90day_model.pkl'),
                os.path.join(os.path.dirname(__file__), 'trained_model.pkl')
            ]
            
            for model_path in model_paths:
                if os.path.exists(model_path):
                    logger.info(f"Loading pre-trained model from: {model_path}")
                    try:
                        # Try to load with joblib first (scikit-learn format)
                        model_data = joblib.load(model_path)
                        if hasattr(model_data, 'predict'):
                            # It's a direct model object
                            self.model = model_data
                            self.calibrated_model = model_data
                            self.is_fitted = True
                            # Set default feature names for common health metrics
                            self._set_default_features()
                            logger.info("Successfully loaded pre-trained model")
                            return
                        elif isinstance(model_data, dict) and 'model' in model_data:
                            # It's a dictionary with model components
                            self.model = model_data['model']
                            self.calibrated_model = model_data['model']
                            self.scaler = model_data.get('scaler', StandardScaler())
                            self.label_encoders = model_data.get('label_encoders', {})
                            self.feature_names = model_data.get('feature_columns', [])
                            self.is_fitted = True
                            logger.info(f"Successfully loaded pre-trained model with {len(self.feature_names)} features")
                            return
                    except:
                        # Try pickle format
                        try:
                            self.load(model_path)
                            logger.info("Successfully loaded pre-trained model with pickle")
                            return
                        except Exception as e:
                            logger.warning(f"Could not load model from {model_path}: {e}")
                            continue
            
            logger.info("No pre-trained model found, will train on first prediction")
            
        except Exception as e:
            logger.warning(f"Error trying to load pre-trained model: {e}")
    
    def _set_default_features(self):
        """Set default feature names for health metrics"""
        self.feature_names = [
            'Age', 'Sex', 'GeneralHealth', 'PhysicalHealthDays', 'MentalHealthDays',
            'LastCheckupTime', 'PhysicalActivities', 'SleepHours', 'RemovedTeeth',
            'HadHeartAttack', 'HadAngina', 'HadStroke', 'HadAsthma', 'HadSkinCancer',
            'HadCOPD', 'HadDepressiveDisorder', 'HadKidneyDisease', 'HadArthritis',
            'HadDiabetes', 'DeafOrHardOfHearing', 'BlindOrVisionDifficulty',
            'DifficultyConcentrating', 'DifficultyWalking', 'DifficultyDressingBathing',
            'DifficultyErrands', 'SmokerStatus', 'ECigaretteUsage', 'ChestScan',
            'RaceEthnicityCategory', 'AgeCategory', 'HeightInMeters', 'WeightInKilograms',
            'BMI', 'AlcoholDrinkers', 'HIVTesting', 'FluVaxLast12', 'PneumoVaxEver',
            'TetanusLast10Tdap', 'HighRiskLastYear', 'CovidPos'
        ]
        
        # Initialize scaler with identity transformation for quick predictions
        self.scaler = StandardScaler()
        self.scaler.mean_ = np.zeros(len(self.feature_names))
        self.scaler.scale_ = np.ones(len(self.feature_names))
        
    def _calculate_prediction_confidence(self, score: float) -> float:
        """Calculate confidence level for the prediction based on score distribution"""
        # Higher confidence for scores closer to extremes (0 or 1)
        # Lower confidence for scores in the middle range
        distance_from_middle = abs(score - 0.5)
        confidence = 0.5 + distance_from_middle
        return round(min(confidence, 1.0), 3)
        
    def load_and_preprocess_data(self) -> tuple:
        """Load and preprocess the dataset"""
        try:
            # Load dataset
            df = pd.read_csv(self.dataset_path)
            logger.info(f"Loaded dataset with {len(df)} records and {len(df.columns)} columns")
            
            # Remove non-feature columns and use RiskScore as target
            df_processed = df.drop(['PatientID', 'State'], axis=1, errors='ignore')
            
            # Use the calculated RiskScore as target variable
            y = df['RiskScore']
            X = df_processed.drop(['RiskScore'], axis=1, errors='ignore')
            
            logger.info(f"Using RiskScore as target variable: mean={y.mean():.3f}, std={y.std():.3f}")
            
            # Process categorical variables
            categorical_cols = X.select_dtypes(include=['object']).columns
            
            for col in categorical_cols:
                if col not in self.label_encoders:
                    self.label_encoders[col] = LabelEncoder()
                X[col] = self.label_encoders[col].fit_transform(X[col].astype(str))
            
            # Handle binary categorical columns (Yes/No)
            binary_cols = ['HadHeartAttack', 'HadAngina', 'HadStroke', 'HadAsthma', 'HadSkinCancer', 
                          'HadCOPD', 'HadDepressiveDisorder', 'HadKidneyDisease', 'HadArthritis',
                          'DeafOrHardOfHearing', 'BlindOrVisionDifficulty', 'DifficultyConcentrating',
                          'DifficultyWalking', 'DifficultyDressingBathing', 'DifficultyErrands',
                          'ChestScan', 'AlcoholDrinkers', 'HIVTesting', 'FluVaxLast12', 'PneumoVaxEver',
                          'HighRiskLastYear']
            
            for col in binary_cols:
                if col in X.columns:
                    X[col] = X[col].astype(int)
            
            # Handle HadDiabetes special case
            if 'HadDiabetes' in X.columns:
                diabetes_map = {'Yes': 1, 'No': 0, 'No, pre-diabetes or borderline diabetes': 0.5}
                X['HadDiabetes'] = X['HadDiabetes'].map(diabetes_map).fillna(0)
            
            # Store feature names
            self.feature_names = list(X.columns)
            
            return X, y
            
        except Exception as e:
            logger.error(f"Error loading/preprocessing data: {e}")
            raise
    
    def _create_deterioration_labels(self, df: pd.DataFrame) -> pd.Series:
        """Create realistic deterioration scores based on evidence-based medical risk factors"""
        deterioration_score = pd.Series(0.0, index=df.index)
        
        # Major cardiovascular conditions (high impact) - increased weights for realism
        deterioration_score += df['HadHeartAttack'].astype(int) * 0.45
        deterioration_score += df['HadStroke'].astype(int) * 0.50  # Stroke has highest impact
        deterioration_score += df['HadAngina'].astype(int) * 0.35
        
        # Chronic organ diseases (high impact) - enhanced for accuracy
        deterioration_score += df['HadKidneyDisease'].astype(int) * 0.40  # Kidney disease is serious
        deterioration_score += df['HadCOPD'].astype(int) * 0.35  # COPD significantly impacts health
        
        # Diabetes (variable impact based on type) - more realistic weighting
        diabetes_map = {'Yes': 0.35, 'No': 0.0, 'No, pre-diabetes or borderline diabetes': 0.15}
        deterioration_score += df['HadDiabetes'].map(diabetes_map).fillna(0.0)
        
        # Other chronic conditions (moderate impact)
        deterioration_score += df['HadArthritis'].astype(int) * 0.12
        deterioration_score += df['HadAsthma'].astype(int) * 0.10
        deterioration_score += df['HadDepressiveDisorder'].astype(int) * 0.15
        deterioration_score += df['HadSkinCancer'].astype(int) * 0.05
        
        # Functional limitations (cumulative impact)
        functional_cols = ['DifficultyWalking', 'DifficultyDressingBathing', 'DifficultyErrands', 
                          'DifficultyConcentrating', 'DeafOrHardOfHearing', 'BlindOrVisionDifficulty']
        functional_score = df[functional_cols].astype(int).sum(axis=1) * 0.05
        deterioration_score += functional_score
        
        # Age factor (more realistic exponential increase) - enhanced for medical accuracy
        age_map = {
            'Age 18 to 24': 0.0, 'Age 25 to 29': 0.0, 'Age 30 to 34': 0.0,
            'Age 35 to 39': 0.02, 'Age 40 to 44': 0.04, 'Age 45 to 49': 0.06,
            'Age 50 to 54': 0.08, 'Age 55 to 59': 0.12, 'Age 60 to 64': 0.16,
            'Age 65 to 69': 0.25, 'Age 70 to 74': 0.32, 'Age 75 to 79': 0.40,
            'Age 80 or older': 0.55
        }
        deterioration_score += df['AgeCategory'].map(age_map).fillna(0.0)
        
        # General health status modifier (more realistic weighting)
        health_map = {
            'Excellent': -0.10, 'Very good': -0.05, 'Good': 0.0,
            'Fair': 0.15, 'Poor': 0.30
        }
        deterioration_score += df['GeneralHealth'].map(health_map).fillna(0.0)
        
        # BMI risk factor (enhanced medical accuracy)
        bmi_risk = pd.Series(0.0, index=df.index)
        bmi_risk.loc[df['BMI'] < 18.5] = 0.08  # Underweight - higher risk
        bmi_risk.loc[df['BMI'] >= 30] = 0.15   # Obese - increased risk
        bmi_risk.loc[df['BMI'] >= 35] = 0.25   # Severely obese - high risk
        deterioration_score += bmi_risk
        
        # Lifestyle risk factors
        smoking_map = {
            'Never smoked': 0.0, 'Former smoker': 0.05, 'Current smoker - now smokes every day': 0.15,
            'Current smoker - now smokes some days': 0.10
        }
        deterioration_score += df['SmokerStatus'].map(smoking_map).fillna(0.0)
        
        # Normalize to 0-1 range and add some noise for variability
        deterioration_score = np.clip(deterioration_score, 0, 1)
        
        # Add small random noise to create more realistic distribution
        np.random.seed(42)
        noise = np.random.normal(0, 0.02, len(deterioration_score))
        deterioration_score = np.clip(deterioration_score + noise, 0, 1)
        
        logger.info(f"Created deterioration labels: mean={deterioration_score.mean():.3f}, std={deterioration_score.std():.3f}")
        return deterioration_score
    
    def train(self, use_real_data: bool = True) -> Dict[str, float]:
        """Train the model on the dataset with probability calibration"""
        try:
            if use_real_data:
                X, y = self.load_and_preprocess_data()
            else:
                # Generate synthetic data for testing
                X, y = self._generate_synthetic_data()
            
            # Store the full dataset as instance attributes
            self.X = X
            self.y = y
            
            # Split data (no stratification for continuous target)
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            # Store test data for evaluation
            self.X_test = X_test
            self.y_test = y_test
            
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Store scaled test data for evaluation
            self.X_test_scaled = X_test_scaled
            
            # Convert continuous target to binary for random forest classification
            y_binary = (y_train > 0.5).astype(int)
            y_test_binary = (y_test > 0.5).astype(int)
            
            # Train base Random Forest model with improved parameters for medical predictions
            base_model = RandomForestClassifier(
                n_estimators=200,  # Increased for better stability
                max_depth=12,      # Slightly deeper for complex medical patterns
                min_samples_split=10,  # More conservative to prevent overfitting
                min_samples_leaf=5,    # Ensure sufficient samples per leaf
                random_state=42,
                class_weight='balanced_subsample',  # Better for imbalanced medical data
                max_features='sqrt'  # Prevent overfitting
            )
            
            # Train base model
            base_model.fit(X_train_scaled, y_binary)
            
            # Apply probability calibration using Platt scaling
            self.calibrated_model = CalibratedClassifierCV(
                base_model, 
                method='sigmoid',  # Platt scaling for better probability estimates
                cv=5  # 5-fold cross-validation for calibration
            )
            
            self.calibrated_model.fit(X_train_scaled, y_binary)
            self.model = base_model  # Keep base model for feature importance
            self.is_fitted = True
            
            # Store feature importances as coefficients for the formula
            self.beta_0 = 0.0  # Random Forest doesn't have intercept
            self.beta_coefficients = dict(zip(self.feature_names, self.model.feature_importances_))
            
            # Initialize gamma coefficients for time-based deltas
            # In a real implementation, these would be learned from longitudinal data
            # For now, we'll set reasonable defaults based on medical knowledge
            self._initialize_gamma_coefficients()
            
            # Evaluate model
            y_pred_proba = self.model.predict_proba(X_test_scaled)[:, 1]
            y_pred_binary = self.model.predict(X_test_scaled)
            
            metrics = {
                'accuracy': accuracy_score(y_test_binary, y_pred_binary),
                'mse': mean_squared_error(y_test, y_pred_proba),
                'mae': mean_absolute_error(y_test, y_pred_proba),
                'r2_score': r2_score(y_test, y_pred_proba)
            }
            
            # Validate probability calibration
            self._validate_probability_calibration(y_test_binary, y_pred_proba)
            
            # Store test data for evaluation
            self.X_test_scaled = X_test_scaled
            self.y_test = y_test
            
            logger.info(f"Model trained successfully. Metrics: {metrics}")
            return metrics
            
        except Exception as e:
            logger.error(f"Error training model: {e}")
            raise
    
    def _generate_synthetic_data(self, n_samples: int = 1000) -> tuple:
        """Generate synthetic health data for testing"""
        np.random.seed(42)
        
        # Generate synthetic features matching the expected input format
        data = {
            'age': np.random.randint(18, 90, n_samples),
            'gender': np.random.choice([0, 1], n_samples),  # 0=female, 1=male
            'systolic_bp': np.random.normal(130, 20, n_samples),
            'diastolic_bp': np.random.normal(80, 10, n_samples),
            'heart_rate': np.random.normal(70, 15, n_samples),
            'weight': np.random.normal(70, 15, n_samples),
            'glucose': np.random.normal(100, 30, n_samples),
            'cholesterol': np.random.normal(200, 40, n_samples),
            'creatinine': np.random.normal(1.0, 0.3, n_samples),
            'hba1c': np.random.normal(5.5, 1.0, n_samples),
            'medication_adherence': np.random.uniform(0.5, 1.0, n_samples)
        }
        
        X = pd.DataFrame(data)
        
        # Generate target based on risk factors
        risk_score = (
            (X['age'] > 65).astype(int) * 0.3 +
            (X['systolic_bp'] > 140).astype(int) * 0.2 +
            (X['glucose'] > 126).astype(int) * 0.2 +
            (X['cholesterol'] > 240).astype(int) * 0.1 +
            (X['creatinine'] > 1.2).astype(int) * 0.2
        )
        
        y = (risk_score > 0.4).astype(int)
        
        self.feature_names = list(X.columns)
        return X, y
    
    def predict_deterioration_score(self, health_metrics: Dict[str, Any], previous_metrics: Optional[Dict[str, Any]] = None) -> float:
        """Predict deterioration score using Random Forest model
        
        Uses the trained Random Forest to predict the probability of health deterioration
        based on patient features and optionally previous metrics for trend analysis.
        """
        if not self.is_fitted:
            logger.warning("Model not fitted, training with real data")
            self.train(use_real_data=True)
        
        try:
            # Convert health metrics to model input format
            features = self._convert_health_metrics_to_features(health_metrics)
            logger.info(f"Converted features for prediction: {len(features)} features")
            logger.info(f"Sample features: {dict(list(features.items())[:5])}")
            
            # Prepare feature array in the same order as training
            feature_array = np.array([features[name] for name in self.feature_names]).reshape(1, -1)
            logger.info(f"Feature array shape: {feature_array.shape}")
            logger.info(f"Feature array sample values: {feature_array[0][:5]}")
            
            # Scale features using the same scaler used during training
            scaled_features = self.scaler.transform(feature_array)
            logger.info(f"Scaled features shape: {scaled_features.shape}")
            logger.info(f"Scaled features sample values: {scaled_features[0][:5]}")
            
            # Get prediction probability from calibrated model for better probability estimates
            if self.calibrated_model is not None:
                deterioration_probability = self.calibrated_model.predict_proba(scaled_features)[0, 1]
                logger.info(f"Used calibrated model for prediction")
            else:
                deterioration_probability = self.model.predict_proba(scaled_features)[0, 1]  # Fallback to base model
                logger.info(f"Used base model for prediction")
            
            logger.info(f"Raw deterioration probability: {deterioration_probability}")
            
            # Apply additional adjustment based on time-based deltas if available
            if previous_metrics:
                deltas = self._calculate_feature_deltas(health_metrics, previous_metrics)
                delta_adjustment = self._calculate_delta_adjustment(deltas)
                deterioration_probability = np.clip(deterioration_probability + delta_adjustment, 0, 1)
                logger.info(f"Applied delta adjustment: {delta_adjustment}")
            
            logger.info(f"Final deterioration probability: {deterioration_probability}")
            return float(deterioration_probability)
            
        except Exception as e:
            logger.error(f"Error predicting deterioration score: {e}")
            # Return default moderate risk
            return 0.5
    
    def _sigmoid(self, z: float) -> float:
        """Sigmoid function: σ(z) = 1 / (1 + e^(-z))"""
        try:
            return 1.0 / (1.0 + math.exp(-z))
        except OverflowError:
            # Handle overflow for very negative z values
            return 0.0 if z < 0 else 1.0
    
    def _calculate_feature_deltas(self, current_metrics: Dict[str, Any], previous_metrics: Dict[str, Any]) -> Dict[str, float]:
        """Calculate changes in features over time: Δxⱼ(t)"""
        deltas = {}
        
        # Define which features to track for deltas (dynamic/vital signs)
        # Map to the new dataset column names
        delta_features = {
            'SBP': 'systolic_bp',
            'DBP': 'diastolic_bp', 
            'WeightInKilograms': 'weight',
            'Glucose': 'glucose',
            'HbA1c': 'hba1c',
            'Creatinine': 'creatinine',
            'BMI': 'bmi'
        }
        
        for dataset_feature, metric_key in delta_features.items():
            current_value = float(current_metrics.get(metric_key, 0))
            previous_value = float(previous_metrics.get(metric_key, 0))
            
            # Calculate percentage change to normalize different scales
            if previous_value != 0:
                delta = (current_value - previous_value) / previous_value
            else:
                delta = 0.0
            
            deltas[f'delta_{dataset_feature}'] = delta
        
        return deltas
    
    def _calculate_delta_adjustment(self, deltas: Dict[str, float]) -> float:
        """Calculate adjustment to deterioration probability based on feature deltas"""
        adjustment = 0.0
        
        for delta_name, delta_value in deltas.items():
            if delta_name in self.gamma_coefficients:
                # Scale the adjustment to be smaller since we're adding to probability
                contribution = self.gamma_coefficients[delta_name] * delta_value * 0.1
                adjustment += contribution
        
        # Limit adjustment to reasonable range
        return np.clip(adjustment, -0.3, 0.3)
    
    def _initialize_gamma_coefficients(self):
        """Initialize enhanced gamma coefficients for medically accurate time-based delta adjustments"""
        # These coefficients represent the impact of changes in vital signs on deterioration risk
        # Positive values indicate that increases in the metric increase deterioration risk
        # Enhanced values for more accurate high-risk detection based on medical evidence
        
        self.gamma_coefficients = {
            'delta_SBP': 3.2,              # Rising systolic BP increases risk significantly - enhanced
            'delta_DBP': 2.8,              # Rising diastolic BP increases risk - enhanced importance
            'delta_WeightInKilograms': 1.5, # Rapid weight changes are concerning - increased impact
            'delta_Glucose': 4.0,          # Rising glucose is high risk for diabetics - enhanced
            'delta_Creatinine': 5.0,       # Rising creatinine indicates kidney deterioration - highest impact
            'delta_HbA1c': 4.2,            # Rising HbA1c indicates poor diabetes control - enhanced
            'delta_BMI': 2.0               # Rising BMI indicates weight-related health risks - increased
        }
        
        logger.info(f"Initialized enhanced gamma coefficients for {len(self.gamma_coefficients)} delta features")
     
    def _convert_health_metrics_to_features(self, health_metrics: Dict[str, Any]) -> Dict[str, float]:
        """Convert health metrics to model features matching patients_updated.csv structure"""
        # Map gender to match dataset format
        sex_map = {'male': 'Male', 'female': 'Female', 'M': 'Male', 'F': 'Female'}
        sex_value = sex_map.get(health_metrics.get('gender', '').lower(), 'Female')
        
        # Map age to age category
        age = float(health_metrics.get('age', 50))
        if age < 25:
            age_category = 'Age 18 to 24'
        elif age < 30:
            age_category = 'Age 25 to 29'
        elif age < 35:
            age_category = 'Age 30 to 34'
        elif age < 40:
            age_category = 'Age 35 to 39'
        elif age < 45:
            age_category = 'Age 40 to 44'
        elif age < 50:
            age_category = 'Age 45 to 49'
        elif age < 55:
            age_category = 'Age 50 to 54'
        elif age < 60:
            age_category = 'Age 55 to 59'
        elif age < 65:
            age_category = 'Age 60 to 64'
        elif age < 70:
            age_category = 'Age 65 to 69'
        elif age < 75:
            age_category = 'Age 70 to 74'
        elif age < 80:
            age_category = 'Age 75 to 79'
        else:
            age_category = 'Age 80 or older'
        
        # Create feature dictionary matching dataset structure
        features = {
            'Sex': sex_value,
            'GeneralHealth': health_metrics.get('general_health', 'Good'),
            'AgeCategory': age_category,
            'HeightInMeters': float(health_metrics.get('height', 1.7)),
            'WeightInKilograms': float(health_metrics.get('weight', 70)),
            'BMI': float(health_metrics.get('bmi', 24.0)),
            'SBP': float(health_metrics.get('systolic_bp', 120)),
            'DBP': float(health_metrics.get('diastolic_bp', 80)),
            'Glucose': float(health_metrics.get('glucose', 100)),
            'HbA1c': float(health_metrics.get('hba1c', 5.5)),
            'Creatinine': float(health_metrics.get('creatinine', 1.0)),
            # Default values for other required features
            'HadHeartAttack': 0.0,
            'HadAngina': 0.0,
            'HadStroke': 0.0,
            'HadAsthma': 0.0,
            'HadSkinCancer': 0.0,
            'HadCOPD': 0.0,
            'HadDepressiveDisorder': 0.0,
            'HadKidneyDisease': 0.0,
            'HadArthritis': 0.0,
            'HadDiabetes': 'No',
            'DeafOrHardOfHearing': 0.0,
            'BlindOrVisionDifficulty': 0.0,
            'DifficultyConcentrating': 0.0,
            'DifficultyWalking': 0.0,
            'DifficultyDressingBathing': 0.0,
            'DifficultyErrands': 0.0,
            'SmokerStatus': 'Never smoked',
            'ECigaretteUsage': 'Never used e-cigarettes in my entire life',
            'ChestScan': 0.0,
            'RaceEthnicityCategory': 'White only, Non-Hispanic',
            'AlcoholDrinkers': 0.0,
            'HIVTesting': 0.0,
            'FluVaxLast12': 0.0,
            'PneumoVaxEver': 0.0,
            'TetanusLast10Tdap': 'No, did not receive any tetanus shot in the past 10 years',
            'HighRiskLastYear': 0.0
        }
        
        # Override with any provided health conditions
        for condition in ['HadHeartAttack', 'HadAngina', 'HadStroke', 'HadAsthma', 'HadSkinCancer', 
                         'HadCOPD', 'HadDepressiveDisorder', 'HadKidneyDisease', 'HadArthritis']:
            if condition.lower() in health_metrics:
                features[condition] = float(health_metrics[condition.lower()])
        
        # Handle diabetes specially
        if 'diabetes' in health_metrics:
            features['HadDiabetes'] = 'Yes' if health_metrics['diabetes'] else 'No'
        
        # Ensure all expected features are present with defaults
        for feature_name in self.feature_names:
            if feature_name not in features:
                # Check if this feature should be categorical or numeric
                if feature_name in self.label_encoders:
                    # Categorical feature - use the most common class
                    try:
                        # Get the first class from the encoder as default
                        default_class = self.label_encoders[feature_name].classes_[0]
                        features[feature_name] = default_class
                    except:
                        features[feature_name] = 'Unknown'
                else:
                    # Numeric feature
                    features[feature_name] = 0.0
        
        # Apply label encoding to categorical features using the same encoders from training
        encoded_features = {}
        for feature_name in self.feature_names:
            if feature_name in self.label_encoders:
                # This is a categorical feature that was encoded during training
                try:
                    feature_value = str(features[feature_name]).strip()
                    if not feature_value:  # Handle empty strings
                        feature_value = self.label_encoders[feature_name].classes_[0]
                    encoded_value = self.label_encoders[feature_name].transform([feature_value])[0]
                    encoded_features[feature_name] = float(encoded_value)
                except (ValueError, KeyError):
                    # Handle unseen categories by using the most common class (0)
                    encoded_features[feature_name] = 0.0
            else:
                # This is a numeric feature
                try:
                    feature_value = features[feature_name]
                    if isinstance(feature_value, str):
                        feature_value = feature_value.strip()
                        if not feature_value:  # Handle empty strings
                            feature_value = 0.0
                    encoded_features[feature_name] = float(feature_value)
                except (ValueError, TypeError):
                    # Handle any conversion errors
                    encoded_features[feature_name] = 0.0
        
        return encoded_features
    
    def comprehensive_health_assessment(self, health_metrics: Dict[str, Any], previous_metrics: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Provide comprehensive health assessment using Generalized Health Deterioration Score"""
        try:
            # Get ML-predicted deterioration score using the new formula
            deterioration_score_raw = self.predict_deterioration_score(health_metrics, previous_metrics)
            
            # Create deterioration score object with level and description
            deterioration_score = self._format_deterioration_score(deterioration_score_raw)
            
            # Use deterioration score as risk probability for consistency
            risk_probability = deterioration_score_raw
            
            # Determine risk level and color based on deterioration score
            if deterioration_score_raw < 0.3:
                risk_level = "Low"
                risk_color = "green"
            elif deterioration_score_raw < 0.6:
                risk_level = "Moderate"
                risk_color = "yellow"
            else:
                risk_level = "High"
                risk_color = "red"
            
            # Analyze individual metrics
            metric_analysis = self._analyze_individual_metrics(health_metrics)
            
            # Generate insights
            insights = self._generate_insights(health_metrics, risk_probability)
            
            return {
                'risk_probability': risk_probability,
                'risk_level': risk_level,
                'risk_color': risk_color,
                'metric_analysis': metric_analysis,
                'insights': insights,
                'deterioration_score_90_day': deterioration_score,
                'feature_importance': self.get_feature_importance(),
                'input_metrics': health_metrics
            }
            
        except Exception as e:
            logger.error(f"Error in comprehensive assessment: {e}")
            raise
    
    def _format_deterioration_score(self, score: float) -> Dict[str, Any]:
        """Format deterioration score with calibrated risk levels and realistic thresholds
        
        Score is a probability between 0-1 from the Generalized Health Deterioration Formula
        """
        # Use calibrated thresholds for more accurate risk assessment
        low_threshold = self.risk_thresholds['low']
        moderate_threshold = self.risk_thresholds['moderate']
        
        if score < low_threshold:
            level = "Low"
            color = "green"
            description = f"Low probability ({score:.1%}) of health deterioration. Continue routine monitoring."
        elif score < moderate_threshold:
            level = "Moderate"
            color = "yellow"
            description = f"Moderate probability ({score:.1%}) of health deterioration requiring enhanced monitoring and preventive interventions."
        else:
            level = "High"
            color = "red"
            description = f"High probability ({score:.1%}) of health deterioration requiring immediate clinical attention and comprehensive intervention."
        
        # Ensure score is realistic and bounded
        bounded_score = max(0.0, min(1.0, score))
        
        return {
            'score': round(bounded_score, 3),
            'probability': round(bounded_score, 3),  # Explicitly show this is a probability 0-1
            'level': level,
            'color': color,
            'description': description,
            'percentage': round(bounded_score * 100, 4),
            'formula_type': 'Generalized Health Deterioration Score'
        }
    
    def _analyze_individual_metrics(self, health_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze individual health metrics"""
        analysis = {}
        
        # Blood pressure analysis
        systolic = health_metrics.get('systolic_bp', 120)
        diastolic = health_metrics.get('diastolic_bp', 80)
        
        if systolic < 120 and diastolic < 80:
            bp_status = "normal"
            bp_category = "Optimal"
        elif systolic < 130 and diastolic < 85:
            bp_status = "elevated"
            bp_category = "Normal"
        elif systolic < 140 and diastolic < 90:
            bp_status = "high"
            bp_category = "High Normal"
        else:
            bp_status = "very_high"
            bp_category = "Hypertension"
        
        analysis['blood_pressure'] = {
            'value': f"{systolic}/{diastolic} mmHg",
            'status': bp_status,
            'category': bp_category
        }
        
        # Glucose analysis
        glucose = health_metrics.get('glucose', 100)
        if glucose < 100:
            glucose_status = "normal"
            glucose_category = "Normal"
        elif glucose < 126:
            glucose_status = "elevated"
            glucose_category = "Pre-diabetes"
        else:
            glucose_status = "high"
            glucose_category = "Diabetes"
        
        analysis['glucose'] = {
            'value': f"{glucose} mg/dL",
            'status': glucose_status,
            'category': glucose_category
        }
        
        # HbA1c analysis
        hba1c = health_metrics.get('hba1c', 5.5)
        if hba1c < 5.7:
            hba1c_status = "normal"
            hba1c_category = "Normal"
        elif hba1c < 6.5:
            hba1c_status = "elevated"
            hba1c_category = "Pre-diabetes"
        else:
            hba1c_status = "high"
            hba1c_category = "Diabetes"
        
        analysis['hba1c'] = {
            'value': f"{hba1c}%",
            'status': hba1c_status,
            'category': hba1c_category
        }
        
        # Creatinine analysis
        creatinine = health_metrics.get('creatinine', 1.0)
        if creatinine <= 1.2:
            creat_status = "normal"
            creat_category = "Normal"
        elif creatinine <= 2.0:
            creat_status = "elevated"
            creat_category = "Mild Impairment"
        else:
            creat_status = "high"
            creat_category = "Kidney Dysfunction"
        
        analysis['creatinine'] = {
            'value': f"{creatinine} mg/dL",
            'status': creat_status,
            'category': creat_category
        }
        
        # BMI analysis
        bmi = health_metrics.get('bmi', 24.0)
        if bmi < 18.5:
            bmi_status = "low"
            bmi_category = "Underweight"
        elif bmi < 25:
            bmi_status = "normal"
            bmi_category = "Normal"
        elif bmi < 30:
            bmi_status = "elevated"
            bmi_category = "Overweight"
        else:
            bmi_status = "high"
            bmi_category = "Obese"
        
        analysis['bmi'] = {
            'value': f"{bmi} kg/m²",
            'status': bmi_status,
            'category': bmi_category
        }
        
        return analysis
    
    def _generate_insights(self, health_metrics: Dict[str, Any], risk_probability: float) -> List[str]:
        """Generate health insights based on comprehensive health metrics"""
        insights = []
        
        # Overall risk assessment
        if risk_probability > 0.7:
            insights.append("Your health metrics indicate a high risk profile. Consider immediate consultation with a healthcare provider.")
        elif risk_probability > 0.4:
            insights.append("Some of your health metrics are concerning. Regular monitoring and lifestyle changes are recommended.")
        else:
            insights.append("Your overall health metrics look good. Continue maintaining healthy habits.")
        
        # Blood pressure insights
        systolic = health_metrics.get('systolic_bp', 120)
        diastolic = health_metrics.get('diastolic_bp', 80)
        if systolic > 140 or diastolic > 90:
            insights.append("Your blood pressure is elevated. Consider reducing sodium intake, increasing physical activity, and managing stress.")
        elif systolic > 130 or diastolic > 85:
            insights.append("Your blood pressure is in the high-normal range. Monitor regularly and maintain a healthy lifestyle.")
        
        # Glucose and diabetes insights
        glucose = health_metrics.get('glucose', 100)
        hba1c = health_metrics.get('hba1c', 5.5)
        if glucose > 126 or hba1c >= 6.5:
            insights.append("Your blood glucose levels suggest diabetes. Please consult with a healthcare provider for proper management and consider dietary modifications.")
        elif glucose > 100 or hba1c >= 5.7:
            insights.append("Your glucose levels indicate pre-diabetes. Focus on a balanced diet, regular exercise, and weight management.")
        
        # Kidney function insights
        creatinine = health_metrics.get('creatinine', 1.0)
        if creatinine > 1.5:
            insights.append("Your creatinine levels suggest possible kidney dysfunction. Consult a healthcare provider and stay well-hydrated.")
        elif creatinine > 1.2:
            insights.append("Your creatinine levels are slightly elevated. Monitor kidney function and maintain adequate hydration.")
        
        # BMI and weight insights
        bmi = health_metrics.get('bmi', 24.0)
        if bmi >= 30:
            insights.append("Your BMI indicates obesity. Consider a structured weight loss program with diet and exercise modifications.")
        elif bmi >= 25:
            insights.append("Your BMI indicates overweight status. Focus on portion control and increased physical activity.")
        elif bmi < 18.5:
            insights.append("Your BMI indicates underweight status. Consider consulting a nutritionist for healthy weight gain strategies.")
        
        # Age-related insights
        age = health_metrics.get('age', 50)
        if age >= 65:
            insights.append("Given your age, regular health screenings and preventive care are especially important.")
        
        return insights
    

    def get_feature_importance(self) -> Optional[Dict[str, float]]:
        """Get feature importance from the trained model"""
        if not self.is_fitted or self.model is None:
            return None
        
        try:
            importance_dict = dict(zip(self.feature_names, self.model.feature_importances_))
            return importance_dict
        except Exception as e:
            logger.error(f"Error getting feature importance: {e}")
            return None
    
    def save(self, filepath: str):
        """Save the trained model"""
        try:
            model_data = {
                'model': self.model,
                'calibrated_model': self.calibrated_model,
                'scaler': self.scaler,
                'label_encoders': self.label_encoders,
                'feature_names': self.feature_names,
                'is_fitted': self.is_fitted,
                'beta_coefficients': self.beta_coefficients,
                'gamma_coefficients': self.gamma_coefficients,
                'beta_0': self.beta_0
            }
            
            with open(filepath, 'wb') as f:
                pickle.dump(model_data, f)
            
            logger.info(f"Model saved to {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving model: {e}")
            raise
    
    def load(self, filepath: str):
        """Load a trained model"""
        try:
            with open(filepath, 'rb') as f:
                model_data = pickle.load(f)
            
            self.model = model_data['model']
            self.calibrated_model = model_data.get('calibrated_model', None)
            self.scaler = model_data['scaler']
            self.label_encoders = model_data.get('label_encoders', {})
            self.feature_names = model_data['feature_names']
            self.is_fitted = model_data['is_fitted']
            self.beta_coefficients = model_data.get('beta_coefficients', {})
            self.gamma_coefficients = model_data.get('gamma_coefficients', {})
            self.beta_0 = model_data.get('beta_0', 0.0)
            
            logger.info(f"Model loaded from {filepath}")
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            raise
    
    @classmethod
    def load_model(cls, filepath: str):
        """Load a trained model (class method)"""
        instance = cls()
        instance.load(filepath)
        return instance
    
    def _validate_probability_calibration(self, y_true, y_prob):
        """Validate that probability predictions are well-calibrated"""
        from sklearn.calibration import calibration_curve
        
        # Calculate calibration curve
        fraction_of_positives, mean_predicted_value = calibration_curve(
            y_true, y_prob, n_bins=10
        )
        
        # Calculate Brier score (lower is better)
        brier_score = np.mean((y_prob - y_true) ** 2)
        
        logger.info(f"Brier Score (calibration quality): {brier_score:.4f}")
        logger.info(f"Perfect calibration would have Brier Score close to 0.0")
        
        # Check if probabilities are well-distributed
        prob_bins = np.histogram(y_prob, bins=10, range=(0, 1))[0]
        logger.info(f"Probability distribution across bins: {prob_bins}")


def create_and_save_model() -> RiskPredictionModel:
    """Create and train a new model, then save it"""
    logger.info("Creating and training risk prediction model...")
    
    model = RiskPredictionModel()
    metrics = model.train(use_real_data=True)
    
    # Save the model
    model_path = os.path.join(os.path.dirname(__file__), 'trained_model.pkl')
    model.save(model_path)
    
    logger.info(f"Model saved to: {model_path}")
    logger.info(f"Performance metrics: {metrics}")
    
    return model


if __name__ == "__main__":
    create_and_save_model()