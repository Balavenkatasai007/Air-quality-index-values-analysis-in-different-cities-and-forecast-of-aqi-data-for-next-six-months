import os
import pandas as pd
from glob import glob
from datetime import timedelta


DATA_DIR = r"C:\Users\saivi\OneDrive\Desktop\aqi_project"
DIWALI_DATES = {
    2018: "2018-11-07",
    2019: "2019-10-27",
    2020: "2020-11-14",
    2021: "2021-11-04",
    2022: "2022-10-24",
    2023: "2023-11-12"
}
LOCKDOWN_RANGE = ("2020-03-24", "2020-05-31")

def load_all_aqi_files(data_dir):
    all_files = glob(os.path.join(data_dir, "*.xlsx"))
    records = []

    for file in all_files:
        parts = os.path.basename(file).split("_")
        try:
            city = parts[4].capitalize()
            year = int(parts[5].split(".")[0])
        except:
            print(f"⚠️ Skipping file (unexpected format): {file}")
            continue

        df = pd.read_excel(file)
        for month in df.columns[1:]:
            for i, value in enumerate(df[month]):
                try:
                    date_str = f"{year}-{month[:3]}-{int(df.iloc[i, 0])}"
                    date = pd.to_datetime(date_str, errors='coerce', format="%Y-%b-%d")
                    if pd.notnull(date):
                        records.append({
                            "City": city,
                            "Date": date,
                            "AQI": value
                        })
                except:
                    continue

    df = pd.DataFrame(records)
    df.dropna(inplace=True)
    df['Year'] = df['Date'].dt.year
    df['Month'] = df['Date'].dt.month_name()
    return df

df = load_all_aqi_files(DATA_DIR)


month_wise_max = (
    df.groupby(["City", "Year", "Month"])["AQI"]
    .mean()
    .reset_index()
    .sort_values(["City", "Year", "AQI"], ascending=[True, True, False])
    .groupby(["City", "Year"])
    .first()
    .reset_index()
)


month_wise_max.to_csv(os.path.join(DATA_DIR, "month_wise_highest_pollution.csv"), index=False)


def analyze_diwali(df, diwali_dates):
    results = []

    for year, diwali_str in diwali_dates.items():
        diwali_day = pd.to_datetime(diwali_str)
        before = df[(df['Date'] >= diwali_day - timedelta(days=7)) & (df['Date'] < diwali_day)]
        after = df[(df['Date'] > diwali_day) & (df['Date'] <= diwali_day + timedelta(days=7))]

        if not before.empty and not after.empty:
            before_avg = before.groupby("City")["AQI"].mean().reset_index(name="Before_Diwali_AQI")
            after_avg = after.groupby("City")["AQI"].mean().reset_index(name="After_Diwali_AQI")
            merged = pd.merge(before_avg, after_avg, on="City")
            merged["Year"] = year
            results.append(merged)

    return pd.concat(results, ignore_index=True)

diwali_df = analyze_diwali(df, DIWALI_DATES)
diwali_df.to_csv(os.path.join(DATA_DIR, "diwali_aqi_comparison.csv"), index=False)


def analyze_lockdown(df, lockdown_range):
    start, end = pd.to_datetime(lockdown_range[0]), pd.to_datetime(lockdown_range[1])
    before = df[(df['Date'] < start) & (df['Date'] >= start - timedelta(days=30)) & (df['Year'] == 2020)]
    during = df[(df['Date'] >= start) & (df['Date'] <= end)]
    after = df[(df['Date'] > end) & (df['Date'] <= end + timedelta(days=30))]

    before_avg = before.groupby("City")["AQI"].mean().reset_index(name="Before_Lockdown_AQI")
    during_avg = during.groupby("City")["AQI"].mean().reset_index(name="During_Lockdown_AQI")
    after_avg = after.groupby("City")["AQI"].mean().reset_index(name="After_Lockdown_AQI")

    return before_avg.merge(during_avg, on="City").merge(after_avg, on="City")

lockdown_df = analyze_lockdown(df, LOCKDOWN_RANGE)
lockdown_df.to_csv(os.path.join(DATA_DIR, "lockdown_aqi_comparison.csv"), index=False)

print("\n=== Month-Wise Highest AQI ===")
print(month_wise_max)

print("\n=== Diwali AQI Comparison ===")
print(diwali_df)

print("\n=== Lockdown AQI Comparison ===")
print(lockdown_df)

