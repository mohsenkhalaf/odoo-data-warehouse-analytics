import os
import yaml
import xmlrpc.client
from datetime import datetime, timedelta
import random
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from watermark_manager import get_last_watermark, update_watermark

load_dotenv()


def get_dwh_engine():
    host = os.getenv("DWH_HOST", "localhost")
    port = os.getenv("DWH_PORT", "5433")
    db = os.getenv("DWH_DB", "odoo_dwh")
    user = os.getenv("DWH_USER", "dwh_admin")
    pwd = os.getenv("DWH_PASSWORD", "dwh_secret_password")
    return create_engine(f"postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{db}")


def flatten_many2one(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        if df[col].apply(lambda x: isinstance(x, (list, tuple)) and len(x) == 2).any():
            df[f"{col}_id"] = df[col].apply(lambda x: x[0] if isinstance(x, (list, tuple)) else None)
            df[f"{col}_name"] = df[col].apply(lambda x: x[1] if isinstance(x, (list, tuple)) else None)
            df.drop(columns=[col], inplace=True)
        elif df[col].apply(lambda x: x is False).any():
            df[col] = df[col].apply(lambda x: None if x is False else x)
    return df


def extract_live_odoo(odoo_model: str, fields: list, last_watermark: str) -> pd.DataFrame:
    url = os.getenv("ODOO_URL")
    db = os.getenv("ODOO_DB")
    username = os.getenv("ODOO_USERNAME")
    api_key = os.getenv("ODOO_API_KEY")

    common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
    uid = common.authenticate(db, username, api_key, {})
    if not uid:
        raise ConnectionError("Failed to authenticate with Odoo XML-RPC.")

    models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    domain = [["write_date", ">", last_watermark]]
    records = models.execute_kw(
        db, uid, api_key, odoo_model, "search_read", [domain], {"fields": fields}
    )
    if not records:
        return pd.DataFrame()
    df = pd.DataFrame(records)
    return flatten_many2one(df)


def generate_mock_odoo_data() -> dict:
    random.seed(42)
    now = datetime.utcnow()

    partners = pd.DataFrame([
        {"id": i, "name": f"Client Company {i}", "email": f"sales{i}@client.com",
         "city": random.choice(["Cairo", "Alexandria", "Giza", "Mansoura"]),
         "country_id_id": 65, "country_id_name": "Egypt",
         "customer_rank": 1, "supplier_rank": 0,
         "write_date": (now - timedelta(days=random.randint(1, 60))).strftime("%Y-%m-%d %H:%M:%S")}
        for i in range(1, 21)
    ])

    products = pd.DataFrame([
        {"id": i, "name": f"Industrial Product {i}", "default_code": f"SKU-{1000+i}",
         "categ_id_id": (i % 4) + 1, "categ_id_name": random.choice(["Raw Materials", "Finished Goods", "Spare Parts", "Packaging"]),
         "list_price": round(random.uniform(150, 1200), 2),
         "standard_price": round(random.uniform(80, 700), 2),
         "type": "consu",
         "write_date": (now - timedelta(days=random.randint(1, 60))).strftime("%Y-%m-%d %H:%M:%S")}
        for i in range(1, 31)
    ])

    orders, order_lines, moves, invoices = [], [], [], []
    line_id = 1
    for oid in range(1, 101):
        partner_id = random.randint(1, 20)
        order_dt = now - timedelta(days=random.randint(0, 90))
        state = random.choices(["sale", "done", "cancel"], weights=[0.7, 0.2, 0.1])[0]
        num_lines = random.randint(1, 4)
        untaxed = 0.0
        for _ in range(num_lines):
            prod = products.sample(1).iloc[0]
            qty = random.randint(1, 15)
            disc = random.choice([0.0, 5.0, 10.0])
            sub = round(qty * prod["list_price"] * (1 - disc / 100.0), 2)
            untaxed += sub
            order_lines.append({
                "id": line_id, "order_id_id": oid, "order_id_name": f"SO{oid:04d}",
                "product_id_id": int(prod["id"]), "product_id_name": prod["name"],
                "product_uom_qty": qty, "price_unit": prod["list_price"],
                "discount": disc, "price_subtotal": sub,
                "write_date": order_dt.strftime("%Y-%m-%d %H:%M:%S")
            })
            if state in ("sale", "done"):
                moves.append({
                    "id": line_id, "name": f"WH/OUT/{line_id:05d}",
                    "product_id_id": int(prod["id"]), "product_id_name": prod["name"],
                    "product_uom_qty": qty, "location_id_id": 8, "location_id_name": "WH/Stock",
                    "location_dest_id_id": 5, "location_dest_id_name": "Partner Locations/Customers",
                    "state": "done", "date": order_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "write_date": order_dt.strftime("%Y-%m-%d %H:%M:%S")
                })
            line_id += 1

        tax = round(untaxed * 0.14, 2)
        total = round(untaxed + tax, 2)
        orders.append({
            "id": oid, "name": f"SO{oid:04d}",
            "partner_id_id": partner_id, "partner_id_name": f"Client Company {partner_id}",
            "user_id_id": (oid % 5) + 1, "user_id_name": f"Sales Rep {(oid % 5) + 1}",
            "date_order": order_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "state": state, "amount_untaxed": round(untaxed, 2),
            "amount_tax": tax, "amount_total": total,
            "write_date": order_dt.strftime("%Y-%m-%d %H:%M:%S")
        })

        if state in ("sale", "done"):
            pay_state = random.choices(["paid", "not_paid", "partial"], weights=[0.6, 0.25, 0.15])[0]
            residual = 0.0 if pay_state == "paid" else (total if pay_state == "not_paid" else round(total * 0.4, 2))
            invoices.append({
                "id": oid, "name": f"INV/2026/{oid:05d}",
                "partner_id_id": partner_id, "partner_id_name": f"Client Company {partner_id}",
                "move_type": "out_invoice",
                "invoice_date": order_dt.strftime("%Y-%m-%d"),
                "invoice_date_due": (order_dt + timedelta(days=30)).strftime("%Y-%m-%d"),
                "state": "posted", "payment_state": pay_state,
                "amount_total": total, "amount_residual": residual,
                "write_date": order_dt.strftime("%Y-%m-%d %H:%M:%S")
            })

    return {
        "res_partner": partners,
        "product_product": products,
        "sale_order": pd.DataFrame(orders),
        "sale_order_line": pd.DataFrame(order_lines),
        "stock_move": pd.DataFrame(moves),
        "account_move": pd.DataFrame(invoices),
    }


def run_ingestion():
    mode = os.getenv("EXTRACTION_MODE", "mock").lower()
    engine = get_dwh_engine()

    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    mock_data = generate_mock_odoo_data() if mode == "mock" else {}

    for table_name, meta in config["models"].items():
        last_wm = get_last_watermark(engine, table_name)
        print(f"[{table_name}] Mode={mode} | Watermark>{last_wm}")

        if mode == "mock":
            df = mock_data.get(table_name, pd.DataFrame())
            if not df.empty:
                df = df[df["write_date"] > last_wm]
        else:
            df = extract_live_odoo(meta["odoo_model"], meta["fields"], last_wm)

        if df.empty:
            print(f"[{table_name}] No new records.")
            continue

        df["ingested_at"] = datetime.utcnow()
        # Upsert via staging table replacement + merge on id
        stg_table = f"_stg_{table_name}"
        df.to_sql(stg_table, engine, schema="bronze", if_exists="replace", index=False)

        cols = [f'"{c}"' for c in df.columns]
        update_cols = [f'"{c}" = EXCLUDED."{c}"' for c in df.columns if c != "id"]

        with engine.begin() as conn:
            conn.execute(text(f'CREATE TABLE IF NOT EXISTS bronze."{table_name}" (LIKE bronze."{stg_table}" INCLUDING ALL);'))
            conn.execute(text(f'ALTER TABLE bronze."{table_name}" DROP CONSTRAINT IF EXISTS pk_{table_name};'))
            conn.execute(text(f'DELETE FROM bronze."{table_name}" WHERE id IN (SELECT id FROM bronze."{stg_table}");'))
            conn.execute(text(f'INSERT INTO bronze."{table_name}" ({", ".join(cols)}) SELECT {", ".join(cols)} FROM bronze."{stg_table}";'))
            conn.execute(text(f'DROP TABLE bronze."{stg_table}";'))

        max_wd = df["write_date"].max()
        update_watermark(engine, table_name, str(max_wd))
        print(f"[{table_name}] Loaded {len(df)} rows. New watermark={max_wd}")


if __name__ == "__main__":
    run_ingestion()
