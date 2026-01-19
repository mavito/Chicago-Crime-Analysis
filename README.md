# Chicago-Crime-Analysis

Tableau Dashboard available at : https://public.tableau.com/views/ChicagoCrimeAnalysis_17688458305740/Dashboard1?:language=en-US&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link

---

# Chicago Crime Classification & Analysis Project

## 📋 Project Overview

This project focuses on the ingestion, processing, and classification of crime data from the **City of Chicago** using Machine Learning. By analyzing records from **2020 to 2024**, the goal was to identify crime patterns and train a predictive model to classify the `Primary Type` of a crime based on temporal and spatial features.

The solution utilizes a **Random Forest Classifier** to achieve high-accuracy classification, supported by a robust data pipeline fetching real-time data from the Chicago Data Portal API.

---

## 🛠️ Tech Stack

* **Language:** Python 3.12
* **Data Acquisition:** `requests` (Socrata Open Data API)
* **Data Manipulation:** `pandas`
* **Visualization:** `matplotlib`, `seaborn`, `yellowbrick`
* **Machine Learning:** `scikit-learn` (RandomForestClassifier, Train/Test Split, Metrics)

---

## ⚙️ Methodology

### 1. Data Ingestion & Pipeline

Rather than relying on a static CSV, the project implements a dynamic data fetcher using the **Chicago Data Portal API**.

* 
**Pagination:** Implemented a looping mechanism to fetch data in chunks (limit 50,000 per call) to handle large datasets effectively.


* 
**Scope:** The dataset covers a multi-year span (2020–2024) to capture recent trends.



### 2. Data Preprocessing & Feature Engineering

Raw crime data requires significant transformation to be machine-readable.

* 
**Temporal Decomposition:** The raw `date` field was decomposed into granular features: `Year`, `Month`, `Day`, `Hour`, `Minute`, and `Second`. This allows the model to learn time-based patterns (e.g., crimes occurring more frequently at night).


* 
**Categorical Encoding:** High-cardinality categorical features (like `block`, `description`, `location_description`) were transformed into numerical values using `pd.factorize` .


* **Class Imbalance Handling:** Initial EDA revealed a heavy skew in crime types. To reduce noise, the bottom 13 least frequent crime classes (e.g., "RITUALISM", "NON-CRIMINAL") were grouped into a single label: `'OTHERS'`.



### 3. Model Selection: Random Forest Classifier

While other models like **K-Nearest Neighbors (KNN)** and **Neural Networks (MLPClassifier)** were considered (and imported) , the **Random Forest Classifier** was selected as the primary model.

**Why Random Forest?**

* **Robustness:** It handles high-dimensional data and categorical features well without requiring extensive scaling (unlike KNN or Neural Networks).
* 
**Ensemble Power:** By using 70 estimators (trees), it reduces the risk of overfitting compared to a single Decision Tree.


* **Interpretability:** It provides clear insights into feature importance.

**Why not others?**

* **Neural Networks:** Were deemed "overkill" for this tabular dataset and offer less interpretability regarding which features (Location vs. Time) drive crime classification.
* **KNN:** Computationally expensive during inference with a dataset of this size (~1 million rows).

---

## 📊 Exploratory Data Analysis (EDA)

Visualizations were used to understand the distribution of the target variable (`primary_type`).

* 
**Top Crimes:** Theft, Battery, and Criminal Damage are the most frequent crimes .


* 
**Rare Crimes:** Ritualism and Non-Criminal charges are statistically negligible, justifying their grouping into "OTHERS".



---

## 📈 Model Performance & Results

The Random Forest model was trained on an 80/20 split of approximately 1.1 million records.

* 
**Accuracy:** **99.29%** 


* 
**Precision:** **0.99** 


* 
**Recall:** **0.99** 



### Confusion Matrix & Classification Report

The model performed exceptionally well across major classes (Theft, Battery, Assault). However, the classification report highlights specific nuances:

* 
**Stalking:** The model struggled with this specific class, achieving a recall of only **0.19**. This indicates that while the model rarely misidentifies non-stalking as stalking (High Precision), it misses actual stalking cases frequently.


* **Strong Predictors:** Classes like 'WEAPONS VIOLATION' and 'MOTOR VEHICLE THEFT' had near-perfect scores, likely due to distinct feature correlations (e.g., specific IUCR codes or locations).

---

## 🧠 Critical Analysis (Recruiter's Note)

*Feature Dominance & Data Leakage:*
A technical review of the feature set reveals that **`iucr` (Illinois Uniform Crime Reporting code)** was included as a training feature.

* **Observation:** The `iucr` code maps almost 1:1 with the `primary_type` (Target).
* **Impact:** This explains the near 100% accuracy. The model likely "memorized" the mapping between the code and the crime name.
* **Real-world Applicability:** In a real-world forecasting scenario (predicting a crime *before* it is filed), we would not have the `iucr` code. Removing this feature would lower accuracy but result in a more realistic predictive model based solely on Time and Location.

---

## 🚀 Future Steps

To further improve the project and deploy it for real-world use:

1. **Feature Refinement:** Retrain the model *without* the `iucr` column to test its ability to predict crime types based purely on spatiotemporal data (Location + Time).
2. **Hyperparameter Tuning:** Use `GridSearchCV` to optimize the Random Forest parameters (`max_depth`, `min_samples_split`) specifically to improve the Recall on the "Stalking" class.