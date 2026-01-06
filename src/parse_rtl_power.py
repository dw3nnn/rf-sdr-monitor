# src/parse_rtl_power.py

from pathlib import Path
import pandas as pd

def parse_rtl_power_csv(path: Path) -> pd.DataFrame:
    """
    Parse rtl_power CSV into tidy format:
    timestamp | frequency_hz | power_db
    """
    df = pd.read_csv(path, header=None)

    # Combine date + time
    ts = pd.to_datetime(
        df[0].astype(str) + " " + df[1].astype(str),
        errors="coerce"
    )

    hz_low = pd.to_numeric(df[2], errors="coerce")
    hz_step = pd.to_numeric(df[4], errors="coerce")

    power_bins = df.loc[:, 6:]
    n_bins = power_bins.shape[1]

    # Build frequency table
    freqs = pd.DataFrame(
        {k: hz_low + k * hz_step for k in range(n_bins)}
    )
    freqs["timestamp"] = ts

    power_bins = power_bins.copy()
    power_bins["timestamp"] = ts

    pwr_long = power_bins.melt(
        id_vars="timestamp",
        var_name="bin_col",
        value_name="power_db"
    )

    pwr_long["bin_idx"] = pwr_long["bin_col"].astype(int) - 6
    pwr_long = pwr_long.drop(columns=["bin_col"])

    frq_long = freqs.melt(
        id_vars="timestamp",
        var_name="bin_idx",
        value_name="frequency_hz"
    )
    frq_long["bin_idx"] = frq_long["bin_idx"].astype(int)

    tidy = (
        pwr_long
        .merge(frq_long, on=["timestamp", "bin_idx"], how="inner")
        .drop(columns=["bin_idx"])
    )

    tidy["power_db"] = pd.to_numeric(tidy["power_db"], errors="coerce")
    tidy["frequency_hz"] = pd.to_numeric(tidy["frequency_hz"], errors="coerce")

    tidy = (
        tidy
        .dropna()
        .sort_values(["timestamp", "frequency_hz"])
        .reset_index(drop=True)
    )

    return tidy


def main():
    raw = Path("data/raw/rtl_power_fm.csv")
    if not raw.exists():
        raise FileNotFoundError(
            f"{raw} not found. Run scan first: python -m src.scan_rtl_power"
        )

    # Ensure output dir exists
    Path("data/processed").mkdir(parents=True, exist_ok=True)

    tidy = parse_rtl_power_csv(raw)

    out = Path("data/processed/scan_tidy.parquet")
    tidy.to_parquet(out, index=False)

    print(f"Wrote tidy scan: {out.resolve()}")
    print(f"Rows: {len(tidy):,}")
    print(f"Unique freqs: {tidy['frequency_hz'].nunique():,}")
    print(f"Timestamps: {tidy['timestamp'].nunique():,}")

if __name__ == "__main__":
    main()
