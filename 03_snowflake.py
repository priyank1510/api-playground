"""
Snowflake Connector Demo
=========================
Snowflake is a cloud data warehouse built for analytics at scale.
Key features: elastic compute, zero-copy cloning, time travel, data sharing.

Concepts covered:
  1. Connection setup (connector vs SQLAlchemy)
  2. Execute DDL — create databases, schemas, tables
  3. DML — insert, update, delete
  4. Query patterns — SELECT, aggregation, window functions
  5. Bulk loading with PUT + COPY INTO (the Snowflake way to load data)
  6. Time travel (query historical data)
  7. Warehouse management (scale up/down)
  8. Cursor patterns — fetchone, fetchmany, fetchall

Free trial: https://signup.snowflake.com/
Docs: https://docs.snowflake.com/en/developer-guide/python-connector/python-connector
"""

import os
import csv
import tempfile
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()

conn_params = {
    "account":   os.getenv("SNOWFLAKE_ACCOUNT"),    # e.g. xy12345.us-east-1
    "user":      os.getenv("SNOWFLAKE_USER"),
    "password":  os.getenv("SNOWFLAKE_PASSWORD"),
    "database":  os.getenv("SNOWFLAKE_DATABASE"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE"),
    "schema":    os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC"),
}


def get_connection():
    """Create a Snowflake connection. Always use context manager or close() explicitly."""
    try:
        conn = snowflake.connector.connect(**conn_params)
        print(f"[Snowflake] Connected ✅  account={conn_params['account']}")
        return conn
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return None


# ─── 1. BASIC QUERY ───────────────────────────────────────────────────────────

def basic_query():
    """Execute a simple query and fetch results."""
    conn = get_connection()
    if not conn:
        return

    with conn.cursor() as cur:
        # Cursor.execute returns the cursor itself — chain .fetchall()
        cur.execute("SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE()")
        row = cur.fetchone()
        print(f"[Session] User={row[0]}  Role={row[1]}  Warehouse={row[2]}")

        # Column metadata
        cur.execute("SELECT 1 AS num, 'hello' AS str, CURRENT_TIMESTAMP() AS ts")
        print(f"[Columns] {[col[0] for col in cur.description]}")
        print(f"[Row]     {cur.fetchone()}")

    conn.close()


# ─── 2. CREATE TABLE + INSERT ─────────────────────────────────────────────────

def create_and_insert():
    """DDL + DML. Snowflake is case-insensitive by default (uppercases identifiers)."""
    conn = get_connection()
    if not conn:
        return

    with conn.cursor() as cur:
        # CREATE TABLE — idempotent with IF NOT EXISTS
        cur.execute("""
            CREATE TABLE IF NOT EXISTS job_postings (
                job_id      VARCHAR(50)    NOT NULL,
                company     VARCHAR(100),
                title       VARCHAR(200),
                location    VARCHAR(100),
                salary      NUMBER(10, 0),
                posted_at   TIMESTAMP_NTZ  DEFAULT CURRENT_TIMESTAMP(),
                PRIMARY KEY (job_id)
            )
        """)
        print("[DDL] Table created/verified")

        # Single INSERT
        cur.execute("""
            INSERT INTO job_postings (job_id, company, title, location, salary)
            VALUES (%s, %s, %s, %s, %s)
        """, ("job-001", "Google", "Data Engineer", "Boston, MA", 155000))

        # Executemany — batch insert (still one row at a time under the hood;
        # use COPY INTO for real bulk loading)
        rows = [
            ("job-002", "Meta",    "Analytics Engineer",  "New York, NY",  148000),
            ("job-003", "Amazon",  "Senior DE",           "Seattle, WA",   162000),
            ("job-004", "Databricks", "ML Engineer",      "Remote",        170000),
        ]
        cur.executemany("""
            INSERT INTO job_postings (job_id, company, title, location, salary)
            VALUES (%s, %s, %s, %s, %s)
        """, rows)

        conn.commit()
        print(f"[Insert] {1 + len(rows)} rows inserted")

    conn.close()


# ─── 3. ANALYTICAL QUERIES ────────────────────────────────────────────────────

def run_analytics():
    """Aggregations and window functions — where Snowflake shines."""
    conn = get_connection()
    if not conn:
        return

    with conn.cursor() as cur:
        # Aggregation
        cur.execute("""
            SELECT
                company,
                COUNT(*)                AS total_jobs,
                AVG(salary)             AS avg_salary,
                MIN(salary)             AS min_salary,
                MAX(salary)             AS max_salary
            FROM job_postings
            GROUP BY company
            ORDER BY avg_salary DESC
        """)
        print("\n[Aggregation] Jobs by company:")
        print(f"  {'Company':15} {'Jobs':>5} {'Avg Salary':>12} {'Min':>10} {'Max':>10}")
        for row in cur.fetchall():
            print(f"  {row[0]:15} {row[1]:>5} ${row[2]:>11,.0f} ${row[3]:>9,} ${row[4]:>9,}")

        # Window function — rank salaries within each company
        cur.execute("""
            SELECT
                company,
                title,
                salary,
                RANK() OVER (PARTITION BY company ORDER BY salary DESC) AS salary_rank
            FROM job_postings
            QUALIFY salary_rank = 1   -- Snowflake-specific: filter on window function result
        """)
        print("\n[Window] Top salary per company:")
        for row in cur.fetchall():
            print(f"  {row[0]:15} {row[1]:30} ${row[2]:,}  rank={row[3]}")

    conn.close()


# ─── 4. BULK LOAD — PUT + COPY INTO ───────────────────────────────────────────

def bulk_load_csv():
    """
    The Snowflake-native way to load large files:
      1. PUT  — stages a local file to a Snowflake internal stage
      2. COPY INTO — loads from the stage into the table (parallel, fast)

    For production: load from S3/GCS/Azure using external stages.
    """
    conn = get_connection()
    if not conn:
        return

    # Write sample CSV to a temp file
    rows = [
        ["job-005", "Stripe",   "Data Platform Engineer", "San Francisco, CA", 180000],
        ["job-006", "Airbnb",   "Data Scientist",          "Remote",            165000],
    ]
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)
        tmp_path = f.name

    with conn.cursor() as cur:
        # Stage the file (uploads to Snowflake's internal storage)
        cur.execute(f"PUT file://{tmp_path} @%job_postings OVERWRITE=TRUE AUTO_COMPRESS=TRUE")
        print("[PUT] File staged")

        # Load from stage into table
        cur.execute("""
            COPY INTO job_postings (job_id, company, title, location, salary)
            FROM @%job_postings
            FILE_FORMAT = (TYPE = CSV SKIP_HEADER = 0)
            ON_ERROR = CONTINUE
        """)
        result = cur.fetchone()
        print(f"[COPY INTO] Status={result[0]}  Loaded={result[3]} rows  Errors={result[5]}")

        conn.commit()

    conn.close()
    os.unlink(tmp_path)


