import boto3
from botocore.exceptions import ClientError
import json
import random
import string
import time
from strands import Agent, tool

# Common inference parameters for Converse API
converse_inference_params = {
    "maxTokens": "(int) Maximum number of tokens to generate",
    "temperature": "(float) Temperature for sampling",
    "topP": "(float) Top P for nucleus sampling",
    "stopSequences": "([string]) Sequences that stop generation"
}

def validate_inference_parameters(inference_config):
    """Validates inference parameters for Converse API"""
    for key in inference_config:
        if key not in converse_inference_params:
            raise ValueError(f"'{key}' is not a valid inference parameter for Converse API")
    return True

def validate_model_access(model_id):
    """Validates access to requested model using Converse API.
    
    Return True when model is accessible and False otherwise
    """
    bedrock_runtime = boto3.client(service_name="bedrock-runtime")
    
    try:
        # Simple test request using Converse API format
        request = {
            "modelId": model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "text": "How are you?"
                        }
                    ]
                }
            ],
            "inferenceConfig": {
                "maxTokens": 64,
                "temperature": 0.5
            }
        }
        
        bedrock_runtime.converse(**request)
        return True
    except ClientError as error:
        if error.response['Error']['Code'] == 'AccessDeniedException':
            return False
        else:
            raise error

def validate_models_access(model_ids):
    """Validates access to list of model ids using Converse API.

    Returns an empty list if all models are accessible and a list of inaccessible models otherwise.
    """
    return [model_id for model_id in model_ids if not validate_model_access(model_id)]

def call_agent_with_backoff(agent, query, max_retries=5):
    last_exception = None
    for attempt in range(max_retries):
        try:
            return agent(query)
        except Exception as e:
            if "Too many connections" in str(e):
                last_exception = e
                if attempt < max_retries - 1:
                    wait_time = (3 ** attempt) + random.uniform(0, 1)
                    print(f"Rate limited, waiting {wait_time:.1f}s...")
                    time.sleep(wait_time)
                else:
                    break
            else:
                raise e
    if last_exception is not None:
        raise last_exception
    raise RuntimeError("call_agent_with_backoff failed without a captured exception")

import wikipedia

# Tool: Wikipedia Search
@tool
def wikipedia_search(query: str) -> str:
    """Search Wikipedia for information on any topic."""
    try:
        return wikipedia.summary(query, sentences=5)
    except Exception as e:
        return f"Wikipedia search error: {e}"




# for generating our mock AUTH KEYS
def generate_random_string(length=34):
    # Define the character set (letters and numbers)
    chars = string.ascii_letters + string.digits
    
    # Generate random string using random.choices
    random_string = ''.join(random.choices(chars, k=length))
    
    return str(random_string)



def display_result(result_text, title="Result"):
        """Display a result in the blue box format"""
        from IPython.display import display, HTML

        print(f"🤖 {title}:")
        try:
            # Use HTML with preformatted text to avoid Markdown formatting issues
            response_text = str(result_text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            display(HTML(f'<pre style="white-space: pre-wrap; font-family: inherit; background: #f8f9fa; padding: 10px; border-radius: 4px; border-left: 3px solid #007bff;">{response_text}</pre>'))
            print("-" * 80)
        except Exception as e:
            print(f"❌ Error displaying result: {e}")
            print(f"Raw result: {result_text}")



def display_metrics(pattern_metrics):
    import pandas as pd
    from IPython.display import display, HTML

    # Display captured metrics from pattern executions
    if pattern_metrics:
        df = pd.DataFrame(pattern_metrics)
        print("\n📊 PATTERN COMPARISON RESULTS")
        print("=" * 80)
        
        # Create HTML table
        html_table = """<div style="margin: 20px 0;">
        <table style="border-collapse: collapse; width: 100%; font-family: Arial, sans-serif;">
        <thead>
        <tr style="background-color: #f2f0fc; color: #2f1381;">
        <th style="border: 1px solid #ddd; padding: 12px; text-align: left;">Pattern</th>
        <th style="border: 1px solid #ddd; padding: 12px; text-align: center;">Execution Time (s)</th>
        <th style="border: 1px solid #ddd; padding: 12px; text-align: center;">Result Length</th>
        <th style="border: 1px solid #ddd; padding: 12px; text-align: center;">Status</th>
        </tr>
        </thead>
        <tbody>"""
        
        for _, row in df.iterrows():
            status_color = "#dc3545" if "FAILED" in str(row['status'] or '') else "#28a745"
            html_table += f"""<tr>
            <td style="border: 1px solid #ddd; padding: 12px; font-weight: bold;">{row['pattern'] or 'Unknown'}</td>
            <td style="border: 1px solid #ddd; padding: 12px; text-align: center;">{row['execution_time'] or 0}</td>
            <td style="border: 1px solid #ddd; padding: 12px; text-align: center;">{row['result_length'] or 0:,}</td>
            <td style="border: 1px solid #ddd; padding: 12px; text-align: center; color: {status_color}; font-weight: bold;">{row['status'] or 'Failed'}</td>
            </tr>"""
        
        html_table += """</tbody></table></div>"""
        display(HTML(html_table))