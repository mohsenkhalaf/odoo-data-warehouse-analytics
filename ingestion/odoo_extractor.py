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

def add_extra_mock_data(data: dict) -> dict:
    """Adds account_account, account_move_line, purchase_order, purchase_order_line."""
    rng = random.Random(99)  # separate RNG so existing mock data stays unchanged
    now = datetime.utcnow()
    now_s = now.strftime("%Y-%m-%d %H:%M:%S")
    old_s = (now - timedelta(days=90)).strftime("%Y-%m-%d %H:%M:%S")
    products = data["product_product"]

    # ---------- account_account ----------
    accounts_def = [
        (1, "101001", "Cash and Bank", "asset_cash"),
        (2, "102001", "Accounts Receivable", "asset_receivable"),
        (3, "103001", "Inventory", "asset_current"),
        (4, "201001", "Accounts Payable", "liability_payable"),
        (5, "202001", "Tax Payable (VAT)", "liability_current"),
        (6, "400001", "Product Sales", "income"),
        (7, "400002", "Other Income", "income_other"),
        (8, "500001", "Cost of Goods Sold", "expense_direct_cost"),
        (9, "600001", "Salaries and Wages", "expense"),
        (10, "600002", "Rent", "expense"),
        (11, "600003", "Depreciation", "expense_depreciation"),
    ]
    accounts = pd.DataFrame([
        {"id": a, "code": c, "name": n, "account_type": t, "write_date": old_s}
        for a, c, n, t in accounts_def
    ])
    acc_name = {a: n for a, _, n, _ in accounts_def}

    # ---------- account_move_line (one balanced entry per sales invoice) ----------
    so = data["sale_order"].set_index("id")
    gl, lid = [], 1
    for _, inv in data["account_move"].iterrows():
        oid = int(inv["id"])
        untaxed = float(so.loc[oid, "amount_untaxed"])
        tax = float(so.loc[oid, "amount_tax"])
        total = float(inv["amount_total"])
        cogs = round(untaxed * 0.6, 2)
        pid = int(inv["partner_id_id"])
        entries = [
            (2, total, 0.0),      # Dr Receivable
            (6, 0.0, untaxed),    # Cr Sales
            (5, 0.0, tax),        # Cr VAT
            (8, cogs, 0.0),       # Dr COGS
            (3, 0.0, cogs),       # Cr Inventory
        ]
        for acc_id, debit, credit in entries:
            gl.append({
                "id": lid, "move_id_id": oid, "move_id_name": inv["name"],
                "account_id_id": acc_id, "account_id_name": acc_name[acc_id],
                "partner_id_id": pid, "partner_id_name": f"Client Company {pid}",
                "date": inv["invoice_date"], "debit": debit, "credit": credit,
                "write_date": inv["write_date"],
            })
            lid += 1
    move_lines = pd.DataFrame(gl)

    # ---------- suppliers (added to res_partner) ----------
    suppliers = pd.DataFrame([
        {"id": i, "name": f"Supplier Company {i}", "email": f"purchase{i}@supplier.com",
         "city": rng.choice(["Cairo", "Alexandria", "Giza", "10th of Ramadan"]),
         "country_id_id": 65, "country_id_name": "Egypt",
         "customer_rank": 0, "supplier_rank": 1, "write_date": now_s}
        for i in range(21, 31)
    ])
    data["res_partner"] = pd.concat([data["res_partner"], suppliers], ignore_index=True)

    # ---------- purchase_order + purchase_order_line ----------
    po, pol, pl_id = [], [], 1
    for poid in range(1, 61):
        sid = rng.randint(21, 30)
        dt = now - timedelta(days=rng.randint(0, 90))
        dt_s = dt.strftime("%Y-%m-%d %H:%M:%S")
        state = rng.choices(["purchase", "done", "cancel"], weights=[0.6, 0.3, 0.1])[0]
        untaxed = 0.0
        for _ in range(rng.randint(1, 4)):
            prod = products.iloc[rng.randint(0, len(products) - 1)]
            qty = rng.randint(5, 50)
            price = float(prod["standard_price"])
            sub = round(qty * price, 2)
            untaxed += sub
            pol.append({
                "id": pl_id, "order_id_id": poid, "order_id_name": f"PO{poid:04d}",
                "product_id_id": int(prod["id"]), "product_id_name": prod["name"],
                "product_qty": qty, "price_unit": price, "price_subtotal": sub,
                "write_date": dt_s,
            })
            pl_id += 1
        untaxed = round(untaxed, 2)
        tax = round(untaxed * 0.14, 2)
        po.append({
            "id": poid, "name": f"PO{poid:04d}",
            "partner_id_id": sid, "partner_id_name": f"Supplier Company {sid}",
            "date_order": dt_s, "state": state,
            "amount_untaxed": untaxed, "amount_tax": tax,
            "amount_total": round(untaxed + tax, 2), "write_date": dt_s,
        })

    data["account_account"] = accounts
    data["account_move_line"] = move_lines
    data["purchase_order"] = pd.DataFrame(po)
    data["purchase_order_line"] = pd.DataFrame(pol)
    return data

def run_ingestion():
    mode = os.getenv("EXTRACTION_MODE", "mock").lower()
    engine = get_dwh_engine()

    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    mock_data = add_extra_mock_data(generate_mock_odoo_data()) if mode == "mock" else {}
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
