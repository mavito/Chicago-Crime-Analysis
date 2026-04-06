# Chicago-Crime-Analysis

Tableau Dashboard available at : https://public.tableau.com/views/ChicagoCrimeAnalysis_17688458305740/Dashboard1?:language=en-US&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link

Plotly board : https://ae0bd86f-66ea-4eff-8ca2-c83aa8ae072c.plotly.app

---

# Chicago Crime Analytics & Interactive Dashboard

## 📋 Project Overview

This project is a highly responsive, interactive web application built with **Dash** and **Plotly** to visualize historical and real-time crime data from the **City of Chicago** (2001–Present). The core objective was to build a data-heavy application that is light enough to be seamlessly deployed to **Dash Cloud Native** instances without suffering from memory constraints or sluggish load times.

To achieve this, the project pivoted from a heavy, locally-cached machine learning pipeline to an ultra-lightweight **Serverless Architecture** relying entirely on Remote API Delegation.

---

## 🛠️ Tech Stack

* **Frontend:** `dash`, `dash-bootstrap-components`
* **Visualization:** `plotly.express`, `plotly.graph_objects`
* **Data Integration:** `pandas`, `requests`
* **Backend Layer:** Serverless Chicago Socrata Open Data API (SoQL)

---

## ☁️ Dash Cloud Deployment & "Cheap" Data Tricks

Deploying an application analyzing **over 8 million rows** of crime incidents (dating back to 2001) onto a constrained cloud server typically results in catastrophic Memory `(OOM)` crashes. The total application footprint here was strictly reduced to **< 10MB** by implementing a series of clever serverless data-handling tricks—making the app *feel* incredibly powerful without actually doing any of the heavy lifting:

### 1. Zero-Caching (The SoQL Delegation Trick)
Instead of relying on DuckDB, PostgreSQL, or local Parquet partitions to filter data, the application acts as a hollow client. When a user selects filters (e.g., "Theft" in "Evening" on "Wednesdays" from "2020-2024"), the Python backend translates these UI states directly into **Socrata Query Language (SoQL)** strings. 

This query is pushed strictly over HTTP to Chicago's Enterprise Socrata servers. The massive aggregation (grouping millions of rows by neighborhood, finding the highest crime occurrences, calculating geometric coordinate averages) occurs instantaneously *on their robust hardware*. Our Dash app then simply receives a tiny pre-computed JSON payload (usually `< 100KB`) representing exactly what needs to be drawn.

### 2. Virtual Coordinate Injection
Advanced geographic plotting over 30,000 unique Chicago blocks requires extensive spatial mapping. By requesting standard SoQL aggregate aliases (`avg(latitude) as avg_lat`), the external API is "tricked" into returning perfectly centered geospatial coordinates for every clustered data point natively, allowing `plotly` to render massive spatial hotspots natively and correctly without touching a `.geojson` or `.shp` file.

### 3. Visual Render Throttling & DOM Injection
* **Constraint by Design:** The UI secretly limits multi-year selections to a maximum of 4 active comparison variables at any given time. This avoids rendering incomprehensible spaghetti trace charts while simultaneously preventing the browser’s WebGL canvas context from overloading.
* **Phantom Indexing:** Time-of-day constraints were abstracted into semantic blocks (Midnight, Morning, Afternoon...). When a single block is queried, the returned dataframe is aggressively small. To ensure the Spline chart displays a continuous 24-hour cycle, a "cheap" UI trick using Pandas `MultiIndex.from_product()` instantly explodes the tiny dataframe locally and force-injects exactly `0` for all non-queried hours.

### 4. Codebase Pruning
To keep the container perfectly optimized for a Dash environment, all historically heavy analytical packages (`scikit-learn`, `.pkl` Random Forest models, and `joblib` artifacts) were structurally deleted. The deployed filesystem solely carries text instructions.

---

## 🚀 How to Run Locally

Clone the repository and install the lightweight dependencies:

```bash
pip install -r requirements.txt
python app.py
```
*The app will boot natively on `http://127.0.0.1:8050` and will begin dynamically hydrating datasets directly from public APIs.*