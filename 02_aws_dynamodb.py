"""
AWS DynamoDB Demo (boto3)
=========================
DynamoDB is AWS's serverless NoSQL key-value and document database.
It shines at high-throughput, low-latency lookups — not complex queries.

Concepts covered:
  1. Table schema — partition key vs sort key
  2. CRUD: put_item / get_item / update_item / delete_item
  3. Query (efficient, uses index)
  4. Scan (full table — expensive, avoid in prod)
  5. Batch operations
  6. Conditional writes (optimistic locking pattern)
  7. DynamoDB data types

Key mental model:
  - Partition key (PK)  = "which shard am I on?" — always required for get/query
  - Sort key (SK)       = "within that shard, which record?" — enables range queries
  - Avoid scans; design table around your access patterns upfront.

Docs: https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/dynamodb.html
"""

import os
import boto3
from decimal import Decimal
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()

REGION     = os.getenv("AWS_REGION", "us-east-1")
TABLE_NAME = os.getenv("AWS_DYNAMODB_TABLE", "api-playground-jobs")

dynamodb = boto3.resource("dynamodb", region_name=REGION)
client   = boto3.client("dynamodb", region_name=REGION)
table    = dynamodb.Table(TABLE_NAME)


# ─── 1. CREATE TABLE (one-time setup) ─────────────────────────────────────────

