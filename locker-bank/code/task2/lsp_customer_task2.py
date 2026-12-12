# lsp_customer_task2.py - team machas
# segregating deposit PMF into LSP and Customer streams using pickup PMF interpolation
# uses arrival_pickup.csv to build marginal PMFs as needed and then splits deposit PMF accordingly
import os
import re
import csv
import numpy as np
import pandas as pd

# file path setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)) # .../code/task2
CODE_DIR = os.path.dirname(SCRIPT_DIR) # .../code
BASE_DIR = os.path.dirname(CODE_DIR) # .../ISyE6202_CW2
INPUT_DIR = os.path.join(BASE_DIR, 'given_data')
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs', 'task2')

# reading the csvs and cleaning columns
def read_flex_csv(path: str) -> pd.DataFrame:
    try:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
            sample = f.read(4096)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=[",", ";", "\t", "|"])
            sep = dialect.delimiter
        except Exception:
            sep = None
        df = pd.read_csv(
            path,
            sep=sep,                 # None -> let pandas infer
            engine="python",         # more tolerant
            encoding="utf-8-sig",
            skipinitialspace=True,
        )
        df.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in df.columns]
        return df
    except FileNotFoundError:
        raise
    except Exception as e:
        raise ValueError(f"Failed to read CSV '{path}': {e}")



# using arrival_pickup.csv to build marginal PMFs

def build_marginals_from_arrival_pickup(raw_path: str) -> pd.DataFrame:
    df = read_flex_csv(raw_path)

    def _is_hour_col(name: str) -> bool:
        s = name.replace(" ", "").lower()
        return s in {"unnamed:1", "hour", "deposit hour", "deposithour"}

    hour_cols = [c for c in df.columns if _is_hour_col(c)]
    if hour_cols:
        hour_col = hour_cols[0]
    else:
        if len(df.columns) > 1:
            hour_col = df.columns[1]
        else:
            raise ValueError("Could not find an hour-label column (e.g., 'Unnamed: 1').")

    col_values = df[hour_col].astype(str).str.strip()
    mask_0_23 = col_values.isin([str(i) for i in range(24)])
    if not mask_0_23.any():
        raise ValueError("Could not find a row where the hour column contains 0..23.")
    header_row_idx = mask_0_23[mask_0_23].index.min()

    start_idx = header_row_idx + 1
    end_idx = start_idx + 24
    if end_idx > len(df):
        raise ValueError("Not enough rows after the hour header to form a 24×24 block.")

    if df.shape[1] >= 27:
        block_try = df.iloc[start_idx:end_idx, 3:27]
        block_num = block_try.apply(pd.to_numeric, errors="coerce").fillna(0.0)
        if block_num.values.sum() == 0:
            block_try = df.iloc[start_idx:end_idx, -24:]
            block_num = block_try.apply(pd.to_numeric, errors="coerce").fillna(0.0)
    else:
        if df.shape[1] < 24:
            raise ValueError("File does not contain at least 24 numeric columns for pickup hours.")
        block_try = df.iloc[start_idx:end_idx, -24:]
        block_num = block_try.apply(pd.to_numeric, errors="coerce").fillna(0.0)

    if block_num.shape != (24, 24):
        raise ValueError(f"Extracted block has shape {block_num.shape}, expected (24, 24).")

    total = block_num.values.sum()
    if total <= 0:
        raise ValueError("Extracted 24×24 block sums to zero; cannot normalize.")
    prob_matrix = block_num / total

    deposit_pmf = prob_matrix.sum(axis=1).values  # sum across pickup hours
    pickup_pmf  = prob_matrix.sum(axis=0).values  # sum across deposit hours

    out_df = pd.DataFrame({
        "Hour Index": list(range(24)),
        "P(d) - Deposit PMF": deposit_pmf,
        "P(p) - Pickup PMF": pickup_pmf
    })
    return out_df


