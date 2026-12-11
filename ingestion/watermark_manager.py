from datetime import datetime
from sqlalchemy import text


def get_last_watermark(engine, model_name: str, default: str = "2000-01-01 00:00:00") -> str:
    query = text("SELECT last_write_date FROM bronze.etl_watermarks WHERE model_name = :model")
    with engine.connect() as conn:
        result = conn.execute(query, {"model": model_name}).scalar()
        if result:
            return result.strftime("%Y-%m-%d %H:%M:%S")
    return default


def update_watermark(engine, model_name: str, new_write_date: str):
    query = text("""
        INSERT INTO bronze.etl_watermarks (model_name, last_write_date, updated_at)
        VALUES (:model, :lwd, CURRENT_TIMESTAMP)
        ON CONFLICT (model_name)
        DO UPDATE SET last_write_date = EXCLUDED.last_write_date, updated_at = CURRENT_TIMESTAMP;
    """)
    with engine.begin() as conn:
        conn.execute(query, {"model": model_name, "lwd": new_write_date})
