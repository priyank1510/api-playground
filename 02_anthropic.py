"""
Anthropic Claude API Demo
=========================
Concepts covered:
  1. Messages API         — core request format (different from OpenAI)
  2. Streaming            — real-time token streaming
  3. Vision               — send images alongside text
  4. Token counting       — count tokens before sending (pre-flight check)
  5. Key differences vs OpenAI

Note: Anthropic separates `system` from `messages` — it's a top-level param,
not a message role. Max messages must alternate user/assistant.

Docs:  https://docs.anthropic.com/en/api
Models: claude-3-5-sonnet, claude-3-5-haiku, claude-opus-4
"""

import os
import base64
import httpx
import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

MODEL = "claude-3-5-haiku-20241022"  # Fast + affordable for demos


# ─── 1. BASIC MESSAGE ─────────────────────────────────────────────────────────

def basic_message():
    """
    Key structural difference from OpenAI:
    - `system` is a top-level kwarg, NOT a message role
    - response.content is a list of ContentBlock objects
    - response.content[0].text gives you the text
    """
    response = client.messages.create(
        model=MODEL,
        max_tokens=150,
        system="You are a concise technical assistant.",
        messages=[
            {"role": "user", "content": "What makes Claude different from GPT?"},
        ],
    )
    print("[Message]", response.content[0].text)
    # Also useful: response.usage.input_tokens, response.usage.output_tokens
    # response.stop_reason: "end_turn" | "max_tokens" | "tool_use"


# ─── 2. STREAMING ─────────────────────────────────────────────────────────────

def streaming_message():
    """Use context manager with stream — cleaner than manual chunk handling."""
    print("[Stream] ", end="", flush=True)
    with client.messages.stream(
        model=MODEL,
        max_tokens=100,
        messages=[{"role": "user", "content": "Name 3 famous data engineers."}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
    print()
    # stream.get_final_message() gives you the full Message object after streaming


# ─── 3. MULTI-TURN CONVERSATION ───────────────────────────────────────────────

def multi_turn():
    """
    Same as OpenAI — no built-in memory, you maintain history.
    Messages MUST alternate: user → assistant → user → ...
    """
    history = []

    turns = [
        "I'm learning about APIs. Start with REST.",
        "Now explain GraphQL briefly.",
        "Which should I learn first for data engineering?",
    ]

    for user_msg in turns:
        history.append({"role": "user", "content": user_msg})
        response = client.messages.create(
            model=MODEL,
            max_tokens=120,
            messages=history,
        )
        reply = response.content[0].text
        history.append({"role": "assistant", "content": reply})
        print(f"[User] {user_msg}")
        print(f"[Claude] {reply}\n")


# ─── 4. VISION — IMAGE INPUT ──────────────────────────────────────────────────

def vision_demo(image_url: str = "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/Bianco_coniglio_nano.jpg/320px-Bianco_coniglio_nano.jpg"):
    """
    Attach an image via URL or base64.
    Claude can describe, analyze, extract data, or reason about images.
    """
    # Option A: URL source (Claude fetches it)
    response = client.messages.create(
        model=MODEL,
        max_tokens=100,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "url", "url": image_url},
                    },
                    {"type": "text", "text": "Describe this image in one sentence."},
                ],
            }
        ],
    )
    print("[Vision]", response.content[0].text)

    # Option B: base64 — use when you have local files
    # image_data = base64.b64encode(open("image.jpg", "rb").read()).decode()
    # source = {"type": "base64", "media_type": "image/jpeg", "data": image_data}


# ─── 5. TOKEN COUNTING (pre-flight) ───────────────────────────────────────────

def token_counting():
    """
    Count tokens BEFORE sending a request — useful for:
    - Staying within context limits
    - Estimating cost before a big batch job
    """
    messages = [{"role": "user", "content": "Explain transformer architecture in detail."}]
    count = client.messages.count_tokens(model=MODEL, messages=messages)
    print(f"[Token Count] Input would use {count.input_tokens} tokens")
    # At $0.80/1M input tokens (Haiku), that's ${count.input_tokens * 0.80 / 1_000_000:.6f}


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  Anthropic Claude API Demo")
    print("=" * 50 + "\n")

    basic_message()
    print()
    streaming_message()
    print()
    multi_turn()
    token_counting()
    print()
    vision_demo()
