import os
import pandas as pd
from glob import glob
from statsmodels.tsa.holtwinters import ExponentialSmoothing

# === CONFIGURATION ===
DATA_DIR = r"C:\Users\saivi\OneDrive\Desktop\aiq_project"
TARGET_CITIES = ["Delhi", "Mumbai", "Bengaluru", "Hyderabad", "Chennai"]
FORECAST_MONTHS = 6

# === LOAD AQI DATA ===
def load_monthly_aqi(data_dir):
    all_files = glob(os.path.join(data_dir, "*.xlsx"))
    records = []

    for file in all_files:
        try:
            name = os.path.basename(file).split("_")
            city = name[4].capitalize()
            year = int(name[5].split(".")[0])
            df = pd.read_excel(file)

            for month in df.columns[1:]:
                for i, value in enumerate(df[month]):
                    try:
                        day = int(df.iloc[i, 0])
                        date = pd.to_datetime(f"{year}-{month[:3]}-{day}", format="%Y-%b-%d", errors="coerce")
                        if pd.notnull(date):
                            records.append({"City": city, "Date": date, "AQI": value})
                    except:
                        continue
        except:
            continue

    df_all = pd.DataFrame(records)
    df_all.dropna(inplace=True)
    df_all["Month"] = df_all["Date"].dt.to_period("M").dt.to_timestamp()
    monthly_avg = df_all.groupby(["City", "Month"])["AQI"].mean().reset_index()
    return monthly_avg

# === FORECAST FUNCTION ===
def forecast_aqi(city_df, city, months=6):
    ts = city_df[city_df["City"] == city].sort_values("Month").set_index("Month")["AQI"]
    if len(ts) < 24:
        print(f"❌ Not enough data for {city}")
        return None

    model = ExponentialSmoothing(ts, trend="add", seasonal="add", seasonal_periods=12)
    fitted_model = model.fit()
    forecast = fitted_model.forecast(months)
    
    forecast_df = pd.DataFrame({
        "City": city,
        "Forecast_Month": forecast.index,
        "Forecasted_AQI": forecast.values.round(2)
    })
    return forecast_df

# === RUN FORECASTS AND SAVE ===
monthly_aqi = load_monthly_aqi(DATA_DIR)
all_forecasts = []

for city in TARGET_CITIES:
    forecast_df = forecast_aqi(monthly_aqi, city, months=FORECAST_MONTHS)
    if forecast_df is not None:
        all_forecasts.append(forecast_df)

# Combine and save to file
if all_forecasts:
    forecast_result = pd.concat(all_forecasts, ignore_index=True)
    output_path = os.path.join(DATA_DIR, "forecast_results.csv")
    forecast_result.to_csv(output_path, index=False)
    print(f"\n✅ Forecast results saved to: {output_path}")
    print(forecast_result)
else:
    print("⚠️ No forecast data available.")
