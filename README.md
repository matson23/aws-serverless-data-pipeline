# Pipeline serverless en AWS (Lambda · S3 · Parquet · DynamoDB · RDS/PostgreSQL)

Función Lambda disparada por la llegada de un CSV a S3. Limpia los datos con pandas, escribe el resultado en formato Parquet y registra un resumen de calidad por archivo en DynamoDB. Incluye el esquema y la carga idempotente (upsert) hacia PostgreSQL en RDS.

## Flujo

```
S3 (raw/archivo.csv) -> Lambda handler -> S3 (processed/archivo.parquet)
                                       -> DynamoDB (resumen: filas, duplicados, nulos)
S3 (processed/*.parquet) -> load_postgres.py -> RDS PostgreSQL (INSERT ... ON CONFLICT)
```

## Pruebas

Las pruebas usan [moto](https://github.com/getmoto/moto) para simular S3 y DynamoDB, así que corren sin cuenta de AWS:

```bash
pip install -r requirements-dev.txt
pytest -q
```

La prueba valida la deduplicación, el descarte de filas sin llave, el archivo Parquet resultante y el registro en DynamoDB.

## Alcance y límites

- `handler.py` y sus pruebas están verificados localmente con moto.
- `load_postgres.py` y `sql/schema.sql` no se ejecutan en las pruebas porque requieren una instancia RDS real.
- Para desplegar en Lambda, pandas y pyarrow deben llegar como capa (por ejemplo la capa pública AWS SDK for pandas) o imagen de contenedor.
