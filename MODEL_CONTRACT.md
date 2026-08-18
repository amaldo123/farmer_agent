# Model Input/Output Contract Documentation

This document defines the input contracts, feature orderings, preprocessing steps, and outputs for the three pre-trained machine learning models embedded in the FarmLine Agent backend.

---

## 1. Crop Recommendation Model

- **Model File**: `crop_recommendation_rf.pkl`
- **Metadata File**: `model_metadata.pkl`
- **Algorithm Type**: Custom Random Forest Classifier (`RandomForestCustom` ensemble of 75 `DecisionTreeCustom` trees)
- **Task**: Multi-class Classification (8 target crop classes)
- **Required Inputs (16 total features)**:
  1. `N` (float/int): Nitrogen concentration in soil (mg/kg)
  2. `P` (float/int): Phosphorus concentration in soil (mg/kg)
  3. `K` (float/int): Potassium concentration in soil (mg/kg)
  4. `temperature` (float): Ambient temperature (°C)
  5. `humidity` (float): Relative humidity (%)
  6. `ph` (float): Soil pH level (0-14)
  7. `rainfall` (float): Annual/seasonal rainfall (mm)
  8. `soil_type` (categorical): One of `['Clay', 'Loamy', 'Peaty', 'Sandy', 'Silty']`
  9. `region` (categorical): One of `['East', 'North', 'South', 'West']`

### Preprocessing & Feature Vector Construction (Length 16):
`[N, P, K, temperature, humidity, ph, rainfall, soil_type_Clay, soil_type_Loamy, soil_type_Peaty, soil_type_Sandy, soil_type_Silty, region_East, region_North, region_South, region_West]`

### Output:
- Recommended crop name (string): One of `['banana', 'chickpea', 'coffee', 'cotton', 'maize', 'rice', 'sugarcane', 'wheat']`

---

## 2. Plantation Day Model

- **Model File**: `plantation_day_tree.pkl`
- **Metadata File**: `model_metadata.pkl`
- **Algorithm Type**: Custom Decision Tree Regressor (`DecisionTreeCustom`)
- **Task**: Regression (Predict recommended day of year for planting)
- **Required Inputs (24 total features)**:
  1. `N` (float/int)
  2. `P` (float/int)
  3. `K` (float/int)
  4. `temperature` (float)
  5. `humidity` (float)
  6. `ph` (float)
  7. `rainfall` (float)
  8. `soil_type` (categorical): One of `['Clay', 'Loamy', 'Peaty', 'Sandy', 'Silty']`
  9. `region` (categorical): One of `['East', 'North', 'South', 'West']`
  10. `crop` (categorical): Target crop, one of `['banana', 'chickpea', 'coffee', 'cotton', 'maize', 'rice', 'sugarcane', 'wheat']`

### Preprocessing & Feature Vector Construction (Length 24):
`[N, P, K, temperature, humidity, ph, rainfall, soil_type_Clay, soil_type_Loamy, soil_type_Peaty, soil_type_Sandy, soil_type_Silty, region_East, region_North, region_South, region_West, crop_banana, crop_chickpea, crop_coffee, crop_cotton, crop_maize, crop_rice, crop_sugarcane, crop_wheat]`

### Output:
- Recommended plantation day (float/int): Day number of year (e.g. 162)

---

## 3. Harvest Days Model

- **Model File**: `harvest_days_tree.pkl`
- **Metadata File**: `model_metadata.pkl`
- **Algorithm Type**: Custom Decision Tree Regressor (`DecisionTreeCustom`)
- **Task**: Regression (Predict estimated number of days from planting to harvest)
- **Required Inputs (24 total features)**:
  1. `N` (float/int)
  2. `P` (float/int)
  3. `K` (float/int)
  4. `temperature` (float)
  5. `humidity` (float)
  6. `ph` (float)
  7. `rainfall` (float)
  8. `soil_type` (categorical): One of `['Clay', 'Loamy', 'Peaty', 'Sandy', 'Silty']`
  9. `region` (categorical): One of `['East', 'North', 'South', 'West']`
  10. `crop` (categorical): Target crop, one of `['banana', 'chickpea', 'coffee', 'cotton', 'maize', 'rice', 'sugarcane', 'wheat']`

### Preprocessing & Feature Vector Construction (Length 24):
Same 24-element feature vector construction as the Plantation Day model.

### Output:
- Estimated harvest days (float/int): Estimated duration in days (e.g. 135 days)

---

## Deserialization Details

The saved `.pkl` artifacts rely on custom class structures saved under module `__main__`:
- `__main__.Node`
- `__main__.DecisionTreeCustom`
- `__main__.RandomForestCustom`
- `__main__.impurity_entropy`
- `__main__.impurity_mse`

The `ModelLoader` service dynamically registers these types into `sys.modules['__main__']` prior to invoking `joblib.load()`, allowing deserialization without retraining or changing model architectures.
