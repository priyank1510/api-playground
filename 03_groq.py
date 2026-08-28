"""
Groq API Demo
=============
Groq runs open-source models (Llama, Mixtral, Gemma) on custom LPU hardware
— significantly faster than typical GPU inference.

Concepts covered:
  1. Chat completions (OpenAI-compatible SDK)
  2. Streaming
  3. Measuring latency / tokens-per-second
  4. Model comparison — swap models with one line

Key insight: Groq's SDK is OpenAI-compatible. If you know OpenAI, you know Groq.
Just change: base_url + api_key + model name.

Docs:     https://console.groq.com/docs
Models:   https://console.groq.com/docs/models
Free tier: 30 req/min, 6000 tokens/min
"""

import os
import time
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Available models (as of 2025) — swap freely
MODELS = {
    "llama3-8b":    "llama-3.1-8b-instant",   # Fastest
    "llama3-70b":   "llama-3.3-70b-versatile", # Strongest
    "mixtral":      "mixtral-8x7b-32768",       # Long context (32k)
    "gemma2":       "gemma2-9b-it",             # Google Gemma
}

MODEL = MODELS["llama3-8b"]


# ─── 1. BASIC CHAT ────────────────────────────────────────────────────────────

def basic_chat():
    """Same interface as OpenAI — just a different client + model."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "You are a concise assistant."},
            {"role": "user",   "content": "What is Groq LPU in one sentence?"},
        ],
        temperature=0.5,
        max_tokens=80,
    )
    print("[Groq Chat]", response.choices[0].message.content)


# ─── 2. SPEED BENCHMARK ───────────────────────────────────────────────────────

def speed_benchmark():
    """
    Groq's main selling point is speed. Let's measure it.
    Tokens-per-second (TPS) tells you how fast a model generates output.
    """
    start = time.time()
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "Write a 200-word paragraph about APIs."}],
        max_tokens=250,
    )
    elapsed = time.time() - start
    usage = response.usage
    output_tokens = usage.completion_tokens

    tps = output_tokens / elapsed
    print(f"[Speed] {output_tokens} tokens in {elapsed:.2f}s = {tps:.0f} tokens/sec")
    print(f"[Content snippet] {response.choices[0].message.content[:100]}...")


# ─── 3. STREAMING ─────────────────────────────────────────────────────────────

def streaming_chat():
    """Streaming works exactly like OpenAI."""
    print("[Stream] ", end="", flush=True)
    stream = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "Name 5 open-source LLMs."}],
        stream=True,
    )
    for chunk in stream:
        content = chunk.choices[0].delta.content
        if content:
            print(content, end="", flush=True)
    print()


# ─── 4. MODEL COMPARISON ──────────────────────────────────────────────────────

def compare_models():
    """
    Swap models and see how responses differ.
    Useful for choosing the right model for cost/speed/quality tradeoffs.
    """
    prompt = "In one sentence: what is the difference between supervised and unsupervised learning?"
    
    for name, model_id in list(MODELS.items())[:2]:  # First 2 to save time
        response = client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=80,
        )
        print(f"[{name:12}] {response.choices[0].message.content.strip()}")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  Groq API Demo")
    print("=" * 50 + "\n")

    basic_chat()
    print()
    speed_benchmark()
    print()
    streaming_chat()
    print()
    compare_models()
