"""
HuggingFace Inference API Demo
================================
HuggingFace hosts 500k+ models. The Inference API lets you run them
without managing GPU infrastructure.

Concepts covered:
  1. Text Generation       — run any causal LM via API
  2. Text Classification   — sentiment, topic, zero-shot
  3. Feature Extraction    — sentence embeddings via API
  4. Serverless vs Dedicated endpoints
  5. Using huggingface_hub client library

Free tier: Serverless API with rate limits. Serverless = cold starts possible.
Dedicated endpoints: pay-per-hour, always warm.

Docs: https://huggingface.co/docs/api-inference
"""

import os
import requests
from huggingface_hub import InferenceClient
from dotenv import load_dotenv

load_dotenv()

HF_TOKEN = os.getenv("HUGGINGFACE_API_KEY")
HEADERS  = {"Authorization": f"Bearer {HF_TOKEN}"}
API_BASE = "https://api-inference.huggingface.co/models"

# Initialize the high-level client
hf_client = InferenceClient(token=HF_TOKEN)


# ─── 1. TEXT GENERATION (via requests) ────────────────────────────────────────

def text_generation_raw():
    """
    Direct HTTP call to the Inference API.
    Good to understand the raw format before using the SDK.
    Model: Zephyr-7B — a well-tuned instruction-following model.
    """
    model = "HuggingFaceH4/zephyr-7b-beta"
    payload = {
        "inputs": "<|system|>You are a concise assistant.</s><|user|>What is a REST API?</s><|assistant|>",
        "parameters": {
            "max_new_tokens": 80,
            "temperature": 0.6,
            "return_full_text": False,  # Only return the generated part
        },
    }
    response = requests.post(f"{API_BASE}/{model}", headers=HEADERS, json=payload)
    if response.status_code == 200:
        print("[Text Gen Raw]", response.json()[0]["generated_text"].strip())
    else:
        print(f"[Error {response.status_code}]", response.text[:200])


# ─── 2. TEXT GENERATION (via SDK) ─────────────────────────────────────────────

def text_generation_sdk():
    """
    Use InferenceClient — cleaner, handles retries, model loading waits.
    Works with any text-generation model on the Hub.
    """
    result = hf_client.text_generation(
        prompt="Explain embeddings in one sentence:",
        model="mistralai/Mistral-7B-Instruct-v0.2",
        max_new_tokens=60,
        temperature=0.5,
    )
    print("[Text Gen SDK]", result.strip())


# ─── 3. SENTIMENT / TEXT CLASSIFICATION ───────────────────────────────────────

def text_classification():
    """
    Classification models return label + score for each class.
    distilbert-base-uncased-finetuned-sst-2-english is a classic sentiment model.
    """
    model = "distilbert-base-uncased-finetuned-sst-2-english"
    texts = [
        "This API playground project is incredibly useful!",
        "The documentation was confusing and poorly written.",
    ]
    payload = {"inputs": texts}
    response = requests.post(f"{API_BASE}/{model}", headers=HEADERS, json=payload)

    if response.status_code == 200:
        for text, predictions in zip(texts, response.json()):
            top = max(predictions, key=lambda x: x["score"])
            print(f"[Sentiment] '{text[:50]}' → {top['label']} ({top['score']:.3f})")
    else:
        print(f"[Error {response.status_code}]", response.text[:200])


# ─── 4. ZERO-SHOT CLASSIFICATION ──────────────────────────────────────────────

def zero_shot_classification():
    """
    Classify text into arbitrary labels WITHOUT fine-tuning.
    Great for prototyping before building a custom classifier.
    """
    model = "facebook/bart-large-mnli"
    payload = {
        "inputs": "This job posting requires knowledge of Apache Spark and Databricks for building data pipelines.",
        "parameters": {
            "candidate_labels": ["data engineering", "software engineering", "machine learning", "DevOps"],
        },
    }
    response = requests.post(f"{API_BASE}/{model}", headers=HEADERS, json=payload)
    if response.status_code == 200:
        result = response.json()
        print("[Zero-Shot] Labels ranked by relevance:")
        for label, score in zip(result["labels"], result["scores"]):
            print(f"  {label:25} {score:.3f}")
    else:
        print(f"[Error {response.status_code}]", response.text[:200])


# ─── 5. FEATURE EXTRACTION (Embeddings) ───────────────────────────────────────

def feature_extraction():
    """
    Get sentence embeddings without paying OpenAI/Cohere.
    sentence-transformers/all-MiniLM-L6-v2 is fast, small, and widely used.
    """
    model = "sentence-transformers/all-MiniLM-L6-v2"
    texts = ["Machine learning is powerful", "Deep learning is a type of ML"]
    payload = {"inputs": texts}
    response = requests.post(f"{API_BASE}/{model}", headers=HEADERS, json=payload)

    if response.status_code == 200:
        embeddings = response.json()
        print(f"[Embeddings] Got {len(embeddings)} vectors of dim {len(embeddings[0])}")
        print(f"  First 3 dims of vector 0: {embeddings[0][:3]}")
    else:
        print(f"[Error {response.status_code}]", response.text[:200])


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  HuggingFace Inference API Demo")
    print("=" * 50)
    print("Note: First call may be slow if model is loading (cold start)\n")

    # text_generation_raw()     # Uncomment: may hit rate limits on free tier
    # text_generation_sdk()     # Uncomment: same note
    text_classification()
    print()
    zero_shot_classification()
    print()
    feature_extraction()
