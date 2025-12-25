#!/usr/bin/env python3
"""
Create time-based sample data from FMCG sales dataset.
Samples 1% of the data while maintaining temporal distribution.
"""

import polars as pl
import os
from pathlib import Path

def create_time_based_sample(input_path: str, output_path: str, sample_fraction: float = 0.01):
    """
    Create a time-based sample from the dataset.

    Args:
        input_path: Path to input parquet file
        output_path: Path to output parquet file
        sample_fraction: Fraction of data to sample (default 0.01 for 1%)
    """
    print(f"Loading data from {input_path}...")

    # Load data with lazy evaluation
    df = pl.scan_parquet(input_path)

    # Get total count
    total_rows = df.select(pl.len()).collect().item()
    print(f"Total rows in dataset: {total_rows:,}")

    # Check date range
    date_range = df.select([
        pl.col("date").min().alias("min_date"),
        pl.col("date").max().alias("max_date")
    ]).collect()

    print(f"Date range: {date_range['min_date'][0]} to {date_range['max_date'][0]}")

    # Sample by date to maintain temporal distribution
    # Group by date and sample proportionally
    print("Creating time-based sample...")

    # First, let's see how many unique dates we have
    unique_dates = df.select(pl.col("date").n_unique()).collect().item()
    print(f"Unique dates: {unique_dates}")

    # Calculate sample size per date group to maintain distribution
    target_sample_size = int(total_rows * sample_fraction)
    sample_size_per_date = max(1, target_sample_size // unique_dates)

    print(f"Target sample size: {target_sample_size:,}")
    print(f"Sample size per date: {sample_size_per_date}")

    # Group by date and sample
    sampled_df = (
        df.group_by("date")
        .agg([
            # Sample a fixed number of records per date
            pl.all().sample(n=sample_size_per_date, seed=42)
        ])
        .explode(pl.all().exclude("date"))
        .collect()
    )

    # If we oversampled, trim to exact target size
    if len(sampled_df) > target_sample_size:
        sampled_df = sampled_df.sample(n=target_sample_size, seed=42)

    print(f"Final sample size: {len(sampled_df):,}")

    # Sort by date to maintain temporal order
    sampled_df = sampled_df.sort("date")

    # Save to parquet
    print(f"Saving sample to {output_path}...")
    sampled_df.write_parquet(output_path)

    # Also save as CSV for compatibility
    csv_path = output_path.replace('.parquet', '.csv')
    print(f"Saving CSV version to {csv_path}...")
    sampled_df.write_csv(csv_path)

    # Print summary statistics
    print("\nSample Summary:")
    print(f"- Original dataset: {total_rows:,} rows")
    print(f"- Sample size: {len(sampled_df):,} rows ({len(sampled_df)/total_rows*100:.2f}%)")
    print(f"- Date range: {sampled_df['date'].min()} to {sampled_df['date'].max()}")

    # Check distribution by year
    year_dist = sampled_df.group_by(pl.col("year")).agg(pl.len().alias("count")).sort("year")
    print("\nYear distribution in sample:")
    for row in year_dist.iter_rows():
        print(f"  {row[0]}: {row[1]:,} rows")

    return sampled_df

if __name__ == "__main__":
    # Define paths - using cleaned data instead of raw
    input_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
    output_path = "data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet"

    # Create output directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # Create sample
    sample_df = create_time_based_sample(input_path, output_path, sample_fraction=0.01)

    print(f"\nSample creation completed successfully!")
    print(f"Sample saved to: {output_path}")
    print(f"CSV version: {output_path.replace('.parquet', '.csv')}")
