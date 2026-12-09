"""Lambda disparada por S3: CSV crudo -> limpieza con pandas -> Parquet en S3 -> resumen en DynamoDB.

Variables de entorno:
    PROCESSED_PREFIX  prefijo de salida en el mismo bucket (por defecto "processed/")
    SUMMARY_TABLE     tabla DynamoDB para el resumen por archivo (por defecto "pipeline_runs")
"""
import io
import os
import urllib.parse
from datetime import datetime, timezone

import boto3
import pandas as pd

PROCESSED_PREFIX = os.environ.get("PROCESSED_PREFIX", "processed/")
SUMMARY_TABLE = os.environ.get("SUMMARY_TABLE", "pipeline_runs")


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Elimina duplicados exactos y filas sin llave; devuelve el DataFrame y métricas de calidad."""
    stats = {"filas_entrada": len(df)}
    df = df.drop_duplicates()
    stats["duplicados_eliminados"] = stats["filas_entrada"] - len(df)
    before = len(df)
    df = df.dropna(subset=[df.columns[0]])
    stats["filas_sin_llave_eliminadas"] = before - len(df)
    stats["filas_salida"] = len(df)
    return df, stats


def handler(event, context=None):
    s3 = boto3.client("s3")
    table = boto3.resource("dynamodb").Table(SUMMARY_TABLE)
    results = []

    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        body = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
        df, stats = clean(pd.read_csv(io.BytesIO(body)))

        out_key = f"{PROCESSED_PREFIX}{os.path.splitext(os.path.basename(key))[0]}.parquet"
        buf = io.BytesIO()
        df.to_parquet(buf, index=False)
        s3.put_object(Bucket=bucket, Key=out_key, Body=buf.getvalue())

        item = {
            "source_key": key,
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "output_key": out_key,
            **{k: int(v) for k, v in stats.items()},
        }
        table.put_item(Item=item)
        results.append(item)

    return {"statusCode": 200, "processed": len(results), "items": results}
