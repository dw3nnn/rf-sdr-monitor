# src/sel_candidate_freq.py
# Select a strong, persistent frequency bin from Phase A scan data.

from pathlib import Path
import numpy as np
import pandas as pd
from src.config import CONFIG

def robust_noise_floor(x: pd.Series) -> float:
    return float(np.nanmedian(x))

def main():
    Path("reports").mkdir(parents=True, exist_ok=True)

    # Load tidy scan
    df = pd.read_parquet("data/processed/scan_tidy.parquet")

    # Global noise floor (robust)
    noise_floor_db = robust_noise_floor(df["power_db"])

    # Selection knobs (tune later)
    min_snr_db = CONFIG.prescan.min_snr_db
    min_occupancy_pct = CONFIG.prescan.min_occupancy_pct
    max_candidates = CONFIG.prescan.max_candidates
    edge_guard_bins = CONFIG.prescan.edge_guard_bins

    tmp = df.copy()
    tmp["snr_proxy_db"] = tmp["power_db"] - noise_floor_db
    tmp["is_signal"] = tmp["snr_proxy_db"] >= min_snr_db

    stats = (
        tmp.groupby("frequency_hz", as_index=False)
           .agg(
               mean_power_db=("power_db", "mean"),
               peak_power_db=("power_db", "max"),
               occupancy_pct=("is_signal", "mean"),
           )
    )
    stats["occupancy_pct"] *= 100.0
    stats["snr_proxy_db"] = stats["peak_power_db"] - noise_floor_db

    # Edge guard (optional, reduces FFT edge artifacts)
    freqs = np.sort(stats["frequency_hz"].unique())
    if edge_guard_bins > 0 and len(freqs) > 2 * edge_guard_bins:
        lo = freqs[edge_guard_bins]
        hi = freqs[-edge_guard_bins - 1]
        stats = stats[(stats["frequency_hz"] >= lo) & (stats["frequency_hz"] <= hi)]

    # Filter candidates
    cand = stats[
        (stats["snr_proxy_db"] >= min_snr_db) &
        (stats["occupancy_pct"] >= min_occupancy_pct)
    ].copy()

    cand = cand.sort_values(["occupancy_pct", "snr_proxy_db"], ascending=False)
    cand = cand.head(max_candidates)

    # Save candidate table (useful artifact)
    cand_path = Path("reports/prescan_candidates.csv")
    cand.to_csv(cand_path, index=False)

    summary_lines = [
        "Prescan Selection Summary",
        "=========================",
        f"Noise floor (median PSD): {noise_floor_db:.2f} dB",
        f"Min SNR proxy (peak - noise floor): {min_snr_db:.2f} dB",
        f"Min occupancy: {min_occupancy_pct:.1f}%",
        f"Candidates saved to: {cand_path.as_posix()}",
        "",
    ]

    if cand.empty:
        summary_lines.append("Selected frequency: NONE (no candidates met thresholds)")
        out = Path("reports/prescan_selection.txt")
        out.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
        print(out.read_text(encoding="utf-8"))
        return

    best = cand.iloc[0]
    selected_hz = int(float(best["frequency_hz"]))

    # Persist selection for downstream IQ capture
    sel_path = Path("reports/selected_frequency_hz.txt")
    sel_path.write_text(f"{selected_hz}\n", encoding="utf-8")

    summary_lines += [
        f"Selected frequency: {selected_hz/1e6:.4f} MHz",
        f"Occupancy: {float(best['occupancy_pct']):.1f}%",
        f"SNR proxy: {float(best['snr_proxy_db']):.2f} dB",
        f"Mean power: {float(best['mean_power_db']):.2f} dB",
        f"Peak power: {float(best['peak_power_db']):.2f} dB",
        f"Selection written to: {sel_path.as_posix()}",
    ]

    out = Path("reports/prescan_selection.txt")
    out.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    print(out.read_text(encoding="utf-8"))

if __name__ == "__main__":
    main()
