"""
Google BigQuery Demo
====================
BigQuery is Google's serverless, column-oriented data warehouse.
It's built for analytics on massive datasets — queries across petabytes in seconds.

Concepts covered:
  1. Client setup (ADC vs service account key)
  2. Running queries — synchronous and async
  3. Query parameters (parameterized queries vs f-strings)
  4. Loading data — from GCS, from DataFrame, from local file
  5. Dataset and table management
  6. Partitioned and clustered tables (performance + cost)
  7. Reading query results into pandas

Free tier: 1TB queries/month, 10GB storage/month
Docs: https://cloud.google.com/bigquery/docs/reference/rest
"""

import os
from google.cloud import bigquery
from google.oauth2 import service_account
from dotenv import load_dotenv

load_dotenv()

PROJECT_ID = os.getenv("BIGQUERY_PROJECT_ID")
DATASET_ID = os.getenv("BIGQUERY_DATASET", "api_playground")
CREDS_PATH = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")


def get_client() -> bigquery.Client | None:
    """
    Two auth methods:
      A. Application Default Credentials (ADC): `gcloud auth application-default login`
         → No code change needed, works on GCP VMs automatically
      B. Service account JSON key: set GOOGLE_APPLICATION_CREDENTIALS path
    """
    try:
        if CREDS_PATH and os.path.exists(CREDS_PATH):
            credentials = service_account.Credentials.from_service_account_file(
                CREDS_PATH,
                scopes=["https://www.googleapis.com/auth/cloud-platform"],
            )
            client = bigquery.Client(project=PROJECT_ID, credentials=credentials)
        else:
            # Falls back to ADC
            client = bigquery.Client(project=PROJECT_ID)

        print(f"[BigQuery] Connected ✅  project={client.project}")
        return client
    except Exception as e:
        print(f"❌ BigQuery connection failed: {e}")
        return None


# ─── 1. CREATE DATASET AND TABLE ──────────────────────────────────────────────

def create_dataset(client: bigquery.Client):
    """Datasets are containers for tables — similar to a schema/database."""
    dataset_ref = f"{PROJECT_ID}.{DATASET_ID}"
    dataset     = bigquery.Dataset(dataset_ref)
    dataset.location = "US"   # Multi-region: US, EU | Region: us-central1, etc.

    dataset = client.create_dataset(dataset, exists_ok=True)
    print(f"[Dataset] {dataset.full_dataset_id} created/verified")
    return dataset


def create_partitioned_table(client: bigquery.Client):
    """
    Partitioned tables split data by date/timestamp — reduces bytes scanned.
    Clustered tables sort within partitions by column values — further reduces cost.
    Always partition + cluster tables you'll query repeatedly on time + dimension.
    """
    table_ref = f"{PROJECT_ID}.{DATASET_ID}.job_postings"
    schema = [
        bigquery.SchemaField("job_id",     "STRING",    mode="REQUIRED"),
        bigquery.SchemaField("company",    "STRING"),
        bigquery.SchemaField("title",      "STRING"),
        bigquery.SchemaField("location",   "STRING"),
        bigquery.SchemaField("salary",     "INTEGER"),
        bigquery.SchemaField("posted_at",  "TIMESTAMP"),
        bigquery.SchemaField("skills",     "STRING",    mode="REPEATED"),  # Array type
    ]

    table = bigquery.Table(table_ref, schema=schema)

    # Partition by posted_at day — queries filtering on date scan only relevant partitions
    table.time_partitioning = bigquery.TimePartitioning(
        type_=bigquery.TimePartitioningType.DAY,
        field="posted_at",
        expiration_ms=90 * 24 * 60 * 60 * 1000,  # Auto-delete after 90 days
    )

    # Cluster by company + location within each partition
    table.clustering_fields = ["company", "location"]

    table = client.create_table(table, exists_ok=True)
    print(f"[Table] {table.full_table_id} (partitioned by day, clustered by company+location)")
    return table


# ─── 2. INSERT ROWS ───────────────────────────────────────────────────────────

def insert_rows(client: bigquery.Client):
    """
    Streaming inserts: immediate availability, higher cost, no DML after.
    For batch loading, use load_table_from_* instead.
    """
    table_ref = f"{PROJECT_ID}.{DATASET_ID}.job_postings"
    rows = [
        {
            "job_id":    "bq-001",
            "company":   "Google",
            "title":     "Data Engineer",
            "location":  "Boston, MA",
            "salary":    160000,
            "posted_at": "2025-01-15T09:00:00Z",
            "skills":    ["Python", "SQL", "BigQuery", "Airflow"],
        },
        {
            "job_id":    "bq-002",
            "company":   "Meta",
            "title":     "Analytics Engineer",
            "location":  "New York, NY",
            "salary":    148000,
            "posted_at": "2025-01-16T10:00:00Z",
            "skills":    ["dbt", "SQL", "Python"],
        },
    ]
    errors = client.insert_rows_json(table_ref, rows)
    if errors:
        print(f"❌ Insert errors: {errors}")
    else:
        print(f"[Insert] {len(rows)} rows streamed")


# ─── 3. BASIC QUERY ───────────────────────────────────────────────────────────

