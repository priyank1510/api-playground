# 🔌 API Playground

A hands-on reference project covering 13 APIs across three categories: **AI/LLM**, **REST**, and **Data/Cloud**. Each file is a standalone, runnable demo with inline learning notes.

Built to learn, reference quickly, and demonstrate API fluency on GitHub.

---

## 📂 Structure

```
api-playground/
├── ai_llm/
│   ├── 01_openai.py          ← Chat, Streaming, Embeddings, Function Calling
│   ├── 02_anthropic.py       ← Messages, Vision, Token Counting
│   ├── 03_groq.py            ← Fast Inference, Speed Benchmarking, Model Swap
│   ├── 04_cohere.py          ← Chat, Embeddings, Rerank, RAG Pipeline
│   └── 05_huggingface.py     ← Text Gen, Classification, Zero-Shot, Embeddings
├── rest_apis/
│   ├── 01_weather.py         ← Current Weather, Forecast, AQI
│   ├── 02_news.py            ← Headlines, Search, Sources, Pagination
│   ├── 03_github.py          ← User, Repos, Search, Stats, Link-Header Pagination
│   └── 04_nasa.py            ← APOD, Mars Rover, Asteroids, Space Weather
├── data_cloud/
│   ├── 01_aws_s3.py          ← Upload, Download, Presigned URLs, Batch Delete
│   ├── 02_aws_dynamodb.py    ← CRUD, Query vs Scan, Batch Write, Conditional Updates
│   ├── 03_snowflake.py       ← DDL, DML, COPY INTO, Window Functions, Time Travel
│   └── 04_bigquery.py        ← Queries, Params, Partitioning, DataFrame Load, Public Datasets
└── utils/
    └── helpers.py            ← timer, retry, cosine_similarity, cost estimate
```

---

## 🚀 Setup

```bash
git clone https://github.com/<your-username>/api-playground.git
cd api-playground

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Fill in the keys you have — each demo works independently
```

---

## 🔑 API Keys — Where to Get Them

