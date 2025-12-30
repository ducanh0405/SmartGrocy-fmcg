import pandas as pd
import numpy as np
from pathlib import Path

try:
    y_test = pd.read_parquet("data/splits/y_test.parquet").iloc[:, 0]
    print(f"y_test stats:")
    print(f"  Min: {y_test.min()}")
    print(f"  Max: {y_test.max()}")
    print(f"  Mean: {y_test.mean()}")
    print(f"  > 20 check: {np.sum(y_test > 20)}")
    
    if y_test.max() > 20:
        print("CONCLUSION: Target is REAL SCALE (likely). expm1 will explode.")
    else:
        print("CONCLUSION: Target is LOG SCALE (likely). expm1 is safe.")

except Exception as e:
    print(f"Error: {e}")
