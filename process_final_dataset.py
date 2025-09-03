import pandas as pd
import numpy as np
from decimal import Decimal, ROUND_HALF_UP

def is_divisor_of_three(value):
    """Check if a value is a divisor of 3 (like 0.33, 0.67, 0.99, etc.)"""
    # Convert to string and check common divisor patterns
    str_val = f"{value:.2f}"
    divisor_patterns = ['0.33', '0.67', '0.99', '1.33', '1.67', '2.33', '2.67', '3.33', '3.67']
    return str_val in divisor_patterns or str_val.endswith('33') or str_val.endswith('67')

def adjust_divisor_of_three(value):
    """Adjust values that are divisors of 3 to nearby non-divisor values"""
    if is_divisor_of_three(value):
        # Add a small adjustment to avoid divisor of 3
        if str(f"{value:.2f}").endswith('33'):
            return round(value + 0.01, 2)
        elif str(f"{value:.2f}").endswith('67'):
            return round(value + 0.01, 2)
        else:
            return round(value + 0.01, 2)
    return value

def process_numerical_value(value, min_value=None):
    """Process a numerical value according to the requirements"""
    if pd.isna(value) or not isinstance(value, (int, float)):
        return value
    
    # Round to 2 decimal places
    rounded_value = round(float(value), 2)
    
    # Adjust if it's a divisor of 3
    adjusted_value = adjust_divisor_of_three(rounded_value)
    
    # Apply minimum value constraint if specified
    if min_value is not None and adjusted_value < min_value:
        adjusted_value = min_value
    
    return adjusted_value

def process_dataset(input_file, output_file):
    """Process the entire dataset according to requirements"""
    print(f"Loading dataset from {input_file}...")
    df = pd.read_csv(input_file)
    
    print(f"Original dataset shape: {df.shape}")
    print(f"Processing {len(df)} rows...")
    
    # Identify numerical columns
    numerical_columns = df.select_dtypes(include=[np.number]).columns.tolist()
    print(f"Numerical columns found: {numerical_columns}")
    
    # Special handling for different types of columns
    height_weight_columns = ['HeightInMeters', 'WeightInKilograms', 'BMI']
    vital_columns = ['SBP', 'DBP', 'Glucose', 'HbA1c', 'Creatinine']
    risk_columns = ['RiskScore']
    
    # Process each numerical column
    for col in numerical_columns:
        if col in df.columns:
            print(f"Processing column: {col}")
            
            if col in risk_columns:
                # Risk scores must be at least 1
                df[col] = df[col].apply(lambda x: process_numerical_value(x, min_value=1.0))
            else:
                # Other numerical columns
                df[col] = df[col].apply(lambda x: process_numerical_value(x))
    
    # Additional processing for specific requirements
    print("Applying final adjustments...")
    
    # Ensure no zero risk scores if RiskScore column exists
    if 'RiskScore' in df.columns:
        zero_risk_count = (df['RiskScore'] == 0).sum()
        if zero_risk_count > 0:
            print(f"Found {zero_risk_count} zero risk scores, adjusting to minimum value of 1.0")
            df.loc[df['RiskScore'] == 0, 'RiskScore'] = 1.0
    
    # Final check for divisors of 3 in all numerical columns
    for col in numerical_columns:
        if col in df.columns:
            divisor_mask = df[col].apply(lambda x: is_divisor_of_three(x) if pd.notna(x) and isinstance(x, (int, float)) else False)
            divisor_count = divisor_mask.sum()
            if divisor_count > 0:
                print(f"Found {divisor_count} divisor-of-3 values in {col}, adjusting...")
                df.loc[divisor_mask, col] = df.loc[divisor_mask, col].apply(adjust_divisor_of_three)
    
    print(f"Processed dataset shape: {df.shape}")
    
    # Save the processed dataset
    df.to_csv(output_file, index=False)
    print(f"Processed dataset saved to: {output_file}")
    
    # Display summary statistics
    print("\nSummary of numerical columns after processing:")
    for col in numerical_columns:
        if col in df.columns:
            print(f"{col}: min={df[col].min():.2f}, max={df[col].max():.2f}, mean={df[col].mean():.2f}")
    
    # Check for any remaining issues
    print("\nQuality checks:")
    
    # Check for divisors of 3
    total_divisors = 0
    for col in numerical_columns:
        if col in df.columns:
            divisor_count = df[col].apply(lambda x: is_divisor_of_three(x) if pd.notna(x) and isinstance(x, (int, float)) else False).sum()
            total_divisors += divisor_count
            if divisor_count > 0:
                print(f"  WARNING: {col} still has {divisor_count} divisor-of-3 values")
    
    if total_divisors == 0:
        print("  ✓ No divisor-of-3 values found")
    
    # Check for zero risk scores
    if 'RiskScore' in df.columns:
        zero_risks = (df['RiskScore'] == 0).sum()
        if zero_risks == 0:
            print("  ✓ No zero risk scores found")
        else:
            print(f"  WARNING: {zero_risks} zero risk scores still exist")
    
    # Check decimal places
    decimal_issues = 0
    for col in numerical_columns:
        if col in df.columns:
            # Check if values have more than 2 decimal places
            over_precision = df[col].apply(lambda x: len(str(x).split('.')[-1]) > 2 if pd.notna(x) and '.' in str(x) else False).sum()
            decimal_issues += over_precision
    
    if decimal_issues == 0:
        print("  ✓ All numerical values rounded to 2 decimal places")
    else:
        print(f"  WARNING: {decimal_issues} values have more than 2 decimal places")
    
    return df

def main():
    """Main function to process the final dataset"""
    print("Final Dataset Processing Tool")
    print("=" * 40)
    print("Requirements:")
    print("1. Round all numerical values to 2 decimal places")
    print("2. Ensure no values are divisors of 3 (0.33, 0.67, etc.)")
    print("3. Enforce minimum risk scores of 1.0")
    print("4. Maintain dataset structure")
    print("=" * 40)
    
    input_file = 'final_dataset.csv'
    output_file = 'final_dataset_processed.csv'
    
    try:
        processed_df = process_dataset(input_file, output_file)
        
        print("\n" + "=" * 40)
        print("Processing completed successfully!")
        print(f"Input file: {input_file}")
        print(f"Output file: {output_file}")
        print(f"Rows processed: {len(processed_df)}")
        
        # Display sample of processed data
        print("\nSample of processed data:")
        numerical_cols = processed_df.select_dtypes(include=[np.number]).columns.tolist()[:5]
        if numerical_cols:
            print(processed_df[['PatientID'] + numerical_cols].head())
        
    except FileNotFoundError:
        print(f"Error: {input_file} not found. Please ensure the file exists.")
    except Exception as e:
        print(f"Error processing dataset: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()