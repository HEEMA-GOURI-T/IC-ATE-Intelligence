"""Simulation, limits, binning, yield and statistics. All generated data is simulated."""
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

SPEC = yaml.safe_load((Path(__file__).parents[1] / "config/test_specifications.yaml").read_text())
# test id: (nominal, sigma, change per deg C)
MODEL = {"T010": (1.2, .12, .002), "T020": (0, .8, .012), "T030": (80, 25, -.3), "T040": (0, 7, .03),
         "T050": (3.9, .08, -.001), "T060": (-3.9, .08, .001), "T070": (100, 2.5, -.03), "T080": (95, 4, -.02),
         "T090": (96, 4, -.02), "T100": (11, .025, 0), "T110": (1.1, .07, -.0015), "T120": (.6, .05, .0003),
         "T130": (62, 4, -.03), "T140": (36, 3, .05), "T150": (380, 35, .6), "T160": (0, .15, .002)}
HARD_BIN = {"functional": 2, "parametric": 3, "current": 4, "leakage": 4}
BIN_NAMES = {1: "pass", 2: "functional", 3: "parametric", 4: "current/leakage", 5: "multiple", 6: "retest/invalid"}


def generate(wafers=10, grid=20, temp=25.0, seed=1, noise=0.1, faults=True):
    """Long table: one row per die, attempt and test."""
    rng = np.random.default_rng(seed)
    axis = np.arange(grid) - (grid - 1) / 2
    xy = np.array([(x, y) for x in axis for y in axis if np.hypot(x, y) <= grid / 2])
    radius = np.hypot(*xy.T) / (grid / 2)
    frames = []
    for w in range(1, wafers + 1):
        retest = rng.random(len(xy)) < .005
        for t in SPEC["tests"]:
            tid = t["id"]
            nom, sd, tc = MODEL[tid]
            v = nom + tc * (temp - 25) + rng.normal(0, .2 * sd) + rng.normal(0, sd, len(xy))
            if faults and tid == "T020":
                v += 2.2 * sd * (radius > .85)                      # edge ring
            if faults and tid == "T160" and w == 3:
                v += 1.3 * (np.hypot(xy[:, 0] - 3, xy[:, 1] - 3) < 3)  # leakage cluster
            v += rng.normal(0, noise * sd, len(xy))
            lim = {**t, **(SPEC["over_temperature_overrides"].get(tid, {}) if temp != 25 else {})}
            base = pd.DataFrame({"wafer": f"W{w:02d}", "x": (xy[:, 0] + grid / 2).astype(int),
                                 "y": (xy[:, 1] + grid / 2).astype(int), "attempt": 1, "test_id": tid,
                                 "name": t["name"], "unit": t["unit"], "category": t["category"],
                                 "value": v, "lsl": lim.get("lsl"), "usl": lim.get("usl")})
            again = base[retest].assign(attempt=2)
            base.loc[retest & (tid == "T010"), "value"] = np.nan   # simulated contact fault
            frames += [base, again]
    df = pd.concat(frames, ignore_index=True)
    return df.astype({"lsl": float, "usl": float})


def check(df):
    """Add 'valid' and 'fail'. Limits are inclusive."""
    out = df.copy()
    out["valid"] = np.isfinite(out.value)
    out["fail"] = out.valid & ((out.value < out.lsl) | (out.value > out.usl))
    return out


def dies(df):
    """One row per die and attempt with its hard bin."""
    def one(g):
        failed = g[g.fail]
        if not g.valid.all():
            return 6
        if len(failed) == 0:
            return 1
        return 5 if len(failed) > 1 else HARD_BIN.get(failed.category.iloc[0], 3)
    keys = ["wafer", "x", "y", "attempt"]
    return pd.Series({k: one(g) for k, g in check(df).groupby(keys)}, name="bin").rename_axis(keys).reset_index()


def final(d):
    return d.sort_values("attempt").drop_duplicates(["wafer", "x", "y"], keep="last")


def yields(d):
    first = d.sort_values("attempt").drop_duplicates(["wafer", "x", "y"])
    return {"dies": len(first), "first_pass": 100 * (first.bin == 1).mean(), "final": 100 * (final(d).bin == 1).mean()}


def capability(values, lsl, usl):
    """Device-level Pp/Ppk (overall sigma), not validated process capability."""
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    if len(v) < 30 or v.std(ddof=1) == 0 or (np.isnan(lsl) and np.isnan(usl)) or lsl >= usl:
        return None
    mean, sd = v.mean(), v.std(ddof=1)
    sides = [s for s in ((usl - mean) / (3 * sd), (mean - lsl) / (3 * sd)) if not np.isnan(s)]
    return {"n": len(v), "mean": mean, "sigma": sd, "Pp": (usl - lsl) / (6 * sd), "Ppk": min(sides)}


def imr_limits(series):
    s = np.asarray(series, float)
    mr = np.abs(np.diff(s)).mean()
    return s.mean() - 2.66 * mr, s.mean(), s.mean() + 2.66 * mr
