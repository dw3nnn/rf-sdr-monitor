# src/scan_rtl_power.py

import subprocess
from pathlib import Path
from src.config import CONFIG  # only import CONFIG

def main():
    # Ensure output folder exists
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("reports").mkdir(parents=True, exist_ok=True)

    # Optional: write a small config snapshot (no dependency on config helpers)
    (Path("reports") / "config_snapshot.txt").write_text(
        CONFIG.snapshot_text(), encoding="utf-8"
    )

    out_csv = Path("data/raw/rtl_power_fm.csv")

    cmd = [
        CONFIG.tools.rtl_power,  # must be full path to rtl_power.exe
        "-f", f"{CONFIG.scan.f_start_hz}:{CONFIG.scan.f_stop_hz}:{CONFIG.scan.bin_hz}",
        "-i", str(CONFIG.scan.interval_s),
        "-e", CONFIG.scan.rtl_power_exit_str(),
        "-g", str(CONFIG.scan.gain_db),
        str(out_csv),
    ]

    print("Running command:")
    print(" ".join(cmd))

    subprocess.run(cmd, check=True)
    print(f"Scan complete. Raw output: {out_csv.resolve()}")

if __name__ == "__main__":
    main()
