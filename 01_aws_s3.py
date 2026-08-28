"""
AWS S3 Demo (boto3)
===================
S3 (Simple Storage Service) is the backbone of most data lake architectures.
If you've worked on any AWS data project, you've touched S3.

Concepts covered:
  1. Client vs Resource (two boto3 interfaces)
  2. List buckets and objects
  3. Upload / download / delete objects
  4. Presigned URLs (share private files temporarily)
  5. Upload from memory (BytesIO — no temp files)
  6. Object metadata and tagging
  7. Multipart upload (large files)

Setup:
  Option A: aws configure (sets ~/.aws/credentials)
  Option B: Set AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY in .env

Docs: https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html
"""

import os
import io
import json
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from dotenv import load_dotenv

load_dotenv()

BUCKET = os.getenv("AWS_S3_BUCKET", "my-api-playground-bucket")
REGION = os.getenv("AWS_REGION", "us-east-1")

# ─── Two ways to instantiate boto3 ────────────────────────────────────────────
# Client: low-level, 1:1 with AWS API, returns raw dicts
# Resource: high-level OOP wrappers (simpler for common ops)

s3_client   = boto3.client("s3", region_name=REGION)
s3_resource = boto3.resource("s3", region_name=REGION)


def _handle(fn):
    """Decorator-style wrapper for AWS error handling."""
    try:
        return fn()
    except NoCredentialsError:
        print("❌ No credentials. Run `aws configure` or set env vars.")
    except ClientError as e:
        code = e.response["Error"]["Code"]
        msg  = e.response["Error"]["Message"]
        print(f"❌ AWS {code}: {msg}")
    return None


# ─── 1. LIST BUCKETS ──────────────────────────────────────────────────────────

def list_buckets():
    """GET all S3 buckets in your account."""
    result = _handle(lambda: s3_client.list_buckets())
    if result:
        buckets = result.get("Buckets", [])
        print(f"[S3 Buckets] {len(buckets)} found:")
        for b in buckets:
            print(f"  {b['Name']:40} created: {b['CreationDate'].strftime('%Y-%m-%d')}")


# ─── 2. LIST OBJECTS IN A BUCKET ──────────────────────────────────────────────

def list_objects(prefix: str = ""):
    """
    List objects in a bucket. Use prefix to simulate folders.
    Response is paginated — use Paginator for large buckets.
    """
    paginator = s3_client.get_paginator("list_objects_v2")
    pages = paginator.paginate(Bucket=BUCKET, Prefix=prefix, PaginationConfig={"MaxItems": 20})

    print(f"[S3 Objects] Bucket: {BUCKET} | Prefix: '{prefix or '/'}'")
    total = 0
    for page in pages:
        for obj in page.get("Contents", []):
            size_kb = obj["Size"] / 1024
            print(f"  {obj['Key']:50} {size_kb:8.1f} KB  {obj['LastModified'].strftime('%Y-%m-%d')}")
            total += 1
    print(f"  Total: {total} objects")


# ─── 3. UPLOAD A FILE ─────────────────────────────────────────────────────────

def upload_file(local_path: str, s3_key: str):
    """
    Upload from local disk.
    ExtraArgs lets you set ACL, ContentType, metadata, encryption, etc.
    """
    result = _handle(lambda: s3_client.upload_file(
        Filename=local_path,
        Bucket=BUCKET,
        Key=s3_key,
        ExtraArgs={
            "ContentType": "application/json",
            "Metadata": {"source": "api-playground", "env": "dev"},
        },
    ))
    if result is not None:
        print(f"[Upload] {local_path} → s3://{BUCKET}/{s3_key}")


def upload_from_memory(data: dict | str, s3_key: str):
    """
    Upload directly from a Python object — no temp file needed.
    Essential for data pipelines that process in-memory DataFrames / JSON.
    """
    if isinstance(data, dict):
        data = json.dumps(data)

    buffer = io.BytesIO(data.encode("utf-8"))
    result = _handle(lambda: s3_client.upload_fileobj(buffer, BUCKET, s3_key))
    if result is not None:
        print(f"[Upload Memory] → s3://{BUCKET}/{s3_key}")


# ─── 4. DOWNLOAD ──────────────────────────────────────────────────────────────

def download_file(s3_key: str, local_path: str):
    """Download an object to local disk."""
    result = _handle(lambda: s3_client.download_file(BUCKET, s3_key, local_path))
    if result is not None:
        print(f"[Download] s3://{BUCKET}/{s3_key} → {local_path}")


def read_object_to_memory(s3_key: str) -> str | None:
    """Read an S3 object directly into memory (no disk write)."""
    result = _handle(lambda: s3_client.get_object(Bucket=BUCKET, Key=s3_key))
    if result:
        content = result["Body"].read().decode("utf-8")
        print(f"[Read] {s3_key}: {content[:100]}...")
        return content
    return None


# ─── 5. PRESIGNED URLs ────────────────────────────────────────────────────────

def generate_presigned_url(s3_key: str, expiry_seconds: int = 3600):
    """
    Generate a temporary public URL for a private object.
    Use case: share a file with a client without making bucket public.
    Expiry: 1 second to 7 days (604800 seconds).
    """
    url = _handle(lambda: s3_client.generate_presigned_url(
        "get_object",
        Params={"Bucket": BUCKET, "Key": s3_key},
        ExpiresIn=expiry_seconds,
    ))
    if url:
        print(f"[Presigned URL] Expires in {expiry_seconds}s:\n  {url[:80]}...")
    return url


def generate_presigned_post(s3_key: str, max_size_mb: int = 10):
    """
    Generate a presigned POST for direct browser upload (bypasses your server).
    Returns: url + fields → use in a multipart/form-data POST request.
    """
    result = _handle(lambda: s3_client.generate_presigned_post(
        Bucket=BUCKET,
        Key=s3_key,
        Conditions=[["content-length-range", 0, max_size_mb * 1024 * 1024]],
        ExpiresIn=300,
    ))
    if result:
        print(f"[Presigned POST] URL: {result['url']}")
        print(f"  Fields: {list(result['fields'].keys())}")
    return result


# ─── 6. DELETE ────────────────────────────────────────────────────────────────

def delete_object(s3_key: str):
    result = _handle(lambda: s3_client.delete_object(Bucket=BUCKET, Key=s3_key))
    if result is not None:
        print(f"[Delete] s3://{BUCKET}/{s3_key}")


def delete_many(s3_keys: list[str]):
    """Batch delete — up to 1000 objects per call."""
    objects = [{"Key": key} for key in s3_keys]
    result = _handle(lambda: s3_client.delete_objects(
        Bucket=BUCKET,
        Delete={"Objects": objects, "Quiet": False},
    ))
    if result:
        deleted = result.get("Deleted", [])
        print(f"[Batch Delete] Deleted {len(deleted)} objects")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  AWS S3 Demo (boto3)")
    print("=" * 50 + "\n")

    list_buckets()
    print()

    # Write a temp file and upload it
    import tempfile
    sample_data = {"project": "api-playground", "api": "s3", "status": "ok"}

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(sample_data, f)
        tmp_path = f.name

    upload_file(tmp_path, "demos/sample.json")
    upload_from_memory({"source": "in-memory upload"}, "demos/memory_upload.json")

    list_objects("demos/")
    print()

    read_object_to_memory("demos/sample.json")
    print()

    generate_presigned_url("demos/sample.json", expiry_seconds=900)
    print()

    # Cleanup
    # delete_many(["demos/sample.json", "demos/memory_upload.json"])

    os.unlink(tmp_path)
