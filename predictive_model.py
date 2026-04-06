import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from database import fetch_data_for_dashboard
import joblib
import os
import logging
import warnings

# Suppress sklearn warnings about feature names if they get annoying
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO)

clf_model_path = 'crimes_classifier.pkl'
reg_model_path = 'crimes_regressor.pkl'
le_dict_path = 'label_encoders.pkl'

def train_and_save_models():
    logging.info("Fetching data for training...")
    df = fetch_data_for_dashboard(start_year=2024)
    if df.empty:
        logging.warning("No data available for training.")
        return

    # Feature Engineering (drop iucr as requested)
    df.dropna(subset=['latitude', 'longitude', 'primary_type', 'beat'], inplace=True)
    df['date'] = pd.to_datetime(df['date'])
    df['Year'] = df['date'].dt.year
    df['Month'] = df['date'].dt.month
    df['Day'] = df['date'].dt.day
    df['Hour'] = df['date'].dt.hour
    df['DayOfWeek'] = df['date'].dt.dayofweek

    # Classification: target=primary_type
    # Group rare classes
    top_classes = df['primary_type'].value_counts().nlargest(10).index
    df['primary_type'] = df['primary_type'].apply(lambda x: x if x in top_classes else 'OTHER')
    
    label_encoders = {}
    for col in ['beat', 'primary_type']:
        le = LabelEncoder()
        df[col] = df[col].astype(str)
        df[col] = le.fit_transform(df[col])
        label_encoders[col] = le
    
    features = ['Year', 'Month', 'Day', 'Hour', 'DayOfWeek', 'latitude', 'longitude']
    
    # Classification model (predict crime type)
    X = df[features + ['beat']]
    y_class = df['primary_type']
    
    rf_clf = RandomForestClassifier(n_estimators=50, max_depth=15, n_jobs=-1, random_state=42)
    logging.info("Fitting classification model...")
    rf_clf.fit(X, y_class)
    logging.info("Classification model trained.")

    # Regression: Volume forecasting (crimes per beat per Day per Hour)
    logging.info("Fitting regression model...")
    vol_df = df.groupby(['Year', 'Month', 'Day', 'Hour', 'DayOfWeek', 'beat']).size().reset_index(name='crime_count')
    
    X_reg = vol_df[['Year', 'Month', 'Day', 'Hour', 'DayOfWeek', 'beat']]
    y_reg = vol_df['crime_count']
    
    rf_reg = RandomForestRegressor(n_estimators=50, max_depth=10, n_jobs=-1, random_state=42)
    rf_reg.fit(X_reg, y_reg)
    logging.info("Regression model trained.")

    joblib.dump(rf_clf, clf_model_path)
    joblib.dump(rf_reg, reg_model_path)
    joblib.dump(label_encoders, le_dict_path)
    logging.info("Models saved successfully.")

def get_predictions(year, month, day, hour, day_of_week, latitude, longitude, beat, top_n=3):
    if not os.path.exists(clf_model_path):
        return None, None
        
    rf_clf = joblib.load(clf_model_path)
    rf_reg = joblib.load(reg_model_path)
    encoders = joblib.load(le_dict_path)
    
    # Process inputs
    beat_str = str(beat)
    if beat_str in encoders['beat'].classes_:
        beat_enc = encoders['beat'].transform([beat_str])[0]
    else:
        # Check first existing class mapping or set to default 0
        beat_enc = 0
        
    X_class = pd.DataFrame([{'Year': year, 'Month': month, 'Day': day, 'Hour': hour, 
                             'DayOfWeek': day_of_week, 'latitude': latitude, 'longitude': longitude, 'beat': beat_enc}])
    
    X_reg = pd.DataFrame([{'Year': year, 'Month': month, 'Day': day, 'Hour': hour, 
                           'DayOfWeek': day_of_week, 'beat': beat_enc}])
    
    # Regression predict
    vol_pred = rf_reg.predict(X_reg)[0]
    
    # Classification predict probabilities
    probs = rf_clf.predict_proba(X_class)[0]
    class_mapping = encoders['primary_type'].classes_
    prob_dict = {class_mapping[i]: p for i, p in enumerate(probs)}
    
    # Sorting
    sorted_probs = sorted(prob_dict.items(), key=lambda x: x[1], reverse=True)[:top_n]
    
    return float(vol_pred), sorted_probs

if __name__ == "__main__":
    train_and_save_models()
