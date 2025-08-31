#!/usr/bin/env python3
"""
Model Evaluation Script for AI-Driven Risk Prediction Engine

This script evaluates the performance of the risk prediction model using various metrics
including AUROC, AUPRC, calibration curves, and confusion matrix.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import (
    roc_auc_score, average_precision_score, roc_curve, precision_recall_curve,
    confusion_matrix, classification_report, calibration_curve, brier_score_loss
)
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.calibration import CalibratedClassifierCV
import pickle
import os
import sys
from datetime import datetime

# Add backend directory to path to import model
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from model import RiskPredictionModel


class ModelEvaluator:
    """Comprehensive model evaluation class."""
    
    def __init__(self, model_path=None):
        self.model = RiskPredictionModel()
        self.model_path = model_path or os.path.join('backend', 'model.pkl')
        self.results = {}
        
    def load_model(self):
        """Load the trained model."""
        if os.path.exists(self.model_path):
            self.model.load(self.model_path)
            print(f"Model loaded from {self.model_path}")
        else:
            print(f"Model file not found at {self.model_path}")
            print("Training a new model for evaluation...")
            self.model.train()
            
    def generate_test_data(self, n_samples=500):
        """Generate test data for evaluation."""
        print(f"Generating {n_samples} test samples...")
        X, y, risk_scores = self.model.generate_synthetic_data(n_samples)
        return X, y, risk_scores
    
    def evaluate_performance(self, X_test, y_test, save_plots=True):
        """Comprehensive performance evaluation."""
        print("\n" + "="*50)
        print("COMPREHENSIVE MODEL EVALUATION")
        print("="*50)
        
        # Scale features
        X_test_scaled = self.model.scaler.transform(X_test)
        
        # Get predictions
        y_pred_proba = self.model.model.predict_proba(X_test_scaled)[:, 1]
        y_pred = (y_pred_proba > 0.5).astype(int)
        
        # Store results
        self.results = {
            'y_true': y_test,
            'y_pred': y_pred,
            'y_pred_proba': y_pred_proba
        }
        
        # 1. AUROC and AUPRC
        auroc = roc_auc_score(y_test, y_pred_proba)
        auprc = average_precision_score(y_test, y_pred_proba)
        
        print(f"\n1. DISCRIMINATION METRICS:")
        print(f"   AUROC (Area Under ROC Curve): {auroc:.4f}")
        print(f"   AUPRC (Area Under PR Curve):  {auprc:.4f}")
        
        # 2. Calibration metrics
        brier_score = brier_score_loss(y_test, y_pred_proba)
        print(f"\n2. CALIBRATION METRICS:")
        print(f"   Brier Score: {brier_score:.4f} (lower is better)")
        
        # 3. Classification metrics
        cm = confusion_matrix(y_test, y_pred)
        tn, fp, fn, tp = cm.ravel()
        
        sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0
        specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
        ppv = tp / (tp + fp) if (tp + fp) > 0 else 0
        npv = tn / (tn + fn) if (tn + fn) > 0 else 0
        
        print(f"\n3. CLASSIFICATION METRICS:")
        print(f"   Sensitivity (Recall): {sensitivity:.4f}")
        print(f"   Specificity:          {specificity:.4f}")
        print(f"   PPV (Precision):      {ppv:.4f}")
        print(f"   NPV:                  {npv:.4f}")
        
        # 4. Detailed classification report
        print(f"\n4. DETAILED CLASSIFICATION REPORT:")
        print(classification_report(y_test, y_pred, target_names=['Low Risk', 'High Risk']))
        
        # 5. Feature importance
        feature_importance = self.model.get_feature_importance()
        if feature_importance:
            print(f"\n5. FEATURE IMPORTANCE:")
            sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
            for feature, importance in sorted_features:
                print(f"   {feature:<25}: {importance:.4f}")
        
        # 6. Risk distribution analysis
        print(f"\n6. RISK DISTRIBUTION ANALYSIS:")
        high_risk_threshold = 0.7
        medium_risk_threshold = 0.4
        
        high_risk_count = np.sum(y_pred_proba > high_risk_threshold)
        medium_risk_count = np.sum((y_pred_proba > medium_risk_threshold) & (y_pred_proba <= high_risk_threshold))
        low_risk_count = np.sum(y_pred_proba <= medium_risk_threshold)
        
        print(f"   High Risk (>70%):     {high_risk_count:4d} ({high_risk_count/len(y_pred_proba)*100:.1f}%)")
        print(f"   Medium Risk (40-70%): {medium_risk_count:4d} ({medium_risk_count/len(y_pred_proba)*100:.1f}%)")
        print(f"   Low Risk (≤40%):      {low_risk_count:4d} ({low_risk_count/len(y_pred_proba)*100:.1f}%)")
        
        # Save plots if requested
        if save_plots:
            self.create_evaluation_plots()
        
        # Store metrics for return
        metrics = {
            'auroc': auroc,
            'auprc': auprc,
            'brier_score': brier_score,
            'sensitivity': sensitivity,
            'specificity': specificity,
            'ppv': ppv,
            'npv': npv,
            'confusion_matrix': cm,
            'feature_importance': feature_importance
        }
        
        return metrics
    
    def create_evaluation_plots(self):
        """Create comprehensive evaluation plots."""
        print("\nCreating evaluation plots...")
        
        # Set up the plotting style
        plt.style.use('default')
        sns.set_palette("husl")
        
        # Create a figure with subplots
        fig = plt.figure(figsize=(20, 15))
        
        # 1. ROC Curve
        ax1 = plt.subplot(2, 3, 1)
        fpr, tpr, _ = roc_curve(self.results['y_true'], self.results['y_pred_proba'])
        auroc = roc_auc_score(self.results['y_true'], self.results['y_pred_proba'])
        
        plt.plot(fpr, tpr, linewidth=2, label=f'ROC Curve (AUC = {auroc:.3f})')
        plt.plot([0, 1], [0, 1], 'k--', linewidth=1, label='Random Classifier')
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title('ROC Curve')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # 2. Precision-Recall Curve
        ax2 = plt.subplot(2, 3, 2)
        precision, recall, _ = precision_recall_curve(self.results['y_true'], self.results['y_pred_proba'])
        auprc = average_precision_score(self.results['y_true'], self.results['y_pred_proba'])
        
        plt.plot(recall, precision, linewidth=2, label=f'PR Curve (AUC = {auprc:.3f})')
        plt.xlabel('Recall')
        plt.ylabel('Precision')
        plt.title('Precision-Recall Curve')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # 3. Calibration Plot
        ax3 = plt.subplot(2, 3, 3)
        fraction_of_positives, mean_predicted_value = calibration_curve(
            self.results['y_true'], self.results['y_pred_proba'], n_bins=10
        )
        
        plt.plot(mean_predicted_value, fraction_of_positives, "s-", linewidth=2, label='Model')
        plt.plot([0, 1], [0, 1], "k:", linewidth=2, label='Perfectly Calibrated')
        plt.xlabel('Mean Predicted Probability')
        plt.ylabel('Fraction of Positives')
        plt.title('Calibration Plot')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # 4. Confusion Matrix
        ax4 = plt.subplot(2, 3, 4)
        cm = confusion_matrix(self.results['y_true'], self.results['y_pred'])
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                   xticklabels=['Low Risk', 'High Risk'],
                   yticklabels=['Low Risk', 'High Risk'])
        plt.title('Confusion Matrix')
        plt.ylabel('True Label')
        plt.xlabel('Predicted Label')
        
        # 5. Risk Score Distribution
        ax5 = plt.subplot(2, 3, 5)
        plt.hist(self.results['y_pred_proba'][self.results['y_true'] == 0], 
                bins=30, alpha=0.7, label='Low Risk (True)', color='green')
        plt.hist(self.results['y_pred_proba'][self.results['y_true'] == 1], 
                bins=30, alpha=0.7, label='High Risk (True)', color='red')
        plt.axvline(x=0.4, color='orange', linestyle='--', label='Medium Risk Threshold')
        plt.axvline(x=0.7, color='red', linestyle='--', label='High Risk Threshold')
        plt.xlabel('Predicted Risk Score')
        plt.ylabel('Frequency')
        plt.title('Risk Score Distribution')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # 6. Feature Importance
        ax6 = plt.subplot(2, 3, 6)
        feature_importance = self.model.get_feature_importance()
        if feature_importance:
            features = list(feature_importance.keys())
            importances = list(feature_importance.values())
            
            # Sort by importance
            sorted_idx = np.argsort(importances)
            features = [features[i] for i in sorted_idx]
            importances = [importances[i] for i in sorted_idx]
            
            plt.barh(range(len(features)), importances)
            plt.yticks(range(len(features)), features)
            plt.xlabel('Feature Importance')
            plt.title('Feature Importance')
            plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # Save the plot
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        plot_filename = f'model_evaluation_{timestamp}.png'
        plt.savefig(plot_filename, dpi=300, bbox_inches='tight')
        print(f"Evaluation plots saved as: {plot_filename}")
        
        # Show the plot
        plt.show()
    
    def cross_validation_analysis(self, X, y, cv_folds=5):
        """Perform cross-validation analysis."""
        print(f"\n7. CROSS-VALIDATION ANALYSIS ({cv_folds}-fold):")
        
        # Prepare the model for cross-validation
        cv_model = self.model.model
        scaler = self.model.scaler
        
        # Scale the features
        X_scaled = scaler.fit_transform(X)
        
        # Perform cross-validation
        cv = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)
        
        # ROC AUC scores
        roc_scores = cross_val_score(cv_model, X_scaled, y, cv=cv, scoring='roc_auc')
        
        # Precision-Recall AUC scores
        pr_scores = cross_val_score(cv_model, X_scaled, y, cv=cv, scoring='average_precision')
        
        print(f"   ROC AUC: {roc_scores.mean():.4f} ± {roc_scores.std():.4f}")
        print(f"   PR AUC:  {pr_scores.mean():.4f} ± {pr_scores.std():.4f}")
        print(f"   Individual ROC AUC scores: {[f'{score:.4f}' for score in roc_scores]}")
        print(f"   Individual PR AUC scores:  {[f'{score:.4f}' for score in pr_scores]}")
        
        return {
            'roc_scores': roc_scores,
            'pr_scores': pr_scores,
            'roc_mean': roc_scores.mean(),
            'roc_std': roc_scores.std(),
            'pr_mean': pr_scores.mean(),
            'pr_std': pr_scores.std()
        }
    
    def generate_evaluation_report(self, metrics, cv_results=None):
        """Generate a comprehensive evaluation report."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        report = f"""
