# Data Dictionary & Lineage Map

## Overview

This document defines every table, column, data type, and origin in the Supply Chain Optimization database. It supports data governance and team collaboration.

---

## Data Lineage

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Web Scraper │────▶│  PostgreSQL  │────▶│  dbt Core    │────▶│  Dashboard   │
│  (scraper.py)│     │  / SQLite    │     │  (models)    │     │  (Chart.js)  │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
       │                    │                    │                    │
  BeautifulSoup       Raw Tables            Staging +            JSON / CSV
  FRED API            + Seed Data           Mart Models          Power BI
  Static CSV                                Window Funcs
```

---

## Tables

### `warehouses`

| Column | Type | Nullable | Description | Source |
|---|---|---|---|---|
| `warehouse_id` | `SERIAL / INTEGER` | No (PK) | Auto-incrementing unique warehouse identifier | System-generated |
| `name` | `VARCHAR(100)` | No | Human-readable warehouse name | Seed data |
| `location` | `VARCHAR(200)` | No | City and state of warehouse | Seed data |
| `max_capacity` | `INTEGER` | No | Maximum unit storage capacity | Business specs |
| `cost_per_unit` | `NUMERIC(10,2)` | No | Operating cost per unit stored (USD) | Business specs |
| `is_active` | `BOOLEAN` | Yes (default: TRUE) | Whether warehouse is currently active | Operational |
| `created_at` | `TIMESTAMP` | Yes (default: NOW) | Record creation timestamp | System-generated |

### `products`

| Column | Type | Nullable | Description | Source |
|---|---|---|---|---|
| `product_id` | `SERIAL / INTEGER` | No (PK) | Auto-incrementing product identifier | System-generated |
| `name` | `VARCHAR(100)` | No | Product display name | Business specs |
| `product_line` | `VARCHAR(50)` | No | Product line category: "Product Line A" or "Product Line B" | Business specs |
| `unit_profit` | `NUMERIC(10,2)` | No | Profit per unit sold (USD). Maps to LP coefficients (5 for A, 4 for B) | LP model |
| `unit_weight_kg` | `NUMERIC(8,2)` | No | Weight per unit in kilograms | Business specs |
| `created_at` | `TIMESTAMP` | Yes (default: NOW) | Record creation timestamp | System-generated |

### `freight_rates`

| Column | Type | Nullable | Description | Source |
|---|---|---|---|---|
| `rate_id` | `SERIAL / INTEGER` | No (PK) | Unique rate record identifier | System-generated |
| `rate_date` | `DATE` | No | Date of the rate observation | Scraped / FRED / Seed |
| `origin` | `VARCHAR(100)` | No | Shipping origin city/country | Scraped / Seed |
| `destination` | `VARCHAR(100)` | No | Shipping destination city/state | Scraped / Seed |
| `carrier` | `VARCHAR(100)` | No | Shipping carrier company name | Scraped / Seed |
| `rate_per_kg` | `NUMERIC(10,4)` | No | Freight rate per kilogram (USD) | Scraped / FRED / Generated |
| `fuel_surcharge` | `NUMERIC(10,4)` | Yes (default: 0) | Additional fuel surcharge per kg | Scraped / Generated |
| `currency` | `VARCHAR(3)` | Yes (default: 'USD') | Currency code | Static |
| `source` | `VARCHAR(50)` | Yes (default: 'scraped') | Data source: 'scraped', 'fred_api', 'static_csv', 'seed' | Pipeline metadata |
| `created_at` | `TIMESTAMP` | Yes (default: NOW) | Record creation timestamp | System-generated |

### `shipments`

| Column | Type | Nullable | Description | Source |
|---|---|---|---|---|
| `shipment_id` | `SERIAL / INTEGER` | No (PK) | Unique shipment identifier | System-generated |
| `shipment_date` | `DATE` | No | Date of shipment | Seed / Simulation |
| `product_id` | `INTEGER` | Yes (FK→products) | Product being shipped | Seed / Simulation |
| `warehouse_id` | `INTEGER` | Yes (FK→warehouses) | Destination warehouse | Seed / Simulation |
| `quantity` | `INTEGER` | No | Number of units shipped | Seed / Simulation |
| `total_cost` | `NUMERIC(12,2)` | No | Total shipment cost (USD) | Calculated |
| `shipping_mode` | `VARCHAR(50)` | Yes (default: 'standard') | Shipping mode: 'standard', 'express', 'rerouted' | Simulation |
| `is_optimized` | `BOOLEAN` | Yes (default: FALSE) | Whether shipment used optimized allocation | Simulation flag |
| `created_at` | `TIMESTAMP` | Yes (default: NOW) | Record creation timestamp | System-generated |

### `optimization_runs`

| Column | Type | Nullable | Description | Source |
|---|---|---|---|---|
| `run_id` | `SERIAL / INTEGER` | No (PK) | Optimization run identifier | System-generated |
| `run_timestamp` | `TIMESTAMP` | Yes (default: NOW) | When the optimization was executed | System-generated |
| `optimal_z` | `NUMERIC(12,4)` | Yes | Optimal objective function value | Optimizer output |
| `x1_value` | `NUMERIC(10,4)` | Yes | Optimal x₁ (Product Line A allocation) | Optimizer output |
| `x2_value` | `NUMERIC(10,4)` | Yes | Optimal x₂ (Product Line B allocation) | Optimizer output |
| `iterations` | `INTEGER` | Yes | Number of Simplex iterations to converge | Optimizer output |
| `status` | `VARCHAR(20)` | Yes (default: 'completed') | Run status: 'completed', 'failed', 'infeasible' | Optimizer output |
| `notes` | `TEXT` | Yes | Additional run notes or error messages | Optimizer output |

---

## dbt Model Descriptions

| Model | Layer | Description | Key Window Functions |
|---|---|---|---|
| `stg_freight_rates` | Staging | Cleaned freight rates with coast region | — |
| `stg_warehouses` | Staging | Standardized warehouse data with cost tier | — |
| `stg_shipments` | Staging | Cleaned shipments with cost_per_unit | — |
| `shipping_cost_moving_avg` | Mart | 30-day and 7-day moving averages | `AVG() OVER`, `STDDEV() OVER`, `MIN/MAX() OVER` |
| `warehouse_utilization` | Mart | Warehouse ranking by volume and efficiency | `RANK() OVER`, `PERCENT_RANK() OVER` |
| `cumulative_spend` | Mart | Running totals, pre vs post optimization | `SUM() OVER`, `LAG()`, `AVG() OVER` |

---

## Dashboard JSON Files

| File | Description | Generated By |
|---|---|---|
| `kpi_summary.json` | KPI metrics + executive summary text | `data_exporter.py` |
| `freight_rates.json` | Freight rates with moving averages | `data_exporter.py` |
| `warehouse_utilization.json` | Warehouse shipped volumes and utilization | `data_exporter.py` |
| `cumulative_spend.json` | Daily and cumulative costs, both scenarios | `data_exporter.py` |
| `simulation_results.json` | 60-day simulation, pre and post optimization | `simulation.py` |
