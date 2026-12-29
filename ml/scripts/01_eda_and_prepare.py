"""Phase 3: Data Cleaning, Exploratory Data Analysis (EDA), and Feature Preparation.

Dataset: Real Food Demand Forecasting dataset (train.csv + meal_info.csv)
- train.csv: 456,548 historical demand records across 145 weeks, 77 centers, and 51 meals.
- meal_info.csv: Meal metadata (meal_id, category, cuisine).

Outputs:
- ml/datasets/restaurant_sales.csv (cleaned, merged, daily-portion-scaled dataset)
- ml/plots/01_orders_by_category.png
- ml/plots/02_orders_by_cuisine.png
- ml/plots/03_weekly_demand_trend.png
- ml/plots/04_price_vs_orders.png
"""

import os
from datetime import date, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT_DIR / "ml" / "datasets" / "raw"
OUT_DATASET = ROOT_DIR / "ml" / "datasets" / "restaurant_sales.csv"
PLOTS_DIR = ROOT_DIR / "ml" / "plots"
PLOTS_DIR.mkdir(parents=True, exist_ok=True)


def run_eda_and_prepare() -> None:
    print("Loading raw datasets...")
    train_df = pd.read_csv(RAW_DIR / "train.csv")
    meal_df = pd.read_csv(RAW_DIR / "meal_info.csv")

    print(f"Raw train shape: {train_df.shape}")
    print(f"Raw meal_info shape: {meal_df.shape}")

    # 1. Data Cleaning
    print("\n--- Data Cleaning ---")
    print("Missing values in train:\n", train_df.isnull().sum())
    print("Missing values in meal_info:\n", meal_df.isnull().sum())

    train_df = train_df.drop_duplicates()
    train_df = train_df[train_df["num_orders"] >= 0]
    train_df = train_df[train_df["checkout_price"] > 0]

    # Merge meal metadata
    df = train_df.merge(meal_df, on="meal_id", how="left")
    df["category"] = df["category"].fillna("Other")
    df["cuisine"] = df["cuisine"].fillna("Other")

    # Map week (1..145) to a chronological calendar date (each week = 7 days starting 2022-01-03)
    start_date = date(2022, 1, 3)
    df["record_date"] = df["week"].apply(lambda w: (start_date + timedelta(days=int(w - 1) * 7)).isoformat())
    df["month"] = pd.to_datetime(df["record_date"]).dt.month

    # Convert weekly orders to average daily portions for restaurant-scale planning
    df["daily_portions"] = (df["num_orders"] / 7.0).round(2)

    print(f"Cleaned merged dataset shape: {df.shape}")
    print("\nSummary statistics (num_orders, daily_portions, checkout_price):")
    print(df[["num_orders", "daily_portions", "checkout_price"]].describe().round(2))

    # 2. Exploratory Data Analysis (EDA) Plots
    sns.set_theme(style="whitegrid")

    # Plot 1: Average Daily Portions by Category
    plt.figure(figsize=(10, 5))
    cat_avg = df.groupby("category")["daily_portions"].mean().sort_values(ascending=False)
    sns.barplot(x=cat_avg.values, y=cat_avg.index, hue=cat_avg.index, palette="viridis", legend=False)
    plt.title("Average Daily Portions Ordered by Dish Category")
    plt.xlabel("Average Daily Portions")
    plt.ylabel("Category")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "01_orders_by_category.png", dpi=150)
    plt.close()

    # Plot 2: Total Orders by Cuisine
    plt.figure(figsize=(8, 4.5))
    cui_sum = df.groupby("cuisine")["num_orders"].sum().sort_values(ascending=False)
    sns.barplot(x=cui_sum.index, y=cui_sum.values / 1e6, hue=cui_sum.index, palette="crest", legend=False)
    plt.title("Total Historical Orders by Cuisine (Millions)")
    plt.xlabel("Cuisine")
    plt.ylabel("Total Orders (Millions)")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "02_orders_by_cuisine.png", dpi=150)
    plt.close()

    # Plot 3: Weekly Demand Trend over 145 Weeks
    plt.figure(figsize=(11, 4.5))
    weekly = df.groupby("week")["daily_portions"].mean()
    plt.plot(weekly.index, weekly.values, color="#0f766e", linewidth=1.8)
    plt.title("Average Daily Portions Trend Across 145 Weeks")
    plt.xlabel("Week Number")
    plt.ylabel("Mean Daily Portions per Center-Meal")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "03_weekly_demand_trend.png", dpi=150)
    plt.close()

    # Plot 4: Price vs Daily Portions (sampled for clarity)
    plt.figure(figsize=(8, 5))
    sample_df = df.sample(n=min(5000, len(df)), random_state=42)
    sns.scatterplot(data=sample_df, x="checkout_price", y="daily_portions", alpha=0.35, color="#2563eb")
    plt.title("Checkout Price vs. Daily Portions Ordered (Sample of 5,000 Records)")
    plt.xlabel("Checkout Price")
    plt.ylabel("Daily Portions")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "04_price_vs_orders.png", dpi=150)
    plt.close()

    # 3. Save cleaned dataset
    df.to_csv(OUT_DATASET, index=False)
    print(f"\nSaved cleaned dataset to: {OUT_DATASET}")
    print(f"Saved 4 EDA plots to: {PLOTS_DIR}")


if __name__ == "__main__":
    run_eda_and_prepare()
