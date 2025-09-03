import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class HealthDeteriorationPredictor:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_columns = None
        
    def create_deterioration_target(self, df):
        """Create synthetic deterioration target based on risk factors"""
        # Create a synthetic target variable for 90-day deterioration
        # Higher risk scores and multiple conditions increase deterioration probability
        
        deterioration_prob = (
            0.4 * df['RiskScore'] +
            0.15 * df['HadHeartAttack'] +
            0.15 * df['HadStroke'] +
            0.1 * df['HadCOPD'] +
            0.1 * df['HadKidneyDisease'] +
            0.05 * (df['BMI'] > 35).astype(int) +
            0.05 * (df['SBP'] > 140).astype(int) +
            0.03 * (df['Glucose'] > 126).astype(int) +
            0.02 * (df['HbA1c'] > 7.0).astype(int) +
            0.02 * (df['Creatinine'] > 1.2).astype(int)
        )
        
        # Add some randomness to make it more realistic
        np.random.seed(42)
        random_factor = np.random.normal(0, 0.1, len(df))
        deterioration_prob += random_factor
        
        # Convert to binary classification (threshold at 0.3)
        deterioration_90_days = (deterioration_prob > 0.3).astype(int)
        
        return deterioration_90_days
    
    def prepare_features(self, df):
        """Prepare features for machine learning"""
        # Select relevant features for prediction
        feature_cols = [
            'BMI', 'SBP', 'DBP', 'Glucose', 'HbA1c', 'Creatinine', 'RiskScore',
            'HadHeartAttack', 'HadAngina', 'HadStroke', 'HadAsthma', 'HadSkinCancer',
            'HadCOPD', 'HadDepressiveDisorder', 'HadKidneyDisease', 'HadArthritis',
            'HadDiabetes', 'HighRiskLastYear', 'Sex', 'GeneralHealth', 'AgeCategory',
            'SmokerStatus', 'AlcoholDrinkers'
        ]
        
        # Create a copy of the dataframe with selected features
        df_features = df[feature_cols].copy()
        
        # Handle categorical variables
        categorical_cols = ['Sex', 'GeneralHealth', 'AgeCategory', 'SmokerStatus']
        
        for col in categorical_cols:
            if col in df_features.columns:
                if col not in self.label_encoders:
                    self.label_encoders[col] = LabelEncoder()
                    df_features[col] = self.label_encoders[col].fit_transform(df_features[col].astype(str))
                else:
                    df_features[col] = self.label_encoders[col].transform(df_features[col].astype(str))
        
        # Handle binary variables (convert Yes/No to 1/0)
        binary_cols = ['HadDiabetes']
        for col in binary_cols:
            if col in df_features.columns:
                df_features[col] = df_features[col].apply(
                    lambda x: 1 if str(x).lower() in ['yes', '1', 'true'] else 0
                )
        
        return df_features
    
    def train_model(self, df):
        """Train the deterioration prediction model"""
        print("Preparing data for training...")
        
        # Create target variable
        y = self.create_deterioration_target(df)
        print(f"Deterioration cases: {y.sum()} out of {len(y)} ({y.mean():.2%})")
        
        # Prepare features
        X = self.prepare_features(df)
        self.feature_columns = X.columns.tolist()
        
        print(f"Features used: {len(self.feature_columns)}")
        print(f"Feature names: {self.feature_columns}")
        
        # Split the data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Try different models
        models = {
            'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced'),
            'Gradient Boosting': GradientBoostingClassifier(n_estimators=100, random_state=42),
            'Logistic Regression': LogisticRegression(random_state=42, class_weight='balanced', max_iter=1000)
        }
        
        best_score = 0
        best_model_name = None
        
        print("\nTraining and evaluating models...")
        for name, model in models.items():
            if name == 'Logistic Regression':
                model.fit(X_train_scaled, y_train)
                y_pred = model.predict(X_test_scaled)
                y_pred_proba = model.predict_proba(X_test_scaled)[:, 1]
            else:
                model.fit(X_train, y_train)
                y_pred = model.predict(X_test)
                y_pred_proba = model.predict_proba(X_test)[:, 1]
            
            # Calculate metrics
            auc_score = roc_auc_score(y_test, y_pred_proba)
            
            print(f"\n{name}:")
            print(f"AUC Score: {auc_score:.4f}")
            print("Classification Report:")
            print(classification_report(y_test, y_pred))
            
            if auc_score > best_score:
                best_score = auc_score
                best_model_name = name
                if name == 'Logistic Regression':
                    self.model = model
                    self.X_test = X_test_scaled
                else:
                    self.model = model
                    self.X_test = X_test
                self.y_test = y_test
        
        print(f"\nBest model: {best_model_name} with AUC: {best_score:.4f}")
        
        # Feature importance (for tree-based models)
        if hasattr(self.model, 'feature_importances_'):
            feature_importance = pd.DataFrame({
                'feature': self.feature_columns,
                'importance': self.model.feature_importances_
            }).sort_values('importance', ascending=False)
            
            print("\nTop 10 Most Important Features:")
            print(feature_importance.head(10))
            
            # Plot feature importance
            plt.figure(figsize=(10, 8))
            sns.barplot(data=feature_importance.head(15), x='importance', y='feature')
            plt.title('Feature Importance for Health Deterioration Prediction')
            plt.xlabel('Importance')
            plt.tight_layout()
            plt.savefig('feature_importance.png', dpi=300, bbox_inches='tight')
            plt.show()
        
        return self.model
    
    def predict_deterioration(self, patient_data):
        """Predict deterioration probability for new patients"""
        if self.model is None:
            raise ValueError("Model not trained yet. Call train_model() first.")
        
        # Prepare features
        X = self.prepare_features(patient_data)
        
        # Scale if using logistic regression
        if isinstance(self.model, LogisticRegression):
            X = self.scaler.transform(X)
        
        # Predict
        probabilities = self.model.predict_proba(X)[:, 1]
        predictions = self.model.predict(X)
        
        return predictions, probabilities
    
    def save_model(self, filepath='deterioration_model.pkl'):
        """Save the trained model"""
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'label_encoders': self.label_encoders,
            'feature_columns': self.feature_columns
        }
        joblib.dump(model_data, filepath)
        print(f"Model saved to {filepath}")
    
    def load_model(self, filepath='deterioration_model.pkl'):
        """Load a trained model"""
        model_data = joblib.load(filepath)
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.label_encoders = model_data['label_encoders']
        self.feature_columns = model_data['feature_columns']
        print(f"Model loaded from {filepath}")

def main():
    """Main function to train the deterioration prediction model"""
    print("Health Deterioration Prediction Model Training")
    print("=" * 50)
    
    # Load the updated dataset
    print("Loading updated dataset...")
    df = pd.read_csv('dataset_updated.csv')
    print(f"Dataset shape: {df.shape}")
    
    # Initialize and train the model
    predictor = HealthDeteriorationPredictor()
    model = predictor.train_model(df)
    
    # Save the model
    predictor.save_model('health_deterioration_model.pkl')
    
    # Example prediction on first 5 patients
    print("\nExample predictions on first 5 patients:")
    sample_data = df.head(5)
    predictions, probabilities = predictor.predict_deterioration(sample_data)
    
    results_df = pd.DataFrame({
        'PatientID': sample_data['PatientID'].values,
        'RiskScore': sample_data['RiskScore'].values,
        'Deterioration_Prediction': predictions,
        'Deterioration_Probability': probabilities
    })
    
    print(results_df)
    
    print("\nModel training completed successfully!")
    print("Files created:")
    print("- health_deterioration_model.pkl (trained model)")
    print("- feature_importance.png (feature importance plot)")
    
    return predictor

if __name__ == "__main__":
    predictor = main()