# ensuring we have the marginal PMFs now
def ensure_marginal_df(input_path: str) -> pd.DataFrame:
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input path not found: {input_path}")

    # If the user accidentally passed a .py file, raise a clear error
    if input_path.lower().endswith(".py"):
        raise ValueError(
            "You passed a .py file as input_path. Please pass a CSV:\n"
            " - Either the marginal CSV with columns: 'Hour Index', 'P(d) - Deposit PMF', 'P(p) - Pickup PMF'\n"
            " - Or the raw 'arrival_pickup.csv' (the messy 111×27 file)."
        )

    df = read_flex_csv(input_path)


    required_cols = {"Hour Index", "P(d) - Deposit PMF", "P(p) - Pickup PMF"}
    if required_cols.issubset(set(df.columns)):

        df = df.copy()
        df["Hour Index"] = pd.to_numeric(df["Hour Index"], errors="coerce").astype(int)
        df = df.sort_values("Hour Index").reset_index(drop=True).iloc[:24]
        return df[["Hour Index", "P(d) - Deposit PMF", "P(p) - Pickup PMF"]]
    return build_marginals_from_arrival_pickup(input_path)


# main execution function to segregate deposit PMF using pickup PMF interpolation 
# customer share  β(h) = beta_min + (beta_max - beta_min) * z(h)   
# lsp share     α(h) = 1 - β(h)
# P_d^Cus(h) = β(h) * Pd(h),  P_d^LSP(h) = α(h) * Pd(h)
def segregate_deposit_with_pickup_interpolation(
    input_path=None,
    output_folder=None,
    output_name='segregated_deposit_pmf.csv',
    beta_min=0.05,  # 5% at lowest pickup activity
    beta_max=0.20   # 20% at highest pickup activity
):
    
    if input_path is None:
        input_path = os.path.join(OUTPUT_DIR, 'marginal_deposit_pickup_pmf.csv')
    if output_folder is None:
        output_folder = OUTPUT_DIR
    mdf = ensure_marginal_df(input_path)

    hours = mdf["Hour Index"].astype(int).values
    Pd = mdf["P(d) - Deposit PMF"].astype(float).values
    Pp = mdf["P(p) - Pickup PMF"].astype(float).values
    Pd = Pd / Pd.sum()
    Pp = Pp / Pp.sum()
    pmin, pmax = Pp.min(), Pp.max()
    if pmax > pmin:
        z = (Pp - pmin) / (pmax - pmin)   # ∈ [0,1]
    else:
        z = np.full_like(Pp, 0.5)         # flat fallback
    beta = beta_min + (beta_max - beta_min) * z
    alpha = 1.0 - beta
    Pd_cus = beta * Pd
    Pd_lsp = alpha * Pd

    out = pd.DataFrame({
        "Hour Index": hours,
        "P(d) - Deposit PMF": np.round(Pd, 8),
        "α(h) LSP share": np.round(alpha, 6),
        "β(h) Customer share": np.round(beta, 6),
        "P_d^LSP (PMF)": np.round(Pd_lsp, 8),
        "P_d^Cus (PMF)": np.round(Pd_cus, 8),
    })

    os.makedirs(output_folder, exist_ok=True)
    output_path = os.path.join(output_folder, output_name)
    out.to_csv(output_path, index=False)

    print("== Sanity checks (should be ~1.0):")
    print("sum P(d)           =", np.round(Pd.sum(), 6))
    print("sum P_d^LSP        =", np.round(Pd_lsp.sum(), 6))
    print("sum P_d^Cus        =", np.round(Pd_cus.sum(), 6))
    print("β range            =", (np.round(beta.min(), 6), np.round(beta.max(), 6)))
    print("α range            =", (np.round(alpha.min(), 6), np.round(alpha.max(), 6)))
    print(f"\n✅ Saved:\n{output_path}")

    return output_path


if __name__ == "__main__":

    segregate_deposit_with_pickup_interpolation()
