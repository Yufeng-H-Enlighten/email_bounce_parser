import pandas as pd
import json
import warnings
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from openai import AsyncAzureOpenAI
from typing import Optional
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

# Load environment variables
load_dotenv()


class EmailBounceParser:
    """Parser for extracting recipient emails from bounce messages using Azure OpenAI."""

    def __init__(self,
                 azure_endpoint: str,
                 deployment_name: str,
                 api_version: str = "2025-01-01-preview",
                 bounce_column: str = "bounce_message",
                 system_prompt: Optional[str] = None):
        """
        Initialize the Email Bounce Parser.

        Args:
            azure_endpoint: Azure OpenAI endpoint URL
            deployment_name: Name of the deployed model
            api_version: API version (default: "2025-01-01-preview")
            bounce_column: Name of the column containing bounce messages
            system_prompt: Optional system prompt to guide the model's behavior
        """
        self.bounce_column = bounce_column
        self.deployment_name = deployment_name

        # Default system prompt if not provided
        self.system_prompt = system_prompt or (
            """You are an email bounce message analyzer. Extract ONLY the recipient email address from bounce notifications."
            The recipient is the email address that failed to receive the message.

            Respond in JSON format:
            {
                "recipient_email": "<extracted_email_address>"
            } 

            Examples:
            This is a delivery failure notification message indicating that
            an email you addressed to email address :
            -- hspeedy@mediaworks.co.nz
            Returns in JSON format:
            {
                "recipient_email": "hspeedy@mediaworks.co.nz"
            }

            Another example:
            Delivery has failed to these recipients or groups:

            al.bush@dimensiondata.com (al.bush@dimensiondata.com) <mailto:al.bush@dimensiondata.com> 
            The email address you entered couldn't be found. Please check the recipient's email address and try to resend the message. If the problem continues, please contact your email admin.
            
            Returns in JSON format:
            {
                "recipient_email": "al.bush@dimensiondata.com"
            }
            
            """
        )

        # Set up Azure authentication with DefaultAzureCredential
        token_provider = get_bearer_token_provider(
            DefaultAzureCredential(),
            "https://cognitiveservices.azure.com/.default"
        )

        # Initialize Azure OpenAI client (async version)
        self.client = AsyncAzureOpenAI(
            api_version=api_version,
            azure_endpoint=azure_endpoint,
            azure_ad_token_provider=token_provider
        )

    async def process_bounce_message(self, message: str, idx: int) -> dict:
        """
        Process a single bounce message through Azure OpenAI asynchronously.

        Args:
            message: The bounce message text to process
            idx: Index of the message for logging

        Returns:
            Dictionary containing recipient_email or None
        """
        try:
            # Create chat completion (async)
            response = await self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": message}
                ],
                max_completion_tokens=500
            )

            # Extract the response
            if response.choices and len(response.choices) > 0:
                content = response.choices[0].message.content or "No response generated"

                # Try to parse JSON from response
                try:
                    # Handle markdown code blocks if present
                    if "```json" in content:
                        content = content.split("```json")[1].split("```")[0].strip()
                    elif "```" in content:
                        content = content.split("```")[1].split("```")[0].strip()

                    parsed_json = json.loads(content)
                    recipient_email = parsed_json.get("recipient_email")
                    return {"success": True, "recipient_email": recipient_email}
                except json.JSONDecodeError as je:
                    warnings.warn(f"Failed to parse JSON response: {str(je)}\nRaw response: {content}")
                    return {"success": False, "recipient_email": None, "error": "JSON parsing failed"}

            return {"success": False, "recipient_email": None, "error": "No response from model"}

        except Exception as e:
            error_msg = f"Error processing message: {str(e)}"
            warnings.warn(error_msg)
            return {"success": False, "recipient_email": None, "error": error_msg}

    async def parse_excel_file_async(self,
                                     input_file_path: str,
                                     output_file_path: Optional[str] = None,
                                     max_concurrent_requests: int = 10) -> pd.DataFrame:
        """
        Parse Excel file and process bounce messages through AI Foundry agent asynchronously.

        Args:
            input_file_path: Path to input Excel file
            output_file_path: Path to output Excel file (optional)
            max_concurrent_requests: Maximum number of concurrent API requests (default: 10)

        Returns:
            DataFrame with original data and recipient_email column
        """
        # Read the Excel file
        print(f"Reading Excel file: {input_file_path}")
        df = pd.read_excel(input_file_path)

        # Validate that the bounce column exists
        if self.bounce_column not in df.columns:
            raise ValueError(
                f"Column '{self.bounce_column}' not found. "
                f"Available columns: {', '.join(df.columns)}"
            )

        print(f"Found {len(df)} rows with bounce messages to process")
        print(df.head())
        print("-" * 50)

        # Prepare tasks for async processing
        tasks = []

        async def empty_message_result():
            return {"success": False, "recipient_email": None, "error": "Empty message"}

        for idx, message in enumerate(df[self.bounce_column], 1):
            if pd.notna(message):  # Skip empty cells
                tasks.append(self.process_bounce_message(str(message), idx))
            else:
                tasks.append(empty_message_result())

        # Process messages concurrently with a semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(max_concurrent_requests)

        async def bounded_process(task):
            async with semaphore:
                return await task

        print(f"Processing {len(tasks)} messages with max {max_concurrent_requests} concurrent requests...")
        bounded_tasks = [bounded_process(task) for task in tasks]
        responses = await asyncio.gather(*bounded_tasks, return_exceptions=True)

        # Handle any exceptions that occurred
        for idx, resp in enumerate(responses):
            if isinstance(resp, Exception):
                warnings.warn(f"Exception in task {idx + 1}: {str(resp)}")
                responses[idx] = {"success": False, "recipient_email": None, "error": str(resp)}

        # Extract recipient emails from responses
        recipient_emails = []
        for resp in responses:
            recipient_emails.append(resp.get("recipient_email"))

        # Add recipient_email column to DataFrame
        df["recipient_email"] = recipient_emails

        # Save to output file if specified
        if output_file_path:
            print(f"Saving results to: {output_file_path}")
            df.to_excel(output_file_path, index=False)
            print("Done!")

        return df

    def parse_excel_file(self,
                        input_file_path: str,
                        output_file_path: Optional[str] = None,
                        max_concurrent_requests: int = 10) -> pd.DataFrame:
        """
        Parse Excel file and process bounce messages through AI Foundry agent.
        This is a synchronous wrapper around the async implementation.

        Args:
            input_file_path: Path to input Excel file
            output_file_path: Path to output Excel file (optional)
            max_concurrent_requests: Maximum number of concurrent API requests (default: 10)

        Returns:
            DataFrame with original data and recipient_email column
        """
        return asyncio.run(self.parse_excel_file_async(input_file_path, output_file_path, max_concurrent_requests))
