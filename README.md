# Email Bounce Parser

A simple Python tool that processes Excel files containing email bounce messages and extracts recipient email addresses using Azure AI Foundry.

## Features

- Parse Excel files with email bounce messages
- Extract recipient email addresses using Azure OpenAI
- Async processing for improved performance
- Simple command-line interface

## Prerequisites

- Python 3.11 or higher
- Azure OpenAI deployment (Azure AI Foundry)
- Azure CLI (for authentication)

## Installation

1. Clone this repository
2. Install dependencies:
```bash
pip install -e .
```

3. Configure Azure credentials:
```bash
# Login to Azure
az login

# Copy and configure environment variables
cp .env.example .env
# Edit .env with your Azure OpenAI endpoint and deployment name
```

## Configuration

Edit `.env` file with your Azure OpenAI settings:
- `AZURE_OPENAI_ENDPOINT`: Your Azure OpenAI endpoint URL
- `AZURE_OPENAI_DEPLOYMENT_NAME`: Your deployment name (e.g., gpt-4o-mini)
- `AZURE_OPENAI_API_VERSION`: API version (default: 2025-01-01-preview)

## Usage

### Basic Usage

```bash
python main.py <input_file> <bounce_column> <output_file> [max_concurrent_requests]
```

### Parameters

- `input_file`: Path to the input Excel file containing bounce messages
- `bounce_column`: Name of the column containing the bounce message text
- `output_file`: Path where the output Excel file will be saved
- `max_concurrent_requests`: (Optional) Maximum number of concurrent API requests (default: 10)

### Examples

**Example 1: Basic usage with default concurrency**
```bash
python main.py data/bounces.xlsx bounce_message data/output.xlsx
```

**Example 2: With custom concurrency (20 concurrent requests)**
```bash
python main.py data/bounces.xlsx bounce_message data/output.xlsx 20
```

**Example 3: Different column name**
```bash
python main.py data/email_errors.xlsx error_text data/processed_errors.xlsx 15
```

### Input File Format

Your Excel file should have at least one column containing email bounce messages. For example:

| id | bounce_message | timestamp |
|----|----------------|-----------|
| 1  | 550 5.1.1 <user@example.com>: Recipient address rejected | 2024-01-01 |
| 2  | Delivery to the following recipient failed: test@domain.com | 2024-01-02 |

### Output File Format

The output Excel file will contain all original columns plus a new `recipient_email` column:

| id | bounce_message | timestamp | recipient_email |
|----|----------------|-----------|-----------------|
| 1  | 550 5.1.1 <user@example.com>: Recipient address rejected | 2024-01-01 | user@example.com |
| 2  | Delivery to the following recipient failed: test@domain.com | 2024-01-02 | test@domain.com |

### Programmatic Usage

You can also use the parser in your own Python code:

```python
from email_bounce_parser import EmailBounceParser
import os

# Initialize the parser
parser = EmailBounceParser(
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
    api_version="2025-01-01-preview",
    bounce_column="bounce_message"
)

# Process the file
df = parser.parse_excel_file(
    input_file_path="data/bounces.xlsx",
    output_file_path="data/output.xlsx",
    max_concurrent_requests=20
)

# Work with the DataFrame
print(f"Processed {len(df)} rows")
print(f"Extracted {df['recipient_email'].notna().sum()} emails")
```

## License

MIT
