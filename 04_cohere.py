"""
Cohere API Demo
===============
Cohere specializes in enterprise NLP. Its standout features:
  - embed-v3 models: best-in-class embeddings for RAG
  - Rerank: re-scores retrieval results for precision
  - Command R+: long-context chat with citations

Concepts covered:
  1. Chat (Command R+)
  2. Embeddings           — used for semantic search and RAG
  3. Rerank               — improve search precision by re-scoring candidates
  4. RAG pipeline sketch  — embed → retrieve → rerank → generate

Docs: https://docs.cohere.com
"""

import os
import cohere
from dotenv import load_dotenv

load_dotenv()
co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))

CHAT_MODEL   = "command-r-plus-08-2024"
EMBED_MODEL  = "embed-english-v3.0"
RERANK_MODEL = "rerank-english-v3.0"


# ─── 1. CHAT ──────────────────────────────────────────────────────────────────

def basic_chat():
    """Cohere's V2 chat API — similar structure to OpenAI."""
    response = co.chat(
        model=CHAT_MODEL,
        messages=[
            {"role": "system",    "content": "You are a concise data engineering assistant."},
            {"role": "user",      "content": "What is the medallion architecture in one sentence?"},
        ],
    )
    print("[Cohere Chat]", response.message.content[0].text)


# ─── 2. EMBEDDINGS ────────────────────────────────────────────────────────────

def embeddings_demo():
    """
    Cohere embed-v3 is a top performer on the MTEB benchmark.
    input_type matters — it affects how embeddings are optimized:
      - "search_document"  : for passages you want to store/retrieve
      - "search_query"     : for the query you search with
      - "classification"   : for classification tasks
      - "clustering"       : for clustering tasks
    """
    documents = [
        "Snowflake is a cloud data warehouse with elastic scaling.",
        "Apache Kafka is a distributed event streaming platform.",
        "dbt transforms data in your warehouse using SQL.",
        "Airflow is a workflow orchestration tool for data pipelines.",
    ]
    query = "What tool orchestrates data workflows?"

    # Embed documents
    doc_response = co.embed(
        model=EMBED_MODEL,
        texts=documents,
        input_type="search_document",
        embedding_types=["float"],
    )
    doc_embeddings = doc_response.embeddings.float  # list of 1024-dim vectors

    # Embed query
    q_response = co.embed(
        model=EMBED_MODEL,
        texts=[query],
        input_type="search_query",
        embedding_types=["float"],
    )
    q_vec = q_response.embeddings.float[0]

    print(f"[Embeddings] {len(documents)} docs → {len(doc_embeddings[0])}-dim vectors each")
    print(f"[Query vec]  '{query[:50]}' → {len(q_vec)}-dim vector")

    return documents, query  # pass to rerank demo


# ─── 3. RERANK ────────────────────────────────────────────────────────────────

def rerank_demo(documents: list[str], query: str):
    """
    Rerank takes a query + list of candidate docs and returns them
    sorted by relevance. Use AFTER initial retrieval (vector search)
    to improve precision — this is the "R" in RAG pipelines.

    Think of it as: vector search gets candidates fast → reranker picks the best.
    """
    response = co.rerank(
        model=RERANK_MODEL,
        query=query,
        documents=documents,
        top_n=3,
    )
    print(f"\n[Rerank] Query: '{query}'")
    for result in response.results:
        doc = documents[result.index]
        print(f"  rank={result.index} score={result.relevance_score:.4f} | {doc[:60]}")


# ─── 4. RAG PIPELINE (sketch) ─────────────────────────────────────────────────

def rag_pipeline_sketch():
    """
    A minimal RAG pattern:
      1. Embed your knowledge base (once, store in vector DB)
      2. Embed the user query
      3. Retrieve top-K by cosine similarity
      4. Rerank the candidates
      5. Pass top results as context to the LLM

    In production: replace the in-memory cosine loop with Pinecone / Qdrant / pgvector.
    """
    import math

    def cosine_sim(a, b):
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x ** 2 for x in a))
        mag_b = math.sqrt(sum(x ** 2 for x in b))
        return dot / (mag_a * mag_b + 1e-9)

    knowledge_base = [
        "dbt (data build tool) transforms raw data using SQL SELECT statements.",
        "Apache Airflow schedules and monitors workflows as DAGs.",
        "Snowflake auto-scales compute independently from storage.",
        "Delta Lake adds ACID transactions to data lake storage.",
    ]
    user_query = "How do I transform data in my warehouse?"

    # 1. Embed knowledge base
    kb_resp = co.embed(model=EMBED_MODEL, texts=knowledge_base,
                       input_type="search_document", embedding_types=["float"])
    kb_vecs = kb_resp.embeddings.float

    # 2. Embed query
    q_resp = co.embed(model=EMBED_MODEL, texts=[user_query],
                      input_type="search_query", embedding_types=["float"])
    q_vec = q_resp.embeddings.float[0]

    # 3. Retrieve top-2 by cosine similarity
    scored = [(cosine_sim(q_vec, v), doc) for v, doc in zip(kb_vecs, knowledge_base)]
    top2 = sorted(scored, reverse=True)[:2]
    context = "\n".join(f"- {doc}" for _, doc in top2)

    # 4. Generate grounded answer
    response = co.chat(
        model="command-r-08-2024",
        messages=[
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {user_query}",
            }
        ],
    )
    print("\n[RAG Answer]", response.message.content[0].text)


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  Cohere API Demo")
    print("=" * 50 + "\n")

    basic_chat()
    print()
    docs, query = embeddings_demo()
    rerank_demo(docs, query)
    rag_pipeline_sketch()
