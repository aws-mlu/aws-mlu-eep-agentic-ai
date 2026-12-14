import json

import boto3
from botocore.exceptions import ClientError


def generate_nova_multimodal_embeddings(
    prompt=None, image_bytes=None, output_embedding_length=3072, img_format="jpeg"
):
    """
    Invoke the Amazon Nova Multimodal Embeddings model using AWS Bedrock runtime.

    Args:
        prompt (str): The text prompt to provide to the model.
        image_bytes (str): A base64-encoded image data.
    Returns:
        str: The model's response text.

    Raises:
        ValueError: If an invalid model name is provided.
    """
    if not prompt and not image_bytes:
        raise ValueError("Please provide either a text prompt or base64 image as input")

    # Initialize the Amazon Bedrock runtime client
    client = boto3.client(service_name="bedrock-runtime", region_name="us-east-1")
    model_id = "amazon.nova-2-multimodal-embeddings-v1:0"

    request_body = {
        "taskType": "SINGLE_EMBEDDING",
        "singleEmbeddingParams": {
            "embeddingPurpose": "GENERIC_INDEX",
            "embeddingDimension": output_embedding_length,
        },
    }

    if prompt:
        request_body["singleEmbeddingParams"]["text"] = {"truncationMode": "END", "value": prompt}
    elif image_bytes:
        request_body["singleEmbeddingParams"]["image"] = {
            "format": img_format,
            "source": {"bytes": image_bytes},
        }

    try:
        response = client.invoke_model(
            body=json.dumps(request_body),
            modelId=model_id,
            contentType="application/json",
        )

        # Process and return the response
        result = json.loads(response.get("body").read())
        return result.get("embeddings")[0]["embedding"]

    except ClientError as err:
        raise RuntimeError(
            f"Couldn't invoke Nova embedding model. Here's why: {err.response['Error']['Code']} : {err.response['Error']['Message']}"
        )
