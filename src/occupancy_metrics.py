# src/occupancy_metrics.py

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def robust_noise_floor(x: pd.Series) -> float:
    return float(np.nanmedian(x))

def main():
    # Ensure output dirs exist
    Path("reports").mkdir(parents=True, exist_ok=True)
    Path("figures").mkdir(parents=True, exist_ok=True)

    # Load tidy scan (parquet)
    df = pd.read_parquet("data/processed/scan_tidy.parquet")

    # Per-sweep noise floor
    nf = (
        df.groupby("timestamp")["power_db"]
          .apply(robust_noise_floor)
          .rename("noise_floor_db")
          .reset_index()
    )

    df2 = df.merge(nf, on="timestamp", how="left")

    # Detection threshold: noise_floor + margin
    # Use a conservative default; you can tune later
    margin_db = 10.0
    df2["is_signal"] = df2["power_db"] > (df2["noise_floor_db"] + margin_db)

    # Basic metrics
    f_min = float(df2["frequency_hz"].min())
    f_max = float(df2["frequency_hz"].max())

    freqs_sorted = np.sort(df2["frequency_hz"].unique())
    bin_hz = float(np.median(np.diff(freqs_sorted))) if len(freqs_sorted) > 1 else float("nan")

    occupancy_pct = float(df2["is_signal"].mean()) * 100.0

    # Top persistent freqs
    freq_occ = (
        df2.groupby("frequency_hz")["is_signal"]
           .mean()
           .sort_values(ascending=False)
           .reset_index()
    )
    freq_occ["occupancy_pct"] = freq_occ["is_signal"] * 100.0
    freq_occ = freq_occ.drop(columns=["is_signal"])
    top = freq_occ.head(20)

    top.to_csv("reports/top_frequencies.csv", index=False)

    # Write metrics summary
    out_txt = Path("reports/scan_metrics.txt")
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write("Spectrum Scan Metrics\n")
        f.write("====================\n")
        f.write(f"Frequency coverage: {f_min/1e6:.3f}–{f_max/1e6:.3f} MHz\n")
        f.write(f"Frequency resolution (median bin): {bin_hz/1e3:.2f} kHz\n")
        f.write(f"Detection threshold: noise_floor + {margin_db:.1f} dB\n")
        f.write(f"Overall occupancy (bins above threshold): {occupancy_pct:.2f}%\n\n")
        f.write("Top persistent frequencies:\n")
        for _, row in top.iterrows():
            f.write(f"  {row['frequency_hz']/1e6:.4f} MHz : {row['occupancy_pct']:.1f}%\n")

    # Heatmap
    pivot = (
        df2.pivot_table(
            index="timestamp",
            columns="frequency_hz",
            values="power_db",
            aggfunc="mean"
        )
        .sort_index()
    )

    plt.figure()
    plt.imshow(
        pivot.to_numpy(),
        aspect="auto",
        origin="lower",
        extent=[pivot.columns.min()/1e6, pivot.columns.max()/1e6, 0, len(pivot.index)]
    )
    plt.xlabel("Frequency (MHz)")
    plt.ylabel("Time index")
    plt.title("Spectrum Power Heatmap (rtl_power)")
    plt.colorbar(label="Power (dB)")
    plt.tight_layout()
    plt.savefig("figures/spectrum_heatmap.png", dpi=200)
    plt.close()

    # Noise floor trend
    plt.figure()
    plt.plot(nf["timestamp"], nf["noise_floor_db"])
    plt.xlabel("Time")
    plt.ylabel("Estimated Noise Floor (dB)")
    plt.title("Noise Floor vs Time")
    plt.tight_layout()
    plt.savefig("figures/noise_floor_trend.png", dpi=200)
    plt.close()

    print(f"Wrote {out_txt.resolve()}")
    print("Wrote reports/top_frequencies.csv")
    print("Wrote figures/spectrum_heatmap.png")
    print("Wrote figures/noise_floor_trend.png")

if __name__ == "__main__":
    main()
