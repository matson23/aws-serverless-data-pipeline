-- Esquema de ejemplo para cargar los Parquet procesados en Amazon RDS (PostgreSQL).
CREATE TABLE IF NOT EXISTS ventas (
    id         INTEGER PRIMARY KEY,
    valor      NUMERIC(14, 2) NOT NULL,
    loaded_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Carga idempotente (upsert): reejecutar el pipeline no duplica registros.
INSERT INTO ventas (id, valor)
VALUES (%(id)s, %(valor)s)
ON CONFLICT (id) DO UPDATE
SET valor = EXCLUDED.valor,
    loaded_at = now();