# AI-Driven Risk Prediction Engine - Model Evaluation Report

Generated: {timestamp}
Model: Random Forest Classifier
Evaluation Dataset: Synthetic patient data

## Performance Summary

### Discrimination Metrics
- **AUROC**: {metrics['auroc']:.4f}
- **AUPRC**: {metrics['auprc']:.4f}

### Calibration Metrics
- **Brier Score**: {metrics['brier_score']:.4f}

### Classification Performance
- **Sensitivity (Recall)**: {metrics['sensitivity']:.4f}
- **Specificity**: {metrics['specificity']:.4f}
- **Positive Predictive Value**: {metrics['ppv']:.4f}
- **Negative Predictive Value**: {metrics['npv']:.4f}

### Confusion Matrix
```
{metrics['confusion_matrix']}
```

### Feature Importance
"""
        
        if metrics['feature_importance']:
            sorted_features = sorted(metrics['feature_importance'].items(), key=lambda x: x[1], reverse=True)
            for feature, importance in sorted_features:
                report += f"- {feature}: {importance:.4f}\n"
        
        if cv_results:
            report += f"""

### Cross-Validation Results
- **ROC AUC**: {cv_results['roc_mean']:.4f} ± {cv_results['roc_std']:.4f}
- **PR AUC**: {cv_results['pr_mean']:.4f} ± {cv_results['pr_std']:.4f}
"""
        
        report += f"""

