# 📊 Odoo ERP to Data Warehouse Analytics

An end-to-end **Batch & Incremental Data Engineering Pipeline** that extracts operational data from **Odoo ERP** (`Sales`, `Inventory`, `Accounting`, and `Master Data`), loads it into **PostgreSQL 17**, transforms it through **Bronze → Silver → Gold** layers using **dbt Core 1.12.7**, orchestrates workflows with **Apache Airflow**, and serves executive insights in **Microsoft Power BI**.

---

## ⚠️ Business Problem

* **Slow ERP Reporting on Large Data:** Heavy historical queries and cross-module aggregations impact live transactional performance.
* **Lack of Historical Margin Snapshots:** Operational tables reflect current states rather than periodic margin and valuation snapshots.
* **Fragmented Sales, Stock & Finance Views:** Sales, inventory valuation, and receivables require unified dimensional modeling for accurate decision-making.

---

## 💡 Proposed Solution

* **Decoupled ELT Warehouse Pipeline:** Separates analytical workloads from Odoo's operational database using Python ingestion and PostgreSQL schemas (`bronze`, `silver`, `gold`).
* **Orchestrated with Airflow & dbt:** Automates scheduled batch and incremental runs (`write_date` watermarks) alongside modular SQL transformations and automated data quality tests.
* **Executive Dashboards in Power BI:** Delivers clean reporting on gross margins, stock movements, and accounts receivable aging.

---

## 🏗️ System Architecture

1. **Odoo ERP Source (`XML-RPC` / `PostgreSQL`):** Extracts core models (`sale.order`, `sale.order.line`, `stock.move`, `account.move`, `product.product`, `res.partner`).
2. **Ingestion & Orchestration (`Python` + `Apache Airflow`):** Runs scheduled incremental extractions filtered by `write_date` watermarks.
3. **RAW / Bronze Layer (`PostgreSQL 17`):** Stores extracted records with ingestion metadata (`ingested_at`).
4. **Silver & Gold Layers (`dbt Core 1.12.7`):** Cleans and standardizes data in **Silver**, then builds a **Star Schema** (`fact_sales_lines`, `fact_inventory_moves`, `fact_ar_aging_snapshot`, `dim_product`, `dim_partner`, `dim_date`) in **Gold**.
5. **Analytics & BI (`Microsoft Power BI`):** Connects to Gold tables for dashboards and KPI reporting.

---

## 🚀 Quick Start

```bash
cp .env.example .env
docker-compose up -d
```

1. Open **Apache Airflow** at `http://localhost:8080` (user: `admin`, pass: `admin`).
2. Trigger `odoo_elt_pipeline` (runs in `mock` mode by default so you can test immediately without a live Odoo server).
3. Connect **Microsoft Power BI** to PostgreSQL (`localhost:5433`, database `odoo_dwh`, schema `gold`).
