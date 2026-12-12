<div align="center">

# 📊 Odoo ERP to Data Warehouse Analytics

### An End-to-End Batch & Incremental Data Engineering Platform Using Odoo ERP Data

**Odoo ERP (XML-RPC / Mock) → Python Ingestion → PostgreSQL (Bronze) → dbt (Silver / Gold) → Power BI**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Odoo](https://img.shields.io/badge/Odoo-ERP%20XML--RPC-714B67?style=for-the-badge&logo=odoo&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791?style=for-the-badge&logo=postgresql&logoColor=white)
![dbt Core](https://img.shields.io/badge/dbt%20Core-1.12.7-FF694B?style=for-the-badge&logo=dbt&logoColor=white)
![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-3.4.0-017CEE?style=for-the-badge&logo=apacheairflow&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker%20Compose-v2-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Dashboards-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)

</div>

---

## Project at a Glance

**Odoo ERP to Data Warehouse Analytics** is an end-to-end data engineering platform that extracts operational and master ERP records from **Odoo**, loads them into a centralized **PostgreSQL** data warehouse, transforms and validates them through **dbt** using the Medallion Architecture (`Bronze → Silver → Gold`), orchestrates workflows with **Apache Airflow**, and serves executive analytics in **Microsoft Power BI**.

The architecture deliberately uses **two ingestion patterns**:
* **Full / Reference Snapshot Ingestion:** Scheduled Python ingestion tasks retrieve master and reference records (such as chart of accounts, products, customers, and warehouses) and load complete snapshots into PostgreSQL `bronze` so that deleted or obsolete master entries do not persist inaccurately.
* **Incremental / Transactional Ingestion:** Watermark-driven Python extraction tasks track `write_date` state via `watermark_manager.py` and pull only newly created or updated transactional ERP records (`sale_order`, `purchase_order`, `account_move_line`, `stock_move`), avoiding heavy full-table scans on the production Odoo database.

Apache Airflow coordinates the extraction workflows, watermark updates, and downstream dbt model builds and data-quality tests.

---

## Project Highlights

| Metric | Project Configuration |
| :--- | :--- |
| **Core ERP Domains** | 4 (Sales, Purchasing, Inventory, Accounting) |
| **Ingestion Modes** | 2 (`live` Odoo XML-RPC & `mock` realistic data generator) |
| **Medallion Warehouse Layers** | 3 (`bronze`, `silver`, `gold`) |
| **Warehouse Modeling Paradigm** | Dimensional Star Schema (`Facts` & `Dimensions`) |
| **Orchestration Engine** | Apache Airflow (Containerized) |
| **Transformation & Testing** | dbt Core (`dbt run` + `dbt test`) |
| **BI & Analytics Layer** | Microsoft Power BI Executive Dashboards |

---

## Contents

- [Business Context](#business-context)
- [Data Domains and Sources](#data-domains-and-sources)
- [Architecture](#architecture)
- [Ingestion Design](#ingestion-design)
- [PostgreSQL and Data Architecture](#postgresql-and-data-architecture)
- [dbt Transformation and Modeling](#dbt-transformation-and-modeling)
- [Airflow Orchestration](#airflow-orchestration)
- [Data Quality and Testing](#data-quality-and-testing)
- [Power BI Dashboards](#power-bi-dashboards)
- [Deployment Environment](#deployment-environment)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Operational Commands](#operational-commands)
- [Security and Configuration](#security-and-configuration)
- [Author](#author)
- [License](#license)

---

## Business Context

Operational ERP systems like **Odoo** are optimized for high-concurrency OLTP transactions (creating sales orders, validating stock transfers, posting journal entries) rather than heavy historical analytical aggregations. Running complex BI queries directly against live Odoo PostgreSQL tables degrades ERP responsiveness and creates reporting bottlenecks.

This project addresses that engineering challenge by building a repeatable, containerized ELT pipeline that:
1. Extracts master and transactional records from Odoo via XML-RPC (or generates deterministic test payloads in `mock` mode).
2. Tracks incremental extraction state using a persistent watermark mechanism (`watermark_manager.py`).
3. Preserves raw ERP payloads in a centralized PostgreSQL `bronze` layer.
4. Cleanses, casts, deduplicates, and standardizes entities into a `silver` staging layer using **dbt**.
5. Models business-ready `Fact` and `Dimension` tables in the `gold` mart layer.
6. Orchestrates end-to-end execution and validation with **Apache Airflow**.
7. Exposes curated `gold` datasets to **Microsoft Power BI** for executive KPI tracking.

The result is a decoupled analytical data platform; it reads from Odoo safely without modifying operational ERP transactions.

---

## Data Domains and Sources

The platform integrates four primary Odoo ERP functional domains configured in `ingestion/config.yaml`:

| Data Domain | Odoo Models | Data Coverage |
| :--- | :--- | :--- |
| **Sales & CRM** | `sale.order`, `sale.order.line`, `res.partner` | Customer orders, order lines, quantities, unit prices, discounts, subtotals, and customer master data. |
| **Purchasing** | `purchase.order`, `purchase.order.line` | Vendor purchase orders, procurement lines, supplier lead times, and purchase costs. |
| **Inventory & Warehouse** | `stock.picking`, `stock.move`, `product.product`, `product.template` | Internal/incoming/outgoing transfers, stock movements, product catalog, and categories. |
| **Accounting & Finance** | `account.move`, `account.move.line`, `account.account` | Customer invoices, vendor bills, journal entries, debit/credit lines, and Chart of Accounts. |

### Configured Odoo Models & Ingestion Behavior

| Target Table (`bronze`) | Source Odoo Model | Load Pattern | Key Tracked Fields |
| :--- | :--- | :--- | :--- |
| `bronze.res_partner` | `res.partner` | Full / Incremental | `id`, `name`, `email`, `country_id`, `customer_rank`, `supplier_rank`, `write_date` |
| `bronze.product_product` | `product.product` | Full / Incremental | `id`, `default_code`, `name`, `categ_id`, `list_price`, `standard_price`, `write_date` |
| `bronze.account_account` | `account.account` | Full Snapshot | `id`, `code`, `name`, `account_type`, `reconcile`, `write_date` |
| `bronze.sale_order` | `sale.order` | Incremental (`write_date`) | `id`, `name`, `partner_id`, `date_order`, `state`, `amount_total`, `write_date` |
| `bronze.sale_order_line` | `sale.order.line` | Incremental (`write_date`) | `id`, `order_id`, `product_id`, `product_uom_qty`, `price_unit`, `price_subtotal`, `write_date` |
| `bronze.purchase_order` | `purchase.order` | Incremental (`write_date`) | `id`, `name`, `partner_id`, `date_order`, `state`, `amount_total`, `write_date` |
| `bronze.purchase_order_line` | `purchase.order.line` | Incremental (`write_date`) | `id`, `order_id`, `product_id`, `product_qty`, `price_unit`, `price_subtotal`, `write_date` |
| `bronze.account_move_line` | `account.move.line` | Incremental (`write_date`) | `id`, `move_id`, `account_id`, `partner_id`, `debit`, `credit`, `balance`, `date`, `write_date` |

---

## Architecture

The platform runs as a multi-container stack managed by **Docker Compose**. The diagram below illustrates the end-to-end data flow and responsibility boundaries between Python ingestion, PostgreSQL schemas, dbt Core, Apache Airflow, and Power BI.

```mermaid
flowchart LR
    subgraph SRC["1. Source System"]
        ODOO["🏢 Odoo ERP<br/>(Sales, Purchase, Inventory, Accounting)<br/>XML-RPC API / Mock Generator"]
    end

    subgraph ING["2. Ingestion & State Layer"]
        PY["🐍 odoo_extractor.py<br/>• Full Load (Master Data)<br/>• Incremental Load (write_date)"]
        WM["🔖 watermark_manager.py<br/>Last Extracted Timestamp Tracking"]
        PY <--> WM
    end

    subgraph DWH["3. PostgreSQL Data Warehouse"]
        direction TB
        BRZ[("🥉 bronze Schema<br/>Raw ERP Tables & Metadata")]
        SLV[("🥈 silver Schema<br/>Cleaned, Cast & Deduplicated")]
        GLD[("🥇 gold Schema<br/>Star Schema: Facts & Dims")]
        BRZ --> SLV --> GLD
    end

    subgraph ORCH["4. Orchestration & Quality"]
        AF["🌬️ Apache Airflow<br/>DAG Scheduling, Retries & Logging"]
        DBT["🧱 dbt Core<br/>SQL Transformations & Data Tests"]
    end

    subgraph BI["5. Analytics & BI"]
        PBI["📈 Microsoft Power BI<br/>Executive KPI Dashboards"]
    end

    ODOO -->|XML-RPC| PY
    PY -->|psycopg2 / SQLAlchemy| BRZ
    GLD --> PBI
    AF -.->|Triggers Ingestion| PY
    AF -.->|Triggers Build & Test| DBT
    DBT -.->|Transforms & Validates| DWH
```

### Architecture Responsibilities

| Component | Responsibility |
| :--- | :--- |
| **Odoo ERP (XML-RPC)** | Operational source system providing Sales, Purchasing, Inventory, and Accounting models via standard XML-RPC endpoints (`common` & `object`). |
| **Python Extractor (`odoo_extractor.py`)** | Reads model definitions from `config.yaml`, connects to Odoo (or generates synthetic records in `mock` mode), and loads batches into PostgreSQL `bronze`. |
| **Watermark Manager (`watermark_manager.py`)** | Persists and updates per-table high-watermarks (`write_date`) so subsequent runs fetch only delta records. |
| **PostgreSQL Data Warehouse** | Central analytical store initialized via `postgres_init/` and separated into `bronze`, `silver`, and `gold` schemas. |
| **dbt Core (`dbt_odoo_warehouse`)** | Executes modular SQL models (`staging` → `marts`) and automated schema/data quality tests against PostgreSQL. |
| **Apache Airflow** | Schedules and orchestrates the end-to-end ELT DAGs (`ingestion` → `dbt run` → `dbt test`) with retries and execution logging. |
| **Microsoft Power BI** | Connects directly to PostgreSQL `gold` fact and dimension tables for interactive executive reporting. |

---

## Ingestion Design

### 1. Metadata-Driven Configuration (`ingestion/config.yaml`)
All extracted Odoo models, target PostgreSQL table names, field mappings, and ingestion strategies are declaratively defined in `ingestion/config.yaml`, allowing new Odoo models to be onboarded without rewriting core extraction logic.

### 2. Incremental Watermark Extraction (`watermark_manager.py`)
1. Before querying Odoo, `odoo_extractor.py` queries `watermark_manager.py` for the last successful `write_date` of the target model.
2. Odoo XML-RPC `search_read` filters records using the domain `[['write_date', '>', last_watermark]]`.
3. Extracted batches are upserted/loaded into the `bronze` schema along with ingestion audit timestamps (`_ingested_at`).
4. Only after PostgreSQL commits the transaction does `watermark_manager.py` advance the watermark to the maximum `write_date` in the batch.

### 3. Live & Mock Execution Modes
* **`live` mode:** Authenticates against an actual Odoo instance using `ODOO_URL`, `ODOO_DB`, `ODOO_USERNAME`, and `ODOO_PASSWORD`.
* **`mock` mode:** Generates realistic, relationally consistent ERP datasets (`generate_mock_odoo_data()` & `add_extra_mock_data()`) covering sales, purchases, accounting journal lines, and master records—enabling full end-to-end pipeline testing without requiring a live Odoo server.

---

## PostgreSQL and Data Architecture

The data warehouse separates raw ingestion, cleansed staging, and analytical star-schema marts into three physical PostgreSQL schemas (bootstrapped via `postgres_init/`):

```text
PostgreSQL (odoo_dw)
│
├── bronze     Raw ingested Odoo tables + extraction audit columns
├── silver     dbt staging models (standardized types, renamed fields, deduplicated keys)
└── gold       dbt analytical marts (Star Schema: Fact & Dimension tables)
```

| Schema | Purpose | Main Producer / Consumer |
| :--- | :--- | :--- |
| **`bronze`** | Stores raw records extracted from Odoo with source IDs, `write_date`, and `_ingested_at` metadata. | Python Ingestion (`odoo_extractor.py`) / dbt Staging |
| **`silver`** | Cleansed, type-cast, null-handled, and deduplicated ERP entities ready for dimensional joins. | dbt Core (`models/staging/`) |
| **`gold`** | Conformed business dimensions and transactional fact tables optimized for BI queries. | dbt Core (`models/marts/`) / Power BI |

---

## dbt Transformation and Modeling

The dbt project located in `dbt_odoo_warehouse/` transforms raw `bronze` tables into analytical models using the PostgreSQL adapter.

### Medallion Layer Mapping
* **`models/staging/` → `silver` schema:** Standardizes Odoo relational fields (extracting IDs and display names from Odoo many2one `[id, "Name"]` tuples), enforces numeric/date casting, and deduplicates incremental loads.
* **`models/marts/` → `gold` schema:** Builds dimensional Star Schema models joining cleansed staging entities.

### Core Analytical Models (`gold`)

| Model Name | Type | Grain / Analytical Purpose |
| :--- | :--- | :--- |
| `fact_sales` | Fact | One row per confirmed sales order line; tracks revenue, quantity sold, unit price, and discounts. |
| `fact_purchases` | Fact | One row per purchase order line; tracks procurement spend, ordered quantities, and vendor costs. |
| `fact_accounting_entries` | Fact | One row per posted journal item (`account_move_line`); tracks debit, credit, and net balance by account. |
| `dim_customers` | Dimension | Conformed customer attributes, contact details, and geographic segmentation. |
| `dim_vendors` | Dimension | Supplier profiles and procurement metadata. |
| `dim_products` | Dimension | Product SKU (`default_code`), category hierarchy, list price, and standard cost. |
| `dim_accounts` | Dimension | Chart of Accounts (`code`, `name`, `account_type`) for financial reporting. |
| `dim_date` | Dimension | Calendar attributes (year, quarter, month, week, fiscal periods) for time-intelligence analysis. |

---

## Airflow Orchestration

Apache Airflow orchestrates the pipeline via DAG definitions stored in `airflow/dags/`:

```text
[ extract_odoo_data ] ──▶ [ dbt_run_silver ] ──▶ [ dbt_run_gold ] ──▶ [ dbt_test_warehouse ]
```

### Workflow Responsibilities
1. **Extraction Task:** Executes `odoo_extractor.py` to pull full master snapshots and incremental transactional deltas into `bronze`.
2. **Silver Build (`dbt run --select staging`):** Materializes cleansed and deduplicated views/tables in `silver`.
3. **Gold Build (`dbt run --select marts`):** Updates analytical `Fact` and `Dimension` tables in `gold`.
4. **Data Quality Gate (`dbt test`):** Validates primary keys, foreign key relationships, and business rules; alerts on failure before downstream BI consumption.

---

## Data Quality and Testing

The project enforces data reliability across both ingestion and transformation stages:
* **Ingestion Schema & Watermark Validation:** Ensures incremental loads preserve idempotency and never advance watermarks on failed database commits.
* **dbt Schema Tests (`schema.yml`):**
  * `unique` and `not_null` assertions on all surrogate/business primary keys (`order_line_id`, `move_line_id`, `product_id`, `partner_id`, `account_id`).
  * `relationships` referential integrity checks ensuring every fact foreign key resolves to a valid record in `dim_products`, `dim_customers`, `dim_accounts`, and `dim_date`.
  * `accepted_values` checks on document states (`draft`, `sale`, `done`, `posted`).
* **Singular Financial & Business Rules Tests:** Custom SQL tests verifying accounting balance rules (`SUM(debit) = SUM(credit)` per posted journal entry) and non-negative quantities/prices.

---

## Power BI Dashboards

**Microsoft Power BI** connects directly to the PostgreSQL `gold` schema to deliver interactive executive reporting across ERP domains:

| Report Page | Analytical Focus |
| :--- | :--- |
| **Executive Overview** | High-level Revenue, Gross Margin, Total Procurement Spend, Net Cash/Receivables, and MoM growth KPIs. |
| **Sales & Revenue Analytics** | Revenue trends over time, top-performing products, customer concentration, and order fulfillment status. |
| **Purchasing & Vendor Spend** | Procurement volume by supplier, unit cost trends, and purchase order cycle tracking. |
| **Financial & General Ledger** | P&L breakdown, Trial Balance movements (`Debit` vs. `Credit`), and expense distribution by Chart of Accounts. |

---

## Deployment Environment

The entire platform is containerized using **Docker** and **Docker Compose** (`Dockerfile` + `docker-compose.yml`), ensuring identical execution across local development machines and cloud VMs:
* **PostgreSQL Service:** Persistent analytical warehouse (`bronze`, `silver`, `gold`) and Airflow metadata store, initialized automatically via `postgres_init/`.
* **Custom Airflow + dbt Image (`Dockerfile`):** Extends the official Apache Airflow image with `dbt-postgres`, `PyYAML`, `psycopg2-binary`, and project dependencies from `requirements.txt`.
* **Persistent Volumes:** Preserves warehouse tables, watermarks, and execution logs (`logs/`) across container restarts.

---

## Technology Stack

| Technology | Purpose |
| :--- | :--- |
| **Python 3.12** | Odoo XML-RPC extraction, mock data generation, and watermark state management |
| **Odoo XML-RPC API** | Programmatic extraction from Odoo ERP models |
| **PostgreSQL 17** | Centralized analytical Data Warehouse (`bronze`, `silver`, `gold`) |
| **dbt Core & `dbt-postgres`** | Modular SQL transformations, lineage documentation, and automated data tests |
| **Apache Airflow** | Workflow scheduling, dependency management, retries, and monitoring |
| **Docker & Docker Compose** | Containerized multi-service deployment |
| **Microsoft Power BI** | Executive KPI dashboards and Star Schema analytics |

---

## Repository Structure

```text
odoo-data-warehouse-analytics/
│
├── airflow/
│   └── dags/                      # Airflow DAG definitions orchestrating ELT & dbt tasks
│
├── dbt_odoo_warehouse/            # dbt project directory
│   ├── models/
│   │   ├── staging/               # Silver layer cleansing & standardization models
│   │   └── marts/                 # Gold layer Star Schema (Facts & Dimensions)
│   ├── tests/                     # Custom singular SQL data-quality tests
│   └── dbt_project.yml            # dbt project configuration
│
├── ingestion/
│   ├── config.yaml                # Declarative Odoo model & column mapping configuration
│   ├── odoo_extractor.py          # Main Odoo XML-RPC & Mock ingestion engine
│   └── watermark_manager.py       # Incremental extraction state & watermark persistence
│
├── postgres_init/                 # SQL initialization scripts for warehouse schemas
│
├── logs/                          # Airflow & ingestion runtime logs
│
├── .env                           # Local environment secrets (excluded via .gitignore)
├── .gitignore                     # Git ignore rules
├── Dockerfile                     # Custom Airflow + dbt container image definition
├── docker-compose.yml             # Multi-container orchestration setup
├── requirements.txt               # Python runtime dependencies
└── README.md                      # Project documentation
```

---

## Getting Started

### Prerequisites
* **Git**
* **Docker Engine** and **Docker Compose**
* *(Optional for Live Mode)* Access credentials to an **Odoo** instance (`URL`, `Database`, `Username`, `API Key / Password`)

### 1. Clone the Repository
```bash
git clone [https://github.com/mohsenkhalaf/odoo-data-warehouse-analytics.git](https://github.com/mohsenkhalaf/odoo-data-warehouse-analytics.git)
cd odoo-data-warehouse-analytics
```

### 2. Configure Environment Variables
Create a `.env` file in the root directory (excluded from Git via `.gitignore`):

```env
# Odoo Connection Settings (used in live mode)
ODOO_URL=[https://your-odoo-instance.com](https://your-odoo-instance.com)
ODOO_DB=your_odoo_db
ODOO_USERNAME=your_username
ODOO_PASSWORD=your_api_key_or_password
INGESTION_MODE=mock

# PostgreSQL Warehouse Settings
POSTGRES_USER=airflow
POSTGRES_PASSWORD=airflow
POSTGRES_DB=odoo_dw
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# Airflow Admin Credentials
_AIRFLOW_WWW_USER_USERNAME=airflow
_AIRFLOW_WWW_USER_PASSWORD=airflow
```

### 3. Build and Start Infrastructure
```bash
docker compose up -d --build
docker compose ps
```

### 4. Run Ingestion & dbt Transformations
You can trigger the DAG from the **Airflow UI** (`http://localhost:8080`) or execute the pipeline steps manually inside the container:

```bash
# 1. Run Odoo ingestion (live or mock mode)
docker compose exec -u airflow -w /opt/airflow/ingestion airflow-webserver python odoo_extractor.py

# 2. Execute dbt models (Silver & Gold)
docker compose exec -u airflow airflow-webserver dbt run --project-dir /opt/airflow/dbt_odoo_warehouse

# 3. Run dbt data quality tests
docker compose exec -u airflow airflow-webserver dbt test --project-dir /opt/airflow/dbt_odoo_warehouse
```

### 5. Connect Power BI
Open **Power BI Desktop**, select **Get Data → PostgreSQL database**, connect to `localhost:5432` (database `odoo_dw`), and load the tables under the **`gold`** schema to refresh the dashboards.

---

## Operational Commands

### Docker Compose Management
```bash
# Check running container status
docker compose ps

# Follow Airflow scheduler & webserver logs
docker compose logs -f airflow-scheduler airflow-webserver

# Follow PostgreSQL logs
docker compose logs -f postgres

# Stop containers while preserving persistent volumes
docker compose down
```
*(Avoid `docker compose down -v` unless you explicitly intend to wipe stored PostgreSQL warehouse data and watermarks).*

### dbt Operations
```bash
# Verify database connection and profile
docker compose exec -u airflow airflow-webserver dbt debug --project-dir /opt/airflow/dbt_odoo_warehouse

# Build all models and run all tests in one command
docker compose exec -u airflow airflow-webserver dbt build --project-dir /opt/airflow/dbt_odoo_warehouse
```

---

## Security and Configuration

* **Secrets Isolation:** `.env` and database/API credentials are excluded from version control via `.gitignore`. Never commit live Odoo API keys or PostgreSQL passwords.
* **Network Exposure:** Restrict PostgreSQL (`5432`) and Airflow Webserver (`8080`) ports to localhost or an authenticated private network in production deployments.
* **Persistent Storage:** Warehouse schemas (`bronze`, `silver`, `gold`) rely on named Docker volumes; always back up volumes before performing destructive container resets.

---

## Author

**Mohsen Khalaf Mohamed**  
*Odoo Functional Consultant & Data Engineer*  
* GitHub: [@mohsenkhalaf](https://github.com/mohsenkhalaf)

---

## License

This project is licensed for portfolio and educational demonstration purposes. Contact the author for commercial reuse or implementation inquiries.
