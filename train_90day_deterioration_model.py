import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import warnings
warnings.filterwarnings('ignore')

class HealthDeteriorationPredictor:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_names = []
        self.model_type = None
        
    def create_deterioration_target(self, df):
        """
        Create synthetic 90-day deterioration target based on risk factors
        Higher risk scores and multiple conditions increase deterioration probability
        """
        print("Creating 90-day deterioration target...")
        
        # Base deterioration probability from risk score
        deterioration_prob = df['RiskScore'].copy()
        
        # Additional risk factors that increase deterioration probability
        risk_multipliers = {
            'HadHeartAttack': 0.15,
            'HadStroke': 0.15, 
            'HadCOPD': 0.12,
            'HadKidneyDisease': 0.12,
            'HadDiabetes': 0.10,
            'HadAngina': 0.08
        }
        
        # Convert Yes/No to 1/0 for diabetes
        diabetes_binary = df['HadDiabetes'].apply(lambda x: 1 if str(x).lower() == 'yes' else 0)
        
        # Add risk from multiple conditions
        for condition, weight in risk_multipliers.items():
            if condition == 'HadDiabetes':
                deterioration_prob += diabetes_binary * weight
            else:
                deterioration_prob += df[condition] * weight
        
        # Age factor - older patients have higher deterioration risk
        age_mapping = {
            "Age 18 to 24": 0.01, "Age 25 to 29": 0.01, "Age 30 to 34": 0.02,
            "Age 35 to 39": 0.02, "Age 40 to 44": 0.03, "Age 45 to 49": 0.04,
            "Age 50 to 54": 0.05, "Age 55 to 59": 0.07, "Age 60 to 64": 0.09,
            "Age 65 to 69": 0.12, "Age 70 to 74": 0.15, "Age 75 to 79": 0.18,
            "Age 80 or older": 0.22
        }
        
        age_risk = df['AgeCategory'].map(age_mapping).fillna(0.05)
        deterioration_prob += age_risk
        
        # Health status factor
        health_risk = df['GeneralHealth'].apply(
            lambda x: 0.15 if str(x).lower() == 'poor' else 
                     0.10 if str(x).lower() == 'fair' else 
                     0.05 if str(x).lower() == 'good' else 0.02
        )
        deterioration_prob += health_risk
        
        # BMI factor - very high or very low BMI increases risk
        bmi_risk = df['BMI'].apply(
            lambda x: 0.08 if x > 35 else 
                     0.05 if x > 30 else 
                     0.06 if x < 18.5 else 0.02
        )
        deterioration_prob += bmi_risk
        
        # Smoking factor
        smoking_risk = df['SmokerStatus'].apply(
            lambda x: 0.08 if 'current smoker' in str(x).lower() else 
                     0.04 if 'former smoker' in str(x).lower() else 0.01
        )
        deterioration_prob += smoking_risk
        
        # Cap probability at 0.85 to maintain realism
        deterioration_prob = np.clip(deterioration_prob, 0, 0.85)
        
        # Generate binary target based on probability
        np.random.seed(42)  # For reproducibility
        deterioration_90day = np.random.binomial(1, deterioration_prob)
        
        print(f"Deterioration rate: {deterioration_90day.mean():.3f} ({deterioration_90day.sum()} out of {len(deterioration_90day)} patients)")
        
        return deterioration_90day
    
    def prepare_features(self, df):
        """
        Prepare features for machine learning
        """
        print("Preparing features for machine learning...")
        
        # Create a copy to avoid modifying original data
        df_features = df.copy()
        
        # Convert categorical variables
        categorical_columns = ['State', 'Sex', 'GeneralHealth', 'AgeCategory', 
                             'SmokerStatus', 'ECigaretteUsage', 'RaceEthnicityCategory',
                             'TetanusLast10Tdap']
        
        for col in categorical_columns:
            if col in df_features.columns:
                if col not in self.label_encoders:
                    self.label_encoders[col] = LabelEncoder()
                    df_features[col] = self.label_encoders[col].fit_transform(df_features[col].astype(str))
                else:
                    df_features[col] = self.label_encoders[col].transform(df_features[col].astype(str))
        
        # Convert Yes/No columns to binary
        yes_no_columns = ['HadDiabetes']
        for col in yes_no_columns:
            if col in df_features.columns:
                df_features[col] = df_features[col].apply(lambda x: 1 if str(x).lower() == 'yes' else 0)
        
        # Select relevant features for prediction
        feature_columns = [
            # Demographics
            'Sex', 'AgeCategory', 'RaceEthnicityCategory',
            # Physical measurements
            'HeightInMeters', 'WeightInKilograms', 'BMI',
            # Health conditions
            'HadHeartAttack', 'HadAngina', 'HadStroke', 'HadAsthma', 'HadSkinCancer',
            'HadCOPD', 'HadDepressiveDisorder', 'HadKidneyDisease', 'HadArthritis', 'HadDiabetes',
            # Functional limitations
            'DeafOrHardOfHearing', 'BlindOrVisionDifficulty', 'DifficultyConcentrating',
            'DifficultyWalking', 'DifficultyDressingBathing', 'DifficultyErrands',
            # Lifestyle factors
            'SmokerStatus', 'AlcoholDrinkers', 'GeneralHealth',
            # Healthcare utilization
            'ChestScan', 'HIVTesting', 'FluVaxLast12', 'PneumoVaxEver', 'HighRiskLastYear',
            # Calculated health metrics
            'SBP', 'DBP', 'Glucose', 'HbA1c', 'Creatinine', 'RiskScore'
        ]
        
        # Filter to only include columns that exist in the dataframe
        available_features = [col for col in feature_columns if col in df_features.columns]
        
        print(f"Using {len(available_features)} features for prediction")
        self.feature_names = available_features
        
        return df_features[available_features]
    
    def train_model(self, X, y):
        """
        Train multiple models and select the best one
        """
        print("Training deterioration prediction models...")
        
        # Split the data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Define models to try
        models = {
            'RandomForest': RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
            'GradientBoosting': GradientBoostingClassifier(n_estimators=100, random_state=42),
            'LogisticRegression': LogisticRegression(random_state=42, max_iter=1000)
        }
        
        best_score = 0
        best_model_name = None
        
        # Train and evaluate each model
        for name, model in models.items():
            print(f"\nTraining {name}...")
            
            if name == 'LogisticRegression':
                model.fit(X_train_scaled, y_train)
                y_pred = model.predict(X_test_scaled)
                y_pred_proba = model.predict_proba(X_test_scaled)[:, 1]
            else:
                model.fit(X_train, y_train)
                y_pred = model.predict(X_test)
                y_pred_proba = model.predict_proba(X_test)[:, 1]
            
            # Calculate AUC score
            auc_score = roc_auc_score(y_test, y_pred_proba)
            print(f"{name} AUC Score: {auc_score:.4f}")
            
            # Print classification report
            print(f"\n{name} Classification Report:")
            print(classification_report(y_test, y_pred))
            
            # Select best model based on AUC score
            if auc_score > best_score:
                best_score = auc_score
                best_model_name = name
                self.model = model
                self.model_type = name
        
        print(f"\nBest model: {best_model_name} with AUC score: {best_score:.4f}")
        
        # Feature importance for tree-based models
        if hasattr(self.model, 'feature_importances_'):
            self.plot_feature_importance()
        
        return X_test, y_test
    
    def plot_feature_importance(self):
        """
        Plot feature importance for tree-based models
        """
        if hasattr(self.model, 'feature_importances_'):
            importance_df = pd.DataFrame({
                'feature': self.feature_names,
                'importance': self.model.feature_importances_
            }).sort_values('importance', ascending=False)
            
            plt.figure(figsize=(12, 8))
            sns.barplot(data=importance_df.head(20), x='importance', y='feature')
            plt.title('Top 20 Feature Importance for 90-Day Deterioration Prediction')
            plt.xlabel('Importance')
            plt.tight_layout()
            plt.savefig('deterioration_feature_importance.png', dpi=300, bbox_inches='tight')
            plt.close()
            
            print("\nTop 10 Most Important Features:")
            for i, (_, row) in enumerate(importance_df.head(10).iterrows()):
                print(f"{i+1:2d}. {row['feature']:<25} {row['importance']:.4f}")
    
    def predict_deterioration(self, X):
        """
        Predict 90-day deterioration for new data
        """
        if self.model is None:
            raise ValueError("Model not trained yet. Call train_model first.")
        
        if self.model_type == 'LogisticRegression':
            X_scaled = self.scaler.transform(X)
            return self.model.predict_proba(X_scaled)[:, 1]
        else:
            return self.model.predict_proba(X)[:, 1]
    
    def save_model(self, filepath):
        """
        Save the trained model and preprocessing objects
        """
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'label_encoders': self.label_encoders,
            'feature_names': self.feature_names,
            'model_type': self.model_type
        }
        joblib.dump(model_data, filepath)
        print(f"Model saved to {filepath}")
    
    def load_model(self, filepath):
        """
        Load a trained model and preprocessing objects
        """
        model_data = joblib.load(filepath)
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.label_encoders = model_data['label_encoders']
        self.feature_names = model_data['feature_names']
        self.model_type = model_data['model_type']
        print(f"Model loaded from {filepath}")

