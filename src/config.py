# src / config.py
from __future__ import annotations
from dataclasses import dataclass, replace
from pathlib import Path

@dataclass(frozen=True)
class ToolPaths:
    rtl_power: str = r"C:\rtl-sdr\rtl-sdr-64bit-20260104\rtl_power.exe"
    rtl_sdr: str   = r"C:\rtl-sdr\rtl-sdr-64bit-20260104\rtl_sdr.exe"
    rtl_fm: str    = r"C:\rtl-sdr\rtl-sdr-64bit-20260104\rtl_fm.exe"



@dataclass(frozen=True)
class PrescanConfig:
    #candidate selecttion 
    min_snr_db: float = 10.0 # peak - noise floor
    min_occupancy_pct: float = 40.0 
    max_candidates: int = 10
    edge_guard_bins: int = 2

@dataclass(frozen=True)
class ScanConfig:
    # spectrum scan settings
    f_start_hz: int = int(88e6)
    f_stop_hz: int = int(108e6)
    bin_hz: int = int(25e3) # bin width in rtl power
    interval_s: int = 10 # seconds between measurements
    duration_s: int = 300 # total scan duration
    gain_db: int = 20 # RTL gain

    def rtl_power_exit_str(self) -> str:
        return f"{self.duration_s}s"
    

@dataclass(frozen=True)
class IQConfig:
    # IQ capture settings
    center_hz: int = int(99.5e6) # default fallback if prescan not run
    samp_rate: int = int(1.024e6) 
    seconds: int = 10 # duration of capture
    gain_db: int = 20 

    def num_samples(self) -> int:
        return int(self.samp_rate * self.seconds)
    
    def resolved_center_hz(self) -> int:
        """
        If prescan ran, use reports/selected_frequency_hz.txt.
        Otherwise fall back to center_hz.
        """
        p = Path("reports/selected_frequency_hz.txt")
        if p.exists():
            try:
                return int(p.read_text(encoding="utf-8").strip())
            except ValueError:
                return self.center_hz
        return self.center_hz

@dataclass(frozen=True)
class ProjectConfig:
    scan: ScanConfig = ScanConfig()
    prescan: PrescanConfig = PrescanConfig()
    tools: ToolPaths = ToolPaths()
    iq: IQConfig = IQConfig()

    def with_iq_center(self, center_hz: int) -> "ProjectConfig":
        # create a modified copy (functional style, immutable dataclasses)
        return replace(self, iq=replace(self.iq, center_hz=int(center_hz)))

    def snapshot_text(self) -> str:
        # stable, report-friendly snapshot
        return (
            "ProjectConfig\n"
            "=============\n"
            f"Scan: f_start={self.scan.f_start_hz} Hz, f_stop={self.scan.f_stop_hz} Hz, "
            f"bin={self.scan.bin_hz} Hz, interval={self.scan.interval_s}s, "
            f"duration={self.scan.duration_s}s, gain={self.scan.gain_db} dB\n"
            f"Prescan: min_snr={self.prescan.min_snr_db} dB, "
            f"min_occ={self.prescan.min_occupancy_pct}%, "
            f"max_candidates={self.prescan.max_candidates}, "
            f"edge_guard_bins={self.prescan.edge_guard_bins}\n"
            f"IQ: center={self.iq.center_hz} Hz, fs={self.iq.samp_rate} Hz, "
            f"seconds={self.iq.seconds}, gain={self.iq.gain_db} dB\n"
        )

def write_config_snapshot(cfg: ProjectConfig, out_path: Path = Path("reports/config_snapshot.txt")) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(cfg.snapshot_text(), encoding="utf-8")


CONFIG = ProjectConfig()