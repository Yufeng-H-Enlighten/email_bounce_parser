"""
Extract email addresses from JSON values in a CSV column.

Usage:
    python extract_emails_from_json.py
"""

import pandas as pd
import json
import sys
from pathlib import Path


def extract_emails_from_json_csv(input_file: str, json_column: str = "CustomerInfo", output_file: str = None):
    """
    Extract email addresses from JSON values in a CSV column.

    Args:
        input_file: Path to input CSV file
        json_column: Name of column containing JSON values
        output_file: Path to output CSV file (optional, will auto-generate if not provided)
    """
    print(f"Reading CSV file: {input_file}")

    # Read the CSV
    df = pd.read_csv(input_file)

    # Validate column exists
    if json_column not in df.columns:
        print(f"Error: Column '{json_column}' not found.")
        print(f"Available columns: {', '.join(df.columns)}")
        sys.exit(1)

    print(f"Found {len(df)} rows to process")
    print(f"Sample data:\n{df.head()}\n")

    # Extract emails from JSON
    emails = []
    errors = []

    for idx, json_str in enumerate(df[json_column], 1):
        try:
            if pd.notna(json_str):
                # Parse JSON
                data = json.loads(json_str)

                # Extract email (try common field names)
                email = None
                if isinstance(data, dict):
                    # Try common email field names
                    for field in ['email', 'Email', 'EMAIL', 'recipient_email', 'mail']:
                        if field in data:
                            email = data[field]
                            break

                emails.append(email)
            else:
                emails.append(None)

        except json.JSONDecodeError as e:
            print(f"Warning: Row {idx} - Failed to parse JSON: {str(e)}")
            emails.append(None)
            errors.append((idx, str(e)))
        except Exception as e:
            print(f"Warning: Row {idx} - Error: {str(e)}")
            emails.append(None)
            errors.append((idx, str(e)))

    # Create output DataFrame
    output_df = pd.DataFrame({'email': emails})

    # Generate output filename if not provided
    if output_file is None:
        input_path = Path(input_file)
        output_file = str(input_path.parent / f"{input_path.stem}_emails.csv")

    # Save to CSV
    print(f"\nSaving results to: {output_file}")
    output_df.to_csv(output_file, index=False)

    # Print summary
    print(f"\nProcessing Summary:")
    print(f"  Total rows: {len(df)}")
    print(f"  Emails extracted: {output_df['email'].notna().sum()}")
    print(f"  Null/Failed: {output_df['email'].isna().sum()}")

    if errors:
        print(f"\n  Errors encountered: {len(errors)}")
        print(f"  First few errors:")
        for idx, error in errors[:5]:
            print(f"    Row {idx}: {error}")

    print(f"\nDone! Output saved to: {output_file}")

    return output_df


if __name__ == "__main__":
    # Configure your file paths here
    input_file = "C:\\code\\email_bounce_parser\\data\\MarketplaceLeadsV2.csv"
    json_column = "CustomerInfo"

    # Optional: specify output file
    output_file = "C:\\code\\email_bounce_parser\\data\\MarketplaceLeadsParsedV2.csv"  # Will auto-generate if None

    # Run the extraction
    extract_emails_from_json_csv(input_file, json_column, output_file)