def main():
    """Main function to train the 90-day deterioration prediction model"""
    print("90-Day Health Deterioration Prediction Model")
    print("=" * 50)
    
    # Load the updated dataset with health metrics
    input_file = "patients_updated.csv"
    
    try:
        print(f"Loading dataset from {input_file}...")
        df = pd.read_csv(input_file)
        print(f"Dataset loaded with shape: {df.shape}")
        
        # Initialize predictor
        predictor = HealthDeteriorationPredictor()
        
        # Create deterioration target
        y = predictor.create_deterioration_target(df)
        
        # Prepare features
        X = predictor.prepare_features(df)
        print(f"Feature matrix shape: {X.shape}")
        
        # Train model
        X_test, y_test = predictor.train_model(X, y)
        
        # Save the trained model
        model_filepath = "deterioration_90day_model.pkl"
        predictor.save_model(model_filepath)
        
        # Example predictions on test set
        print("\nExample predictions on test set:")
        test_predictions = predictor.predict_deterioration(X_test)
        
        # Show some example predictions
        example_df = pd.DataFrame({
            'Actual': y_test[:10],
            'Predicted_Probability': test_predictions[:10],
            'Predicted_Class': (test_predictions[:10] > 0.5).astype(int)
        })
        print(example_df)
        
        print("\n" + "=" * 50)
        print("90-day deterioration prediction model training completed!")
        print(f"Model saved as: {model_filepath}")
        print(f"Feature importance plot saved as: deterioration_feature_importance.png")
        
        return predictor
        
    except FileNotFoundError:
        print(f"Error: {input_file} not found. Please run the health metrics calculation first.")
        return None
    except Exception as e:
        print(f"Error training model: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    result = main()
    if result is not None:
        print("\nModel training completed successfully!")
    else:
        print("\nModel training failed.")