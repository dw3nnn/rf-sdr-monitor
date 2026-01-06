# src/capture_iq.py

from pathlib import Path
import subprocess
from datetime import datetime
from src.config import CONFIG

def main():
    Path("data/iq").mkdir(parents=True, exist_ok=True)
    Path("reports").mkdir(parents=True, exist_ok=True)

    # Choose center frequency (selected if present, otherwise fallback)
    f_hz = CONFIG.iq.resolved_center_hz()

    out_path = Path("data/iq") / f"iq_{f_hz}.bin"
    meta_path = Path("reports") / f"iq_capture_{f_hz}.txt"

    num_samples = CONFIG.iq.num_samples()

    cmd = [
        CONFIG.tools.rtl_sdr,
        "-f", str(f_hz),
        "-s", str(CONFIG.iq.samp_rate),
        "-g", str(CONFIG.iq.gain_db),
        "-n", str(num_samples),
        str(out_path),
    ]

    print("Running command:")
    print(" ".join(cmd))

    subprocess.run(cmd, check=True)

    # Basic capture record (traceability)
    meta = "\n".join([
        "IQ Capture Record",
        "=================",
        f"Timestamp: {datetime.now().isoformat(timespec='seconds')}",
        f"Center frequency: {f_hz} Hz ({f_hz/1e6:.4f} MHz)",
        f"Sample rate: {CONFIG.iq.samp_rate} Hz",
        f"Duration: {CONFIG.iq.seconds} s",
        f"Num samples: {num_samples}",
        "Format: rtl_sdr unsigned 8-bit interleaved IQ (I,Q,I,Q...)",
        f"Output file: {out_path.as_posix()}",
    ]) + "\n"
    meta_path.write_text(meta, encoding="utf-8")

    print(f"\nIQ capture complete: {out_path.resolve()}")
    print(f"Wrote metadata: {meta_path.resolve()}")

if __name__ == "__main__":
    main()
