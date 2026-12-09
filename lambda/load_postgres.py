"""Carga un Parquet procesado a RDS/PostgreSQL con upsert idempotente.

No se ejecuta en las pruebas automáticas (requiere una instancia RDS real).
Credenciales por variables de entorno: PGHOST, PGDATABASE, PGUSER, PGPASSWORD.
"""
import io

import boto3
import pandas as pd

UPSERT = """
INSERT INTO ventas (id, valor) VALUES (%(id)s, %(valor)s)
ON CONFLICT (id) DO UPDATE SET valor = EXCLUDED.valor, loaded_at = now()
"""


def load(bucket: str, key: str) -> int:
    import psycopg2  # import diferido: solo necesario cuando se usa RDS

    body = boto3.client("s3").get_object(Bucket=bucket, Key=key)["Body"].read()
    df = pd.read_parquet(io.BytesIO(body))
    with psycopg2.connect("") as conn, conn.cursor() as cur:  # usa variables PG*
        cur.executemany(UPSERT, df[["id", "valor"]].to_dict("records"))
    return len(df)
