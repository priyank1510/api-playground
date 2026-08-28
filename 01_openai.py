"""
OpenAI API Demo
===============
Concepts covered:
  1. Chat Completions    — basic request/response with system + user roles
  2. Streaming           — receive tokens as they're generated (like ChatGPT UX)
  3. Embeddings          — convert text → dense vector (basis of RAG, semantic search)
  4. Function Calling    — model decides when + how to call your functions
  5. Multi-turn Chat     — passing conversation history for context

Docs:  https://platform.openai.com/docs/api-reference
Costs: https://openai.com/pricing
"""

import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

MODEL = "gpt-4o-mini"  # Fast and cheap — great for demos


# ─── 1. BASIC CHAT COMPLETION ─────────────────────────────────────────────────

def basic_chat():
    """Single-turn request. Key parameters: model, messages, temperature, max_tokens."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "You are a concise technical assistant."},
            {"role": "user",   "content": "What is an API in one sentence?"},
        ],
        temperature=0.7,   # 0 = deterministic, 1 = creative
        max_tokens=80,
    )
    print("[Chat]", response.choices[0].message.content)
    # Useful fields: response.usage.prompt_tokens, response.usage.completion_tokens


# ─── 2. STREAMING ─────────────────────────────────────────────────────────────

def streaming_chat():
    """Stream tokens in real-time. Use stream=True + iterate over chunks."""
    print("[Stream] ", end="", flush=True)
    stream = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "List 3 cool Python libraries briefly."}],
        stream=True,
    )
    for chunk in stream:
        content = chunk.choices[0].delta.content
        if content:
            print(content, end="", flush=True)
    print()


# ─── 3. EMBEDDINGS ────────────────────────────────────────────────────────────

def embeddings_demo():
    """
    Embeddings convert text → a fixed-length float vector.
    Similar texts cluster together in vector space — used for:
    - RAG (semantic retrieval)
    - Duplicate detection
    - Recommendation systems
    """
    texts = [
        "Machine learning is a subset of AI",
        "Deep learning uses neural networks",
        "Python is great for data science",
    ]
    response = client.embeddings.create(
        model="text-embedding-3-small",  # 1536-dim, very cost-effective
        input=texts,
    )
    for i, emb_obj in enumerate(response.data):
        vec = emb_obj.embedding
        print(f"[Embedding] '{texts[i][:40]}...' → {len(vec)}-dim vector | first 3: {vec[:3]}")


# ─── 4. FUNCTION CALLING ──────────────────────────────────────────────────────

def function_calling_demo():
    """
    Define tools (functions) in JSON schema. The model decides:
      - WHETHER to call a function
      - WHICH function to call
      - WHAT arguments to pass
    You then run the actual function and return the result.
    """
    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_stock_price",
                "description": "Get the current stock price for a ticker symbol",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticker": {
                            "type": "string",
                            "description": "Stock ticker e.g. AAPL, MSFT",
                        },
                        "currency": {
                            "type": "string",
                            "enum": ["USD", "EUR", "GBP"],
                            "description": "Currency for the price",
                        },
                    },
                    "required": ["ticker"],
                },
            },
        }
    ]

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "What's the current price of Apple stock?"}],
        tools=tools,
        tool_choice="auto",  # "auto" | "required" | "none" | specific function
    )

    msg = response.choices[0].message
    if msg.tool_calls:
        call = msg.tool_calls[0]
        args = json.loads(call.function.arguments)
        print(f"[Function Call] Model wants to call: {call.function.name}({args})")
        # In a real app: run get_stock_price(**args) and feed result back in messages
    else:
        print("[No function call triggered]", msg.content)


# ─── 5. MULTI-TURN CONVERSATION ───────────────────────────────────────────────

def multi_turn_chat():
    """
    OpenAI has NO memory between calls — you must pass the full history each time.
    Build the messages list manually to maintain context.
    """
    messages = [
        {"role": "system", "content": "You are a helpful assistant. Be brief."},
    ]

    exchanges = [
        "My name is Priyank.",
        "What is my name?",  # Model should remember from context
    ]

    for user_input in exchanges:
        messages.append({"role": "user", "content": user_input})
        response = client.chat.completions.create(model=MODEL, messages=messages)
        reply = response.choices[0].message.content
        messages.append({"role": "assistant", "content": reply})
        print(f"[User] {user_input}")
        print(f"[Asst] {reply}\n")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  OpenAI API Demo")
    print("=" * 50 + "\n")

    basic_chat()
    print()
    streaming_chat()
    print()
    embeddings_demo()
    print()
    function_calling_demo()
    print()
    multi_turn_chat()