def basic_query(client: bigquery.Client):
    """
    client.query() returns a QueryJob. Call .result() to wait for completion.
    BigQuery charges by bytes scanned — always SELECT specific columns.
    """
    query = f"""
        SELECT company, title, location, salary
        FROM `{PROJECT_ID}.{DATASET_ID}.job_postings`
        ORDER BY salary DESC
        LIMIT 10
    """
    job = client.query(query)
    rows = job.result()  # Waits for completion

    print(f"\n[Query] {job.total_bytes_processed / 1024:.1f} KB scanned")
    for row in rows:
        print(f"  {row.company:15} {row.title:30} {row.location:20} ${row.salary:,}")


# ─── 4. PARAMETERIZED QUERIES ─────────────────────────────────────────────────

def parameterized_query(client: bigquery.Client, min_salary: int = 150000):
    """
    ALWAYS use query parameters for user input — prevents SQL injection.
    Never build queries with f-strings from user data.
    """
    query = f"""
        SELECT company, AVG(salary) AS avg_salary, COUNT(*) AS jobs
        FROM `{PROJECT_ID}.{DATASET_ID}.job_postings`
        WHERE salary >= @min_salary
        GROUP BY company
        ORDER BY avg_salary DESC
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("min_salary", "INTEGER", min_salary),
        ]
    )
    job  = client.query(query, job_config=job_config)
    rows = job.result()

    print(f"\n[Parameterized] Companies with avg salary ≥ ${min_salary:,}:")
    for row in rows:
        print(f"  {row.company:15} avg=${row.avg_salary:,.0f}  jobs={row.jobs}")


# ─── 5. QUERY PUBLIC DATASETS ─────────────────────────────────────────────────

def query_public_dataset(client: bigquery.Client):
    """
    BigQuery hosts hundreds of public datasets — great for learning without setup.
    bigquery-public-data project contains census, GitHub, StackOverflow, COVID, etc.
    """
    query = """
        SELECT
            repo_name,
            COUNT(*) AS commit_count
        FROM `bigquery-public-data.github_repos.commits`
        WHERE ARRAY_LENGTH(repo_name) > 0
          AND author.date.seconds > UNIX_SECONDS(TIMESTAMP '2024-01-01')
        GROUP BY repo_name
        ORDER BY commit_count DESC
        LIMIT 10
    """
    job_config = bigquery.QueryJobConfig(
        # Dry run: check bytes scanned WITHOUT actually running the query
        dry_run=True,
        use_query_cache=False,
    )
    dry_job = client.query(query, job_config=job_config)
    gb_scanned = dry_job.total_bytes_processed / 1e9
    print(f"\n[Public Dataset] GitHub commits query would scan {gb_scanned:.1f} GB")
    print("  (Run with dry_run=False to get actual results)")


# ─── 6. LOAD FROM DATAFRAME ───────────────────────────────────────────────────

def load_from_dataframe(client: bigquery.Client):
    """
    Load a pandas DataFrame directly into BigQuery.
    Requires: pip install pandas pyarrow (or pandas-gbq)
    Use for medium-sized data; for large files use GCS + LOAD JOB.
    """
    try:
        import pandas as pd
        df = pd.DataFrame([
            {"job_id": "bq-df-001", "company": "Databricks", "title": "ML Engineer",
             "location": "Remote", "salary": 175000,
             "posted_at": pd.Timestamp("2025-01-17"), "skills": ["Spark", "MLflow"]},
        ])
        table_ref    = f"{PROJECT_ID}.{DATASET_ID}.job_postings"
        job_config   = bigquery.LoadJobConfig(
            write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
            schema_update_options=[bigquery.SchemaUpdateOption.ALLOW_FIELD_ADDITION],
        )
        job = client.load_table_from_dataframe(df, table_ref, job_config=job_config)
        job.result()
        print(f"[DataFrame Load] {len(df)} rows loaded")
    except ImportError:
        print("[Skip] pip install pandas pyarrow to enable DataFrame loading")


# ─── 7. ASYNC QUERY ───────────────────────────────────────────────────────────

def async_query(client: bigquery.Client):
    """
    Don't call .result() immediately — submit job and check later.
    Useful for long-running queries you don't want to block on.
    """
    query = f"SELECT COUNT(*) AS total FROM `{PROJECT_ID}.{DATASET_ID}.job_postings`"
    job = client.query(query)
    print(f"\n[Async] Job submitted: {job.job_id}")
    print(f"  State: {job.state}")  # RUNNING or PENDING

    result = job.result()  # Now we wait
    total = list(result)[0].total
    print(f"  State: {job.state}  Total rows: {total}")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  Google BigQuery Demo")
    print("=" * 50 + "\n")

    if not PROJECT_ID:
        print("⚠️  BIGQUERY_PROJECT_ID not set in .env — skipping demo")
    else:
        client = get_client()
        if client:
            create_dataset(client)
            create_partitioned_table(client)
            insert_rows(client)
            basic_query(client)
            parameterized_query(client, min_salary=150000)
            query_public_dataset(client)
            load_from_dataframe(client)
            async_query(client)
