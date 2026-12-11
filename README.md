<div align="center">

# 📊 Odoo ERP to Data Warehouse Analytics

### An End-to-End Batch & Incremental Data Engineering Pipeline Using Odoo ERP Data

**DEPI Round 5 · Microsoft Data Engineer Track**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Odoo](https://img.shields.io/badge/Odoo-ERP%20XML--RPC-714B67?style=for-the-badge&logo=odoo&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791?style=for-the-badge&logo=postgresql&logoColor=white)
![dbt Core](https://img.shields.io/badge/dbt%20Core-1.12.7-FF694B?style=for-the-badge&logo=dbt&logoColor=white)
![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-3.4.0-017CEE?style=for-the-badge&logo=apacheairflow&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker%20Compose-5.7.1-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Dashboards-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)

**Odoo ERP (XML-RPC) → Python Ingestion → PostgreSQL (Bronze) → dbt (Silver / Gold) → Power BI**

</div>

---

## Project at a Glance

**Odoo ERP to Data Warehouse Analytics** is an end-to-end data engineering platform that extracts operational ERP data (Sales, Inventory, Purchasing, and Accounting) from **Odoo**, loads it into a centralized **PostgreSQL** data warehouse, transforms and validates it with **dbt** following the Medallion Architecture (`Bronze → Silver → Gold`), orchestrates runs with **Apache Airflow**, and serves executive insights in **Microsoft Power BI**.

The pipeline uses **two ingestion patterns**:
* **Full / Reference Ingestion:** Scheduled Python ingestion tasks fetch master and reference entities (such as products, customers, warehouses, and chart of accounts) and load them into PostgreSQL `bronze`.
* **Incremental / Transactional Ingestion:** Incremental extraction pulls newly created or updated transactional records (`write_date`) from Odoo without burdening the operational ERP database.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    subgraph SRC["1. Source System"]
        ODOO["🏢 Odoo ERP<br/>(Sales, Stock, Purchase, Accounting)<br/>XML-RPC API"]
    end

    subgraph ING["2. Ingestion Layer"]
        PY["🐍 Python Extractors<br/>• Full Load (Master Data)<br/>• Incremental Load (write_date)"]
    end

    subgraph DWH["3. PostgreSQL Data Warehouse"]
        direction TB
        BRZ[("🥉 Bronze Schema<br/>Raw ERP Tables")]
        SLV[("🥈 Silver Schema<br/>Cleaned & Standardized")]
        GLD[("🥇 Gold Schema<br/>Star Schema: Facts & Dims")]
        BRZ --> SLV --> GLD
    end

    subgraph ORCH["4. Orchestration & Quality"]
        AF["🌬️ Apache Airflow<br/>DAG Scheduling & Retries"]
        DBT["🧱 dbt Core<br/>SQL Models & Data Tests"]
    end

    subgraph BI["5. Analytics & BI"]
        PBI["📈 Microsoft Power BI<br/>Executive KPI Dashboards"]
    end

    ODOO -->|XML-RPC| PY
    PY -->|psycopg2 / SQLAlchemy| BRZ
    GLD --> PBI
    AF -.->|Triggers| PY
    AF -.->|Triggers| DBT
    DBT -.->|Transforms & Tests| DWH
```

---

## ⚠️ Business Problem

* **Slow ERP Reporting on Large Data:** Running heavy analytical aggregations directly on transactional Odoo tables degrades live ERP performance.
* **Lack of Historical Snapshots:** Operational ERP tables reflect current states rather than clean historical audit and margin trends.
* **Fragmented Business Views:** Sales orders, stock moves, and accounting entries require unified dimensional modeling (`Fact` & `Dimension` tables) for executive reporting.

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Source System** | Odoo ERP | Operational Sales, Inventory, Purchase & Accounting records |
| **Ingestion** | Python (`xmlrpc.client`, `pandas`, `psycopg2`) | Full and incremental extraction & loading scripts |
| **Data Warehouse** | PostgreSQL | Multi-schema analytical warehouse (`bronze`, `silver`, `gold`) |
| **Transformation** | dbt Core | Modular SQL transformations, lineage & data quality tests |
| **Orchestration** | Apache Airflow | DAG scheduling, retries, logging & monitoring |
| **Containerization** | Docker & Docker Compose | Isolated, reproducible multi-container runtime |
| **BI & Analytics** | Microsoft Power BI | Executive dashboards & KPI reporting |

---

## 📂 Repository Structure

```text
odoo-data-warehouse-analytics/
├── airflow/
│   └── dags/                  # Airflow DAG definitions for scheduling ELT workflows
├── dbt_odoo_warehouse/        # dbt project (silver models, gold marts, schema tests)
├── ingestion/                 # Python extractors & loaders for Odoo models
├── postgres_init/             # Warehouse database & schema initialization scripts
├── logs/                      # Pipeline & Airflow execution logs
├── docker-compose.yml         # Multi-container orchestration setup
├── Dockerfile                 # Custom container image definition
├── requirements.txt           # Python dependencies
└── README.md                  # Project documentation
```

---

## 🚀 Getting Started

### 1. Prerequisites
* **Docker** and **Docker Compose** installed
* Access credentials for an **Odoo** instance (`URL`, `Database`, `Username`, `API Key / Password`)

### 2. Environment Configuration
Create a `.env` file in the project root directory (ignored by Git via `.gitignore`):

```env
ODOO_URL=[https://your-odoo-instance.com](https://your-odoo-instance.com)
ODOO_DB=your_odoo_db
ODOO_USERNAME=your_username
ODOO_PASSWORD=your_api_key_or_password

POSTGRES_USER=airflow
POSTGRES_PASSWORD=airflow
POSTGRES_DB=odoo_dw
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
```

### 3. Build, Start & Run
```bash
# 1. Start containers
docker-compose up -d --build

# 2. Run dbt models and tests
docker-compose exec airflow-webserver dbt run --project-dir /opt/airflow/dbt_odoo_warehouse
docker-compose exec airflow-webserver dbt test --project-dir /opt/airflow/dbt_odoo_warehouse
```

---

## 👤 Author

**Mohsen Khalaf Mohamed**  
*Odoo Functional Consultant & Data Engineer*  
* GitHub: [@mohsenkhalaf](https://github.com/mohsenkhalaf)