# ─── 5. TIME TRAVEL ───────────────────────────────────────────────────────────

def time_travel_demo():
    """
    Snowflake keeps historical versions of data (default: 1 day, Enterprise: 90 days).
    Use AT or BEFORE clauses to query past states.
    """
    conn = get_connection()
    if not conn:
        return

    with conn.cursor() as cur:
        # Get a timestamp before we make changes
        cur.execute("SELECT CURRENT_TIMESTAMP()")
        before_ts = cur.fetchone()[0]

        # Make a destructive change
        cur.execute("DELETE FROM job_postings WHERE company = 'Stripe'")
        conn.commit()
        print("[Delete] Deleted Stripe jobs")

        # Query the table AS OF a past timestamp
        cur.execute(f"""
            SELECT company, title
            FROM job_postings AT (TIMESTAMP => '{before_ts}')
            WHERE company = 'Stripe'
        """)
        rows = cur.fetchall()
        print(f"[Time Travel] Stripe jobs before delete: {len(rows)}")
        for row in rows:
            print(f"  {row[0]}: {row[1]}")

        # UNDROP — restore accidentally dropped tables
        # cur.execute("DROP TABLE job_postings")
        # cur.execute("UNDROP TABLE job_postings")

    conn.close()


# ─── 6. WAREHOUSE MANAGEMENT ──────────────────────────────────────────────────

def warehouse_management():
    """
    Warehouses = compute clusters. Scale independently from storage.
    Auto-suspend saves cost when idle. Auto-resume wakes on demand.
    """
    conn = get_connection()
    if not conn:
        return

    warehouse = conn_params["warehouse"]
    with conn.cursor() as cur:
        # View current state
        cur.execute(f"SHOW WAREHOUSES LIKE '{warehouse}'")
        wh = cur.fetchone()
        if wh:
            print(f"[Warehouse] {wh[0]}  size={wh[3]}  state={wh[4]}")

        # Scale up for a heavy query
        cur.execute(f"ALTER WAREHOUSE {warehouse} SET WAREHOUSE_SIZE = 'MEDIUM'")
        # ... run heavy query ...
        # Scale back down
        cur.execute(f"ALTER WAREHOUSE {warehouse} SET WAREHOUSE_SIZE = 'X-SMALL'")
        cur.execute(f"ALTER WAREHOUSE {warehouse} SUSPEND")
        print(f"[Warehouse] Scaled back to X-SMALL and suspended")

    conn.close()


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  Snowflake Connector Demo")
    print("=" * 50 + "\n")

    if not conn_params["account"]:
        print("⚠️  SNOWFLAKE_ACCOUNT not set in .env — skipping demo")
    else:
        basic_query()
        print()
        create_and_insert()
        print()
        run_analytics()
        print()
        bulk_load_csv()
        print()
        time_travel_demo()
