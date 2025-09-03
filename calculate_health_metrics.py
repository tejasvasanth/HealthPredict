import pandas as pd
import numpy as np

def age_to_factor(age_category):
    """Convert age category to numeric factor"""
    mapping = {
        "Age 18 to 24": 1, "Age 25 to 29": 2, "Age 30 to 34": 3,
        "Age 35 to 39": 4, "Age 40 to 44": 5, "Age 45 to 49": 6,
        "Age 50 to 54": 7, "Age 55 to 59": 8, "Age 60 to 64": 9,
        "Age 65 to 69": 10, "Age 70 to 74": 11, "Age 75 to 79": 12,
        "Age 80 or older": 13
    }
    return mapping.get(age_category, 7)

def compute_new_metrics(row):
    """Calculate new health metrics for each patient"""
    age_factor = age_to_factor(row["AgeCategory"])
    
    # Handle diabetes - convert string values to binary
    diabetes = 1 if str(row["HadDiabetes"]).lower() in ['yes', '1', 'true'] else 0
    
    # Handle smoker status
    smoker_status = str(row["SmokerStatus"]).lower()
    smoker = 1 if "current smoker" in smoker_status else 0
    
    # Handle kidney disease
    kidney = 1 if str(row["HadKidneyDisease"]).lower() in ['yes', '1', 'true'] else 0
    
    # Handle gender
    male = 1 if str(row["Sex"]).lower() == "male" else 0
    
    # Calculate new metrics
    sbp = 110 + 0.5 * row["BMI"] + 0.8 * age_factor + 10 * diabetes + 5 * smoker
    dbp = 70 + 0.3 * row["BMI"] + 0.5 * age_factor + 5 * diabetes
    glucose = 85 + 2.1 * row["BMI"] + 15 * diabetes
    hba1c = 5.2 + 0.03 * row["BMI"] + 0.5 * diabetes
    creatinine = 0.6 + 0.02 * age_factor + 0.3 * kidney + 0.1 * male
    
    # Calculate risk score
    risk_points = (
        0.15 * row["HadHeartAttack"] + 0.15 * row["HadAngina"] +
        0.15 * row["HadStroke"] + 0.15 * row["HadCOPD"] +
        0.15 * row["HadKidneyDisease"] + 0.15 * diabetes +
        (0.1 if row["BMI"] > 30 else 0) + 0.05 * smoker +
        (0.1 if str(row["GeneralHealth"]).lower() in ["fair", "poor"] else 0) +
        0.2 * row["HighRiskLastYear"]
    )
    risk_score = min(risk_points / 1.5, 1.0)
    
    return pd.Series([sbp, dbp, glucose, hba1c, creatinine, risk_score],
                     index=["SBP", "DBP", "Glucose", "HbA1c", "Creatinine", "RiskScore"])

def main():
    """Main function to process the dataset"""
    print("Loading dataset...")
    # Load data
    df = pd.read_csv("dataset.csv")
    
    print(f"Original dataset shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    
    # Remove CovidPos column as requested
    if 'CovidPos' in df.columns:
        df = df.drop('CovidPos', axis=1)
        print("Removed CovidPos column")
    
    # Apply formulas to calculate new metrics
    print("Calculating new health metrics...")
    new_metrics = df.apply(compute_new_metrics, axis=1)
    
    # Combine original data with new metrics
    df_updated = pd.concat([df, new_metrics], axis=1)
    
    print(f"Updated dataset shape: {df_updated.shape}")
    print(f"New columns added: {list(new_metrics.columns)}")
    
    # Save updated file
    output_file = "dataset_updated.csv"
    df_updated.to_csv(output_file, index=False)
    print(f"Updated dataset saved as: {output_file}")
    
    # Display sample of new metrics
    print("\nSample of new metrics:")
    print(df_updated[["PatientID", "SBP", "DBP", "Glucose", "HbA1c", "Creatinine", "RiskScore"]].head())
    
    return df_updated

if __name__ == "__main__":
    df_updated = main()