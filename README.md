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

**Odoo ERP to Data Warehouse Analytics** is an end-to-end data engineering platform that extracts operational ERP records (Sales, Inventory, Purchasing, and Accounting) from **Odoo**, loads them into a centralized **PostgreSQL** data warehouse, transforms and validates them through **dbt** using the Medallion Architecture (`Bronze → Silver → Gold`), orchestrates pipelines with **Apache Airflow**, and delivers executive analytics in **Microsoft Power BI**.

The architecture deliberately uses **two ingestion patterns**:
* **Full / Reference Ingestion:** Scheduled Python ingestion tasks retrieve master data and reference dimensions (products, customers, warehouses, chart of accounts) and load them into PostgreSQL `bronze`.
* **Incremental / Transactional Ingestion:** Watermark-based extraction pulls newly created or updated transactional records (`write_date`) from Odoo without overloading the production ERP database.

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
        DBT["🧱 dbt Core<br/>Transformations & Data Tests"]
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