def create_table_if_not_exists():
    """
    Table design: storing job postings
      PK = company (string)  — query all jobs at a company efficiently
      SK = job_id  (string)  — unique within the company partition
    
    BillingMode PAY_PER_REQUEST = serverless (no capacity to manage).
    """
    existing = [t.name for t in dynamodb.tables.all()]
    if TABLE_NAME in existing:
        print(f"[DynamoDB] Table '{TABLE_NAME}' already exists")
        return

    new_table = dynamodb.create_table(
        TableName=TABLE_NAME,
        KeySchema=[
            {"AttributeName": "company", "KeyType": "HASH"},   # Partition key
            {"AttributeName": "job_id",  "KeyType": "RANGE"},  # Sort key
        ],
        AttributeDefinitions=[
            {"AttributeName": "company", "AttributeType": "S"},
            {"AttributeName": "job_id",  "AttributeType": "S"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    new_table.meta.client.get_waiter("table_exists").wait(TableName=TABLE_NAME)
    print(f"[DynamoDB] Table '{TABLE_NAME}' created ✅")


# ─── 2. PUT ITEM ──────────────────────────────────────────────────────────────

def put_item(company: str, job_id: str, title: str, location: str, salary: int | None = None):
    """
    Write a new item. Overwrites if PK+SK already exist.
    DynamoDB types: S (string), N (number), BOOL, L (list), M (map), SS (string set)
    Note: Use Decimal for floats/ints — Python float not supported natively.
    """
    item = {
        "company":  company,
        "job_id":   job_id,
        "title":    title,
        "location": location,
        "active":   True,
        "skills":   ["Python", "SQL"],  # List type
        "meta": {                        # Map type (nested object)
            "source": "api-playground",
            "version": 1,
        },
    }
    if salary:
        item["salary"] = Decimal(str(salary))  # Always use Decimal for numbers

    table.put_item(Item=item)
    print(f"[Put] {company} / {job_id}: {title}")


# ─── 3. GET ITEM ──────────────────────────────────────────────────────────────

def get_item(company: str, job_id: str):
    """
    Exact key lookup — O(1), fastest DynamoDB operation.
    Always returns the item if found, None otherwise.
    """
    response = table.get_item(Key={"company": company, "job_id": job_id})
    item = response.get("Item")
    if item:
        print(f"[Get] {company}/{job_id}: {item['title']} @ {item['location']}")
    else:
        print(f"[Get] Not found: {company}/{job_id}")
    return item


# ─── 4. UPDATE ITEM ───────────────────────────────────────────────────────────

def update_item(company: str, job_id: str, new_title: str, increment_version: bool = True):
    """
    Update specific attributes without rewriting the whole item.
    SET = set a value  |  ADD = increment number  |  REMOVE = delete attribute
    ExpressionAttributeNames: needed when attribute name is a reserved word.
    """
    update_expr = "SET #t = :title"
    expr_attrs  = {":title": new_title}
    expr_names  = {"#t": "title"}

    if increment_version:
        update_expr += ", meta.#v = meta.#v + :one"
        expr_attrs[":one"] = Decimal("1")
        expr_names["#v"]   = "version"

    response = table.update_item(
        Key={"company": company, "job_id": job_id},
        UpdateExpression=update_expr,
        ExpressionAttributeValues=expr_attrs,
        ExpressionAttributeNames=expr_names,
        ReturnValues="UPDATED_NEW",   # Return only the changed attributes
    )
    print(f"[Update] {company}/{job_id} → {response['Attributes']}")


# ─── 5. CONDITIONAL WRITE ─────────────────────────────────────────────────────

def conditional_update(company: str, job_id: str, expected_version: int, new_salary: int):
    """
    Optimistic locking: only update if the version matches what we read.
    Prevents lost updates in concurrent environments.
    Raises ConditionalCheckFailedException if condition fails.
    """
    try:
        table.update_item(
            Key={"company": company, "job_id": job_id},
            UpdateExpression="SET salary = :s",
            ConditionExpression="meta.#v = :expected",
            ExpressionAttributeValues={
                ":s":        Decimal(str(new_salary)),
                ":expected": Decimal(str(expected_version)),
            },
            ExpressionAttributeNames={"#v": "version"},
        )
        print(f"[Conditional Update] Salary set to {new_salary}")
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            print("❌ Version mismatch — item was modified by another writer")
        else:
            raise


# ─── 6. QUERY (efficient) ─────────────────────────────────────────────────────

def query_by_company(company: str):
    """
    Query by partition key — retrieves all items in a partition.
    Add KeyConditionExpression on SK for range filtering (begins_with, between).
    This is the preferred read pattern — much cheaper than Scan.
    """
    response = table.query(
        KeyConditionExpression=boto3.dynamodb.conditions.Key("company").eq(company),
        # FilterExpression: applied AFTER retrieval (still reads all PK items)
        FilterExpression=boto3.dynamodb.conditions.Attr("active").eq(True),
    )
    items = response["Items"]
    print(f"[Query] {company}: {len(items)} active job(s)")
    for item in items:
        print(f"  {item['job_id']:15} {item['title']}")
    return items


# ─── 7. SCAN (full table — use sparingly) ─────────────────────────────────────

def scan_all(limit: int = 10):
    """
    Scan reads EVERY item — O(n). Use only for small tables or admin tasks.
    Always paginate via LastEvaluatedKey to avoid timeouts on large tables.
    """
    response = table.scan(Limit=limit)
    items    = response["Items"]
    print(f"[Scan] {len(items)} items (limited to {limit})")
    for item in items:
        print(f"  {item['company']:15} {item['job_id']:15} {item['title']}")

    # Pagination: keep scanning if there are more pages
    while "LastEvaluatedKey" in response:
        response = table.scan(Limit=limit, ExclusiveStartKey=response["LastEvaluatedKey"])
        # process response["Items"]...
        break  # Stop after first extra page for demo


# ─── 8. BATCH WRITE ───────────────────────────────────────────────────────────

def batch_write(items: list[dict]):
    """
    Write up to 25 items in a single API call (one round-trip).
    boto3 handles chunking automatically via batch_writer().
    """
    with table.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)
    print(f"[Batch Write] {len(items)} items written")


# ─── 9. DELETE ────────────────────────────────────────────────────────────────

def delete_item(company: str, job_id: str):
    table.delete_item(Key={"company": company, "job_id": job_id})
    print(f"[Delete] {company}/{job_id}")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  AWS DynamoDB Demo (boto3)")
    print("=" * 50 + "\n")

    create_table_if_not_exists()
    print()

    # Insert test records
    put_item("Google",    "swe-001", "Data Engineer",    "Boston, MA",   salary=160000)
    put_item("Google",    "swe-002", "ML Engineer",      "New York, NY", salary=175000)
    put_item("Amazon",    "de-001",  "Senior DE",        "Seattle, WA",  salary=155000)
    print()

    get_item("Google", "swe-001")
    print()

    update_item("Google", "swe-001", "Senior Data Engineer")
    get_item("Google", "swe-001")
    print()

    query_by_company("Google")
    print()

    scan_all(limit=5)
