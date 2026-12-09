"""Prueba end-to-end del handler contra S3 y DynamoDB simulados con moto (sin cuenta AWS)."""
import io
import os
import sys
from pathlib import Path

import boto3
import pandas as pd
import pytest
from moto import mock_aws

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lambda"))

BUCKET = "portafolio-datos"


@pytest.fixture(autouse=True)
def aws_env(monkeypatch):
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(k, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")


@mock_aws
def test_handler_genera_parquet_y_resumen():
    import handler

    s3 = boto3.client("s3")
    s3.create_bucket(Bucket=BUCKET)
    ddb = boto3.resource("dynamodb")
    ddb.create_table(
        TableName="pipeline_runs",
        KeySchema=[{"AttributeName": "source_key", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "source_key", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )

    csv = "id,valor\n1,10\n1,10\n2,20\n,30\n"
    s3.put_object(Bucket=BUCKET, Key="raw/ventas.csv", Body=csv.encode())

    event = {"Records": [{"s3": {"bucket": {"name": BUCKET}, "object": {"key": "raw/ventas.csv"}}}]}
    result = handler.handler(event)

    assert result["processed"] == 1
    item = result["items"][0]
    assert item["duplicados_eliminados"] == 1
    assert item["filas_sin_llave_eliminadas"] == 1
    assert item["filas_salida"] == 2

    obj = s3.get_object(Bucket=BUCKET, Key="processed/ventas.parquet")["Body"].read()
    df = pd.read_parquet(io.BytesIO(obj))
    assert len(df) == 2

    saved = ddb.Table("pipeline_runs").get_item(Key={"source_key": "raw/ventas.csv"})["Item"]
    assert saved["filas_salida"] == 2
