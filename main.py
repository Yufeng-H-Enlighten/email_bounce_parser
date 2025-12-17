"""
Email Bounce Parser - Main Entry Point

Usage:
    python main.py <input_file> <bounce_column> <output_file> [max_concurrent_requests]

Example:
    python main.py data/bounces.xlsx bounce_message data/output.xlsx 20
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from email_bounce_parser import EmailBounceParser


def main():
    """Main entry point for the email bounce parser."""
    # Load environment variables
    load_dotenv()

    # Hardcoded file paths
    input_file = 'c:\\Users\\Yufeng.Hou\\OneDrive - Enlighten Designs Ltd\\Documents\\Internal\\2025-12-16 CRM Contact Cleanup\\BouncedEmails\\BouncedEmails2.xlsx'
    bounce_column = 'Bounce Msg'
    output_file = 'c:\\Users\\Yufeng.Hou\\OneDrive - Enlighten Designs Ltd\\Documents\\Internal\\2025-12-16 CRM Contact Cleanup\\BouncedEmails\\BouncedEmailsProcessed2.xlsx'
    max_concurrent = 10

    # Validate input file exists
    if not Path(input_file).exists():
        print(f"Error: Input file '{input_file}' not found.")
        sys.exit(1)

    # Get Azure configuration from environment
    azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
    api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview")

    # Validate required environment variables
    if not azure_endpoint or not deployment_name:
        print("Error: Missing required environment variables.")
        print("Please set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_DEPLOYMENT_NAME in your .env file")
        print("\nExample .env file:")
        print("AZURE_OPENAI_ENDPOINT=https://your-endpoint.openai.azure.com/")
        print("AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o-mini")
        print("AZURE_OPENAI_API_VERSION=2025-01-01-preview")
        sys.exit(1)

    # Create output directory if it doesn't exist
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Initialize parser
    print(f"Initializing Email Bounce Parser...")
    print(f"  Endpoint: {azure_endpoint}")
    print(f"  Deployment: {deployment_name}")
    print(f"  API Version: {api_version}")
    print(f"  Bounce Column: {bounce_column}")
    print(f"  Max Concurrent Requests: {max_concurrent}")
    print()

    parser = EmailBounceParser(
        azure_endpoint=azure_endpoint,
        deployment_name=deployment_name,
        api_version=api_version,
        bounce_column=bounce_column
    )

    # Process the file
    try:
        df = parser.parse_excel_file(
            input_file_path=input_file,
            output_file_path=output_file,
            max_concurrent_requests=max_concurrent
        )

        # Print summary
        print("\nProcessing Summary:")
        print(f"  Total rows: {len(df)}")
        print(f"  Emails extracted: {df['recipient_email'].notna().sum()}")
        print(f"  Failed/Not found: {df['recipient_email'].isna().sum()}")
        print(f"\nOutput saved to: {output_file}")

    except Exception as e:
        print(f"\nError: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
