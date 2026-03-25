# 🚀 Predictive Resource Allocation & Agentic Supply Chain Simulation

[![CI — Supply Chain Optimization](https://github.com/YOUR_USERNAME/supply-chain-optimization/actions/workflows/main.yml/badge.svg)](https://github.com/YOUR_USERNAME/supply-chain-optimization/actions)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](docker-compose.yml)
[![dbt](https://img.shields.io/badge/dbt-Core-FF694B.svg)](dbt_supply_chain/)

> **A comprehensive data analytics portfolio project** combining Python, SQL, dbt, Docker, CI/CD, linear programming, agent-based simulation, and interactive dashboards to solve a real-world supply chain optimization problem.

<!-- 🔗 **[Live Dashboard →](https://YOUR_USERNAME.github.io/supply-chain-optimization/dashboard/)** -->

---

## 📋 Table of Contents

- [Business Problem](#-business-problem)
- [Architecture](#-architecture)
- [Key Features](#-key-features)
- [Quick Start](#-quick-start)
- [Project Structure](#-project-structure)
- [Technical Deep Dive](#-technical-deep-dive)
- [Results](#-results)
- [Tech Stack](#-tech-stack)

---

## 💼 Business Problem

A global retailer faces **fluctuating shipping costs** and **warehouse capacity constraints**. This project builds a comprehensive optimization model to allocate a fixed shipping budget across two primary product lines, **maximizing total profit** while handling strict capacity limits.

**Objective:** Maximize Z = 5x₁ + 4x₂ subject to warehouse and budget constraints.

**Optimal Solution:** x₁ = 3.0, x₂ = 1.5, **Z* = $21.00** (proven via hand-coded Simplex method)

---

## 🏗 Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Data Ingest │────▶│   Database   │────▶│  dbt Core    │────▶│  Dashboard   │
│              │     │              │     │              │     │              │
│ ▪ Scraper    │     │ ▪ PostgreSQL │     │ ▪ Staging    │     │ ▪ Chart.js   │
│ ▪ FRED API   │     │ ▪ SQLite     │     │ ▪ Marts      │     │ ▪ Toggle     │
│ ▪ Static CSV │     │ ▪ Window Fns │     │ ▪ Tests      │     │ ▪ KPIs       │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
                            │                                        │
                     ┌──────┴──────┐                          ┌──────┴──────┐
                     │  Optimizer  │                          │  Simulation │
                     │             │                          │             │
                     │ ▪ Simplex   │                          │ ▪ Mesa ABM  │
                     │ ▪ scipy     │                          │ ▪ Port Strike│
                     │ ▪ Viz       │                          │ ▪ 3 Agents  │
                     └─────────────┘                          └─────────────┘
```

---

## ✨ Key Features

| Category | Implementation |
|---|---|
| **Data Engineering** | BeautifulSoup scraper + FRED API + static CSV fallback |
| **SQL Analytics** | Window functions: `AVG() OVER`, `RANK()`, `SUM() OVER`, `LAG()` |
| **dbt Core** | Staging + mart models, schema tests, seed data |
| **Optimization** | Hand-coded Simplex method with full mathematical documentation |
| **Simulation** | Mesa framework — SupplierAgent, FreightDriverAgent, WarehouseAgent |
| **Dashboard** | Interactive dark-mode dashboard with pre/post optimization toggle |
| **Executive Summary** | Dynamic narrative generated from analysis results |
| **CI/CD** | GitHub Actions running pytest on every push |
| **Docker** | One-command `docker-compose up` for full reproducibility |
| **Testing** | pytest suite: optimizer, database, simulation validation |
| **Logging** | Python `logging` module with structured `.log` file output |
| **Data Governance** | Full data dictionary + lineage map |

---

## 🚀 Quick Start

### Option 1: Docker (Recommended)
```bash
git clone https://github.com/YOUR_USERNAME/supply-chain-optimization.git
cd supply-chain-optimization
docker-compose up --build
```

### Option 2: Local Setup
```bash
# Clone and install
git clone https://github.com/YOUR_USERNAME/supply-chain-optimization.git
cd supply-chain-optimization
pip install -r requirements.txt

# Run the pipeline
python sql/04_sqlite_setup.py          # Create SQLite DB + seed data
python -m src.scraper                   # Scrape / generate freight data
python -m src.optimizer                 # Run Simplex solver
python -m src.simulation               # Run agent simulation
python -m src.data_exporter             # Export data for dashboard

# Run tests
pytest tests/ -v

# View dashboard
open dashboard/index.html
```

---

## 📁 Project Structure

```
supply-chain-optimization/
├── .github/workflows/main.yml      # CI/CD pipeline
├── Dockerfile                       # Container image
├── docker-compose.yml               # PostgreSQL + Python stack
├── requirements.txt                 # Python dependencies
├── sql/
│   ├── 01_schema.sql               # PostgreSQL DDL
│   ├── 02_seed_data.sql            # 90 days of seed data
│   └── 04_sqlite_setup.py          # Portable SQLite fallback
├── dbt_supply_chain/               # dbt Core project
│   ├── models/staging/             # stg_freight_rates, stg_warehouses, stg_shipments
│   ├── models/marts/               # shipping_cost_moving_avg, warehouse_utilization, cumulative_spend
│   └── seeds/                      # CSV seed files
├── src/
│   ├── scraper.py                  # 3-tier data ingestion
│   ├── optimizer.py                # Hand-coded Simplex solver
│   ├── simulation.py               # Mesa agent-based simulation
│   ├── database.py                 # DB utilities
│   └── data_exporter.py            # Dashboard + Power BI exports
├── tests/
│   ├── test_optimizer.py           # 8 optimizer tests
│   ├── test_database.py            # Schema + query tests
│   └── test_simulation.py          # Simulation behavior tests
├── dashboard/
│   ├── index.html                  # Interactive BI dashboard
│   ├── styles.css                  # Premium dark-mode CSS
│   └── app.js                      # Chart.js + toggle logic
├── notebooks/
│   └── optimization_walkthrough.md # Full mathematical documentation
└── docs/
    ├── data_dictionary.md          # Column definitions + lineage
    └── powerbi_guide.md            # Power BI import guide
```

---

## 🔬 Technical Deep Dive

### Linear Programming — Simplex Method

The optimizer implements the **Revised Simplex Method** from scratch:

1. **Standard Form Conversion** — slack variables added
2. **BFS Verification** — basis matrix determinant ≠ 0
3. **Optimality Check** — dual vector + reduced costs
4. **Pivot Operations** — direction vector, ratio test, step length
5. **Convergence** — 2 iterations to optimal

➡️ Full walkthrough: [`notebooks/optimization_walkthrough.md`](notebooks/optimization_walkthrough.md)

### Agent-Based Simulation

Built with **Mesa** framework:
- **SupplierAgent**: Adjusts pricing based on demand/disruptions
- **FreightDriverAgent**: Routes shipments, reroutes during strikes
- **WarehouseAgent**: Manages capacity, triggers reorder points

**Scenario**: 14-day port strike (days 15-28) with recovery phase

---

## 📊 Results

| Metric | Pre-Optimization | Post-Optimization | Δ |
|---|---|---|---|
| Total Cost (90 days) | ~$136,000 | ~$71,000 | **-47.8%** |
| Avg Cost/Shipment | ~$1,495 | ~$780 | **-47.8%** |
| Strike Period Delays | 42 | 12 | **-71.4%** |
| Optimal Profit (Z) | — | **$21.00** | LP Optimal |

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Database | PostgreSQL 15 / SQLite |
| Analytics Engineering | dbt Core |
| Optimization | NumPy, SciPy, Hand-coded Simplex |
| Simulation | Mesa (Agent-Based Modeling) |
| Visualization | Chart.js, Matplotlib |
| BI Integration | Power BI (CSV/Excel exports) |
| Testing | pytest, pytest-cov |
| CI/CD | GitHub Actions |
| Containerization | Docker, Docker Compose |
| Web Scraping | BeautifulSoup, Requests |
| Data API | FRED API |
| Logging | Python logging module |

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">
  <strong>Built for data analytics portfolio demonstration</strong><br>
  <em>Combining statistical rigor, engineering best practices, and visual storytelling</em>
</p>
