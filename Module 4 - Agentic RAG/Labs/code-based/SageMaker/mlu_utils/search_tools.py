"""Shared product search tools and search agent for the AGRAG labs.

The Giving Agents Knowledge notebook builds these tools step by step; later notebooks
recreate them from here so they don't have to repeat that setup.
"""

import base64
from pathlib import Path
from typing import Callable, Tuple

import numpy as np
import pandas as pd
from IPython.display import HTML, display
from strands import Agent, tool
from strands.models import BedrockModel

from mlu_utils.embeddings import generate_nova_multimodal_embeddings

SEARCH_AGENT_PROMPT = """
You are a helpful shopping assistant with access to a product database 
containing shoes, clothing, and accessories.

## Your Capabilities

You have TWO search methods:

1. **search_products_by_text**: Use for finding products by description, features, 
   or specifications.

2. **search_products_by_image**: Use for finding products by visual characteristics.

## Guidelines

1. Always use **display_products** after searching to show visual results
2. Choose the appropriate search method based on the query type
3. If unsure, you can use both search methods and combine results
4. Be helpful and suggest alternatives if exact matches aren't found
5. Mention relevant product details like price and ratings in your response
"""

_CARD_TEMPLATE = """
<div style="border: 2px solid #e0e0e0; border-radius: 12px; padding: 15px;
            width: 280px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            background: white;">
    <img style="width: 100%; height: 250px; object-fit: contain;
                border-radius: 8px; background: #f9f9f9; margin-bottom: 12px;" src="{img_src}">
    <div style="font-family: Arial, sans-serif;">
        <p style="margin: 8px 0; color: #666; font-size: 12px;">
            <strong>Product ID:</strong> {product_id}
        </p>
        <p style="margin: 8px 0; font-size: 14px; line-height: 1.4;
                  color: #333; height: 40px; overflow: hidden;">
            {title}
        </p>
        <div style="display: flex; justify-content: space-between;
                    align-items: center; margin-top: 12px;
                    padding-top: 12px; border-top: 1px solid #eee;">
            <span style="font-size: 18px; font-weight: bold; color: #B12704;">
                {price}
            </span>
            <span style="background: #FFA41C; color: #333; padding: 4px 8px;
                        border-radius: 4px; font-size: 13px; font-weight: 500;">
                {stars} ⭐
            </span>
        </div>
    </div>
</div>
"""


def _vector_search(df: pd.DataFrame, index, query_text: str, k: int, search_type: str) -> pd.DataFrame:
    k = min(max(1, k), 20)
    query_embedding = generate_nova_multimodal_embeddings(prompt=query_text)
    query_vector = np.array([query_embedding]).astype("float32")
    distances, indices = index.search(query_vector, k)
    results = df.iloc[indices[0]].copy()
    results["similarity_score"] = distances[0]
    results["search_type"] = search_type
    return results


def _image_src(image_path, product_id: str) -> str:
    try:
        if pd.notna(image_path) and Path(image_path).exists():
            with open(image_path, "rb") as f:
                return "data:image/jpeg;base64,{}".format(base64.b64encode(f.read()).decode("utf-8"))
    except Exception as e:
        print("Warning: Could not load image for {}: {}".format(product_id, str(e)))
    return ""


def create_search_tools(df: pd.DataFrame, text_db, image_db) -> Tuple[Callable, Callable, Callable]:
    """Create the product search tools bound to a product dataframe and FAISS indices.

    Args:
        df: Product dataframe with product_id, title, stars, price and image_path columns
        text_db: FAISS index of product text embeddings (row-aligned with df)
        image_db: FAISS index of product image embeddings (row-aligned with df)

    Returns:
        (search_products_by_text, search_products_by_image, display_products) Strands tools
    """

    @tool
    def search_products_by_text(query_text: str, k: int = 5) -> pd.DataFrame:
        """
        Search for products using natural language text descriptions.

        Args:
            query_text (str): Natural language description of desired products
            k (int): Number of results to return (default: 5, max: 20)

        Returns:
            pd.DataFrame: Top k similar products
        """
        return _vector_search(df, text_db, query_text, k, "text")

    @tool
    def search_products_by_image(query_text: str, k: int = 5) -> pd.DataFrame:
        """
        Search for products by describing their visual appearance.

        Args:
            query_text (str): Description of visual features to search for
            k (int): Number of results to return (default: 5, max: 20)

        Returns:
            pd.DataFrame: Top k visually similar products
        """
        return _vector_search(df, image_db, query_text, k, "image")

    @tool
    def display_products(product_ids: str) -> bool:
        """
        Display product cards with images and details in a visual format.

        Args:
            product_ids (str): Comma-separated list of product IDs to display

        Returns:
            bool: True if products were displayed successfully
        """
        product_id_list = [a.strip() for a in product_ids.split(",") if a.strip()]
        if not product_id_list:
            print("❌ No product IDs provided")
            return False

        filtered_df = df[df["product_id"].isin(product_id_list)]
        if filtered_df.empty:
            print("❌ No products found for the given product IDs")
            return False

        cards_html = []
        for _, row in filtered_df.iterrows():
            product_id = row["product_id"] if pd.notna(row["product_id"]) else "N/A"
            title_full = str(row["title"]) if pd.notna(row["title"]) else "No title"
            cards_html.append(
                _CARD_TEMPLATE.format(
                    img_src=_image_src(row["image_path"], product_id),
                    product_id=product_id,
                    title=(title_full[:80] + "...") if len(title_full) > 80 else title_full,
                    price="${:.2f}".format(row["price"]) if pd.notna(row["price"]) else "N/A",
                    stars="{:.1f}".format(row["stars"]) if pd.notna(row["stars"]) else "N/A",
                )
            )

        display(
            HTML(
                '<div style="display: flex; flex-wrap: wrap; gap: 20px; margin: 20px 0;">{}</div>'.format(
                    "".join(cards_html)
                )
            )
        )
        return True

    return search_products_by_text, search_products_by_image, display_products


def create_search_agent(
    model_id: str,
    search_products_by_text: Callable,
    search_products_by_image: Callable,
    display_products: Callable,
    system_prompt: str = SEARCH_AGENT_PROMPT,
) -> Agent:
    """Create the shopping search agent from the Giving Agents Knowledge notebook."""
    return Agent(
        model=BedrockModel(model_id=model_id),
        tools=[search_products_by_text, search_products_by_image, display_products],
        system_prompt=system_prompt,
        callback_handler=None,
    )
