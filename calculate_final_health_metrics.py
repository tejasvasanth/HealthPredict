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

def convert_yes_no_to_binary(value):
    """Convert Yes/No strings to 1/0"""
    if pd.isna(value):
        return 0
    if isinstance(value, str):
        if value.lower() in ['yes', 'y', '1', 'true']:
            return 1
        elif value.lower() in ['no', 'n', '0', 'false']:
            return 0
    # If it's already numeric, return as is
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return 0

def is_smoker(smoker_status):
    """Determine if person is a current smoker"""
    if pd.isna(smoker_status):
        return 0
    smoker_str = str(smoker_status).lower()
    return 1 if 'current smoker' in smoker_str else 0

def compute_new_metrics(row):
    """Compute new health metrics for a single row"""
    try:
        # Convert age category to factor
        age_factor = age_to_factor(row["AgeCategory"])
        
        # Handle diabetes flag - convert Yes/No to 1/0
        diabetes = convert_yes_no_to_binary(row["HadDiabetes"])
        
        # Handle smoker status
        smoker = is_smoker(row["SmokerStatus"])
        
        # Handle kidney disease flag
        kidney = int(float(row["HadKidneyDisease"])) if pd.notna(row["HadKidneyDisease"]) else 0
        
        # Handle gender
        male = 1 if str(row["Sex"]).lower() == "male" else 0
        
        # Get BMI
        bmi = float(row["BMI"]) if pd.notna(row["BMI"]) else 25.0
        
        # Calculate health metrics using provided formulas
        sbp = 110 + 0.5 * bmi + 0.8 * age_factor + 10 * diabetes + 5 * smoker
        dbp = 70 + 0.3 * bmi + 0.5 * age_factor + 5 * diabetes
        glucose = 85 + 2.1 * bmi + 15 * diabetes
        hba1c = 5.2 + 0.03 * bmi + 0.5 * diabetes
        creatinine = 0.6 + 0.02 * age_factor + 0.3 * kidney + 0.1 * male
        
        # Calculate risk score
        heart_attack = int(float(row["HadHeartAttack"])) if pd.notna(row["HadHeartAttack"]) else 0
        angina = int(float(row["HadAngina"])) if pd.notna(row["HadAngina"]) else 0
        stroke = int(float(row["HadStroke"])) if pd.notna(row["HadStroke"]) else 0
        copd = int(float(row["HadCOPD"])) if pd.notna(row["HadCOPD"]) else 0
        high_risk = int(float(row["HighRiskLastYear"])) if pd.notna(row["HighRiskLastYear"]) else 0
        
        # General health factor
        general_health = str(row["GeneralHealth"]).lower() if pd.notna(row["GeneralHealth"]) else ""
        health_factor = 0.1 if general_health in ["fair", "poor"] else 0
        
        # BMI factor
        bmi_factor = 0.1 if bmi > 30 else 0
        
        risk_points = (
            0.15 * heart_attack + 0.15 * angina +
            0.15 * stroke + 0.15 * copd +
            0.15 * kidney + 0.15 * diabetes +
            bmi_factor + 0.05 * smoker +
            health_factor + 0.2 * high_risk
        )
        
        risk_score = min(risk_points / 1.5, 1.0)
        
        # Round all values to 2 decimal places
        sbp = round(sbp, 2)
        dbp = round(dbp, 2)
        glucose = round(glucose, 2)
        hba1c = round(hba1c, 2)
        creatinine = round(creatinine, 2)
        risk_score = round(risk_score, 2)
        
        return pd.Series([sbp, dbp, glucose, hba1c, creatinine, risk_score],
                        index=["SBP", "DBP", "Glucose", "HbA1c", "Creatinine", "RiskScore"])
    
    except Exception as e:
        print(f"Error processing row {row.get('PatientID', 'unknown')}: {str(e)}")
        # Return default values in case of error
        return pd.Series([120.0, 80.0, 100.0, 5.5, 1.0, 0.5],
                        index=["SBP", "DBP", "Glucose", "HbA1c", "Creatinine", "RiskScore"])

def main():
    """Main function to process the dataset"""
    print("Health Metrics Calculator")
    print("=" * 40)
    
    # Load the processed dataset
    input_file = "final_dataset_processed.csv"
    output_file = "patients_updated.csv"
    
    try:
        print(f"Loading dataset from {input_file}...")
        df = pd.read_csv(input_file)
        print(f"Loaded dataset with shape: {df.shape}")
        
        # Display column names for verification
        print(f"\nColumns in dataset: {list(df.columns)}")
        
        # Remove CovidPos column if it exists
        if 'CovidPos' in df.columns:
            print("\nRemoving CovidPos column...")
            df = df.drop('CovidPos', axis=1)
            print(f"Dataset shape after removing CovidPos: {df.shape}")
        
        # Apply health metrics calculation
        print("\nCalculating new health metrics...")
        print("This may take a few minutes for large datasets...")
        
        # Calculate metrics in batches for better performance
        batch_size = 10000
        total_rows = len(df)
        new_metrics_list = []
        
        for i in range(0, total_rows, batch_size):
            end_idx = min(i + batch_size, total_rows)
            batch_df = df.iloc[i:end_idx]
            
            print(f"Processing batch {i//batch_size + 1}: rows {i+1} to {end_idx}")
            batch_metrics = batch_df.apply(compute_new_metrics, axis=1)
            new_metrics_list.append(batch_metrics)
        
        # Combine all batches
        new_metrics = pd.concat(new_metrics_list, ignore_index=True)
        
        # Concatenate original data with new metrics
        df_updated = pd.concat([df, new_metrics], axis=1)
        
        print(f"\nFinal dataset shape: {df_updated.shape}")
        print(f"New columns added: {list(new_metrics.columns)}")
        
        # Save the updated dataset
        df_updated.to_csv(output_file, index=False)
        print(f"\nUpdated dataset saved to: {output_file}")
        
        # Display sample of new metrics
        print("\nSample of calculated health metrics:")
        print(df_updated[['PatientID', 'SBP', 'DBP', 'Glucose', 'HbA1c', 'Creatinine', 'RiskScore']].head(10))
        
        # Display summary statistics
        print("\nSummary statistics for new health metrics:")
        metrics_cols = ['SBP', 'DBP', 'Glucose', 'HbA1c', 'Creatinine', 'RiskScore']
        for col in metrics_cols:
            print(f"{col}: min={df_updated[col].min():.2f}, max={df_updated[col].max():.2f}, mean={df_updated[col].mean():.2f}")
        
        return df_updated
        
    except FileNotFoundError:
        print(f"Error: {input_file} not found. Please ensure the file exists.")
        return None
    except Exception as e:
        print(f"Error processing dataset: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    result = main()
    if result is not None:
        print("\nHealth metrics calculation completed successfully!")
    else:
        print("\nHealth metrics calculation failed.")