## Interpretation

### Model Performance
- AUROC of {metrics['auroc']:.3f} indicates {'excellent' if metrics['auroc'] > 0.9 else 'good' if metrics['auroc'] > 0.8 else 'fair' if metrics['auroc'] > 0.7 else 'poor'} discrimination ability
- AUPRC of {metrics['auprc']:.3f} shows {'excellent' if metrics['auprc'] > 0.9 else 'good' if metrics['auprc'] > 0.8 else 'fair' if metrics['auprc'] > 0.7 else 'poor'} precision-recall performance
- Brier score of {metrics['brier_score']:.3f} indicates {'excellent' if metrics['brier_score'] < 0.1 else 'good' if metrics['brier_score'] < 0.2 else 'fair' if metrics['brier_score'] < 0.25 else 'poor'} calibration

### Clinical Relevance
- Sensitivity of {metrics['sensitivity']:.3f} means the model correctly identifies {metrics['sensitivity']*100:.1f}% of high-risk patients
- Specificity of {metrics['specificity']:.3f} means the model correctly identifies {metrics['specificity']*100:.1f}% of low-risk patients
- PPV of {metrics['ppv']:.3f} means {metrics['ppv']*100:.1f}% of patients predicted as high-risk are actually high-risk

### Recommendations
- {'The model shows excellent performance and is ready for clinical validation.' if metrics['auroc'] > 0.85 and metrics['auprc'] > 0.8 else 'The model shows good performance but may benefit from additional training data or feature engineering.' if metrics['auroc'] > 0.75 else 'The model requires significant improvement before clinical use.'}
- Consider calibration techniques if Brier score > 0.2
- Monitor performance on real-world data and retrain as needed

---
*This report was generated automatically by the model evaluation script.*
"""
        
        # Save the report
        report_filename = f'evaluation_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md'
        with open(report_filename, 'w') as f:
            f.write(report)
        
        print(f"\nEvaluation report saved as: {report_filename}")
        return report


def main():
    """Main evaluation function."""
    print("AI-Driven Risk Prediction Engine - Model Evaluation")
    print("=" * 55)
    
    # Initialize evaluator
    evaluator = ModelEvaluator()
    
    # Load or train model
    evaluator.load_model()
    
    # Generate test data
    X_test, y_test, _ = evaluator.generate_test_data(n_samples=1000)
    
    # Evaluate performance
    metrics = evaluator.evaluate_performance(X_test, y_test, save_plots=True)
    
    # Cross-validation analysis
    cv_results = evaluator.cross_validation_analysis(X_test, y_test)
    
    # Generate comprehensive report
    report = evaluator.generate_evaluation_report(metrics, cv_results)
    
    print("\n" + "="*50)
    print("EVALUATION COMPLETED SUCCESSFULLY")
    print("="*50)
    print("\nFiles generated:")
    print("- Evaluation plots (PNG)")
    print("- Evaluation report (Markdown)")
    print("\nReview the generated files for detailed analysis.")


if __name__ == "__main__":
    main()