| API | Free Tier | Sign Up |
|-----|-----------|---------|
| OpenAI | Pay-as-you-go (~$5 credit to start) | [platform.openai.com](https://platform.openai.com/api-keys) |
| Anthropic | Pay-as-you-go | [console.anthropic.com](https://console.anthropic.com/account/keys) |
| Groq | Free — 30 req/min | [console.groq.com](https://console.groq.com/keys) |
| Cohere | Free trial — 1000 calls/mo | [dashboard.cohere.com](https://dashboard.cohere.com/api-keys) |
| HuggingFace | Free serverless tier | [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) |
| OpenWeatherMap | 1000 calls/day free | [openweathermap.org/api](https://openweathermap.org/api) |
| NewsAPI | 100 req/day free | [newsapi.org/register](https://newsapi.org/register) |
| GitHub | No key needed (60 req/hr) | [github.com/settings/tokens](https://github.com/settings/tokens) (optional — raises to 5000 req/hr) |
| NASA | `DEMO_KEY` works out of the box | [api.nasa.gov](https://api.nasa.gov/) (optional — raises limit) |
| AWS (S3 + DynamoDB) | 12-month free tier | [aws.amazon.com/free](https://aws.amazon.com/free/) |
| Snowflake | 30-day free trial | [signup.snowflake.com](https://signup.snowflake.com/) |
| BigQuery | 1TB queries + 10GB storage/mo free | [console.cloud.google.com](https://console.cloud.google.com/) |

**Start here (no credit card, works in 5 min):** NASA (`DEMO_KEY`), GitHub (no token), Groq (free), HuggingFace (free)

---

## 🏃 Running Demos

```bash
# Run any demo directly
python ai_llm/01_openai.py
python rest_apis/04_nasa.py    # Works with no setup (DEMO_KEY)
python rest_apis/03_github.py  # Works without token

# Or import and call specific functions
python -c "from rest_apis.nasa import apod; apod('2024-07-04')"
```

---

## 📚 What Each File Teaches

### 🤖 AI / LLM

#### `01_openai.py` — OpenAI
| Concept | What it is |
|---------|-----------|
| Chat Completions | The core `messages` → `response` pattern; `system` + `user` roles |
| Streaming | `stream=True` → iterate chunks for real-time UX |
| Embeddings | Text → dense vector; foundation of semantic search and RAG |
| Function Calling | Model decides when/how to call your code; structured JSON args |
| Multi-turn | No built-in memory — you pass the full `messages` history each call |

#### `02_anthropic.py` — Claude
| Concept | What it is |
|---------|-----------|
| Messages API | `system` is a top-level kwarg, not a role — key structural difference |
| Streaming | Context manager pattern: `with client.messages.stream() as stream` |
| Vision | Pass images as `url` or `base64` inside a content list |
| Token Counting | Pre-flight cost check with `count_tokens` before sending |

#### `03_groq.py` — Groq
| Concept | What it is |
|---------|-----------|
| LPU Hardware | Custom chip for inference — much faster than standard GPU |
| OpenAI Compatibility | Same SDK shape — swap `client` and `model` name to migrate |
| Speed Benchmark | Measure tokens/second — Groq typically hits 500–800 TPS |
| Model Comparison | Llama-3, Mixtral, Gemma — swap with one variable |

#### `04_cohere.py` — Cohere
| Concept | What it is |
|---------|-----------|
| Embeddings v3 | `input_type` matters: `search_document` vs `search_query` |
| Rerank | Re-scores retrieved candidates by relevance — use after vector search |
| RAG Pipeline | embed → cosine similarity → rerank → generate (full pattern) |

#### `05_huggingface.py` — HuggingFace
| Concept | What it is |
|---------|-----------|
| Inference API | Run 500k+ open-source models via HTTP — no GPU needed |
| Zero-Shot | Classify into arbitrary labels with no fine-tuning |
| Cold Starts | Serverless = model may need to load; dedicated endpoints = always warm |

---

### 🌐 REST APIs

#### `01_weather.py` — OpenWeatherMap
| Concept | What it is |
|---------|-----------|
| Query parameters | `?q=Boston&units=metric&appid=...` — standard REST pattern |
| Response parsing | Nested JSON: `data['main']['temp']`, `data['weather'][0]['description']` |
| HTTP error codes | 200=OK, 401=bad key, 404=not found, 429=rate limited |
| Timestamp conversion | `datetime.fromtimestamp(unix_ts)` for sunrise/sunset |

#### `02_news.py` — NewsAPI
| Concept | What it is |
|---------|-----------|
| Auth via header | `X-Api-Key: ...` vs `?apiKey=...` — two common patterns |
| Date filtering | `from=YYYY-MM-DD` for time-bounded search |
| Pagination | `page` + `pageSize` — calculate `ceil(total/pageSize)` for pages |
| Sort options | `relevancy` vs `popularity` vs `publishedAt` |

#### `03_github.py` — GitHub
| Concept | What it is |
|---------|-----------|
| Rate limits | Inspect `X-RateLimit-Remaining` header; `GET /rate_limit` |
| Search qualifiers | `language:python stars:>100 pushed:>2024-01-01` |
| Link header pagination | GitHub returns `Link: <url>; rel="next"` instead of next_url in body |
| API versioning | `X-GitHub-Api-Version: 2022-11-28` header pins the version |

#### `04_nasa.py` — NASA
| Concept | What it is |
|---------|-----------|
| DEMO_KEY | Special key that works without signup (rate-limited) |
| Date range params | `start_date` + `end_date` for bulk historical data |
| Nested JSON | Mars rover photos nested in `data["photos"][n]["img_src"]` |
| Multiple endpoints | Same base URL, different paths: `/planetary/apod`, `/neo/rest/v1/feed` |

---

### ☁️ Data / Cloud

#### `01_aws_s3.py` — AWS S3
| Concept | What it is |
|---------|-----------|
| Client vs Resource | `client` = low-level dict responses; `resource` = OOP wrappers |
| Paginator | Handles S3's 1000-object-per-page limit automatically |
| BytesIO upload | Upload from memory — no temp files; essential for data pipelines |
| Presigned URLs | Temporary public access to private objects; set expiry in seconds |
| Presigned POST | Browser uploads directly to S3 bypassing your server |

#### `02_aws_dynamodb.py` — DynamoDB
| Concept | What it is |
|---------|-----------|
| PK + SK | Partition key = shard router; Sort key = range within partition |
| Query vs Scan | Query = efficient (uses index); Scan = reads everything (avoid) |
| Conditional writes | `ConditionExpression` for optimistic locking — prevents lost updates |
| Batch writer | Up to 25 items per round-trip; boto3 handles chunking |
| Reserved words | Use `ExpressionAttributeNames` when attribute = reserved keyword (e.g., `name`) |

#### `03_snowflake.py` — Snowflake
| Concept | What it is |
|---------|-----------|
| PUT + COPY INTO | Stage file → load into table; the native bulk load pattern |
| Window functions | `RANK() OVER (PARTITION BY ... ORDER BY ...)` + `QUALIFY` |
| Time Travel | `AT (TIMESTAMP => '...')` queries historical data; UNDROP for recovery |
| Warehouse scaling | ALTER WAREHOUSE SIZE → elastic compute separate from storage |
| Decimal type | Use `Decimal` for all numbers in Python connector — no raw `float` |

#### `04_bigquery.py` — BigQuery
| Concept | What it is |
|---------|-----------|
| ADC vs service account | `gcloud auth` for local dev; service account JSON for production |
| Dry run | Estimate bytes scanned before running — avoid surprise costs |
| Parameterized queries | `@param_name` + `QueryJobConfig` — always use for user input |
| Partitioned tables | Splits by date column; queries only scan relevant partitions |
| Clustered tables | Sorts within partitions by column(s); further reduces scan cost |
| Public datasets | `bigquery-public-data.*` — free data to practice on |

---

## 🔑 Key Concepts to Know

### Authentication patterns
```
API Key in header:       Authorization: Bearer <key>     (OpenAI, Anthropic, GitHub)
API Key as query param:  ?api_key=<key>                  (NASA, OpenWeatherMap)
AWS Signature v4:        boto3 handles this automatically
OAuth 2.0:               Service account JSON / gcloud auth (BigQuery)
```

### Common HTTP status codes
```
200 OK           — success
201 Created      — resource created
400 Bad Request  — your request is malformed
401 Unauthorized — bad or missing API key
403 Forbidden    — authenticated but not allowed
404 Not Found    — resource doesn't exist
429 Too Many Requests — rate limited; back off
500 Server Error — their problem, not yours; retry with backoff
```

### Pagination patterns
```
Offset:  ?page=2&per_page=100        (NewsAPI, GitHub)
Cursor:  ?after=<token>              (more scalable for large datasets)
Link header: Link: <url>; rel="next" (GitHub)
LastEvaluatedKey: DynamoDB           (next page starts where last ended)
```

---

## 🗺️ Suggested Learning Order

1. **`04_nasa.py`** — No setup. Learn GET requests and JSON parsing.
2. **`03_github.py`** — No auth needed. Learn headers, pagination, search.
3. **`01_openai.py`** — Core LLM patterns. Most transferable skills.
4. **`01_weather.py`** — Clean REST patterns. Good error handling examples.
5. **`04_cohere.py`** — Embeddings + rerank. Core RAG components.
6. **`02_anthropic.py`** — Compare with OpenAI. See SDK differences.
7. **`01_aws_s3.py`** — Foundational cloud storage.
8. **`02_aws_dynamodb.py`** — NoSQL patterns. Think in access patterns.
9. **`03_snowflake.py`** — Cloud DWH. Great for data engineering roles.
10. **`04_bigquery.py`** — Column-store analytics. Learn partitioning.

---

## 📌 Tips

- **Start small** — run one function at a time, not the whole file
- **Read the comments** — each function explains the *why*, not just the *how*
- **Check rate limits first** — `check_rate_limit()` in GitHub, dry runs in BigQuery
- **Use `.env`** — never hardcode keys; never commit `.env` (it's in `.gitignore`)
- **Error messages are your friend** — AWS and Snowflake errors are very descriptive

---

*Built as a personal API reference and portfolio project.*
#   a p i - p l a y g r o u n d  
 