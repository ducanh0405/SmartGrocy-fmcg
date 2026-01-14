import pandas as pd

df = pd.read_parquet("data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet")
with open("columns.txt", "w") as f:
    f.write("\n".join(df.columns))
