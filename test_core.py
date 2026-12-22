import io
import struct
import numpy as np
import pandas as pd
from core import engine, stdf


def row(value, attempt=1, test="T020"):
    return dict(wafer="W1", x=0, y=0, attempt=attempt, test_id=test, name="v", unit="mV",
                category="parametric", value=value, lsl=-3.0, usl=3.0)


def test_limits_are_inclusive():
    out = engine.check(pd.DataFrame([row(v) for v in (-3, 3, -3.01, 3.01, np.nan)]))
    assert out.fail.tolist() == [False, False, True, True, False]
    assert out.valid.tolist()[-1] is False


def test_first_pass_and_final():
    y = engine.yields(engine.dies(pd.DataFrame([row(9, 1), row(0, 2)])))
    assert (y["dies"], y["first_pass"], y["final"]) == (1, 0, 100)


def test_capability():
    v = np.tile([-1.0, 1.0], 50)
    assert np.isclose(engine.capability(v, -3, 3)["Ppk"], 1 / v.std(ddof=1))
    assert engine.capability(np.ones(50), -3, 3) is None


def test_seed_reproducible():
    pd.testing.assert_frame_equal(engine.generate(2, 10), engine.generate(2, 10))


def rec(typ, sub, body):
    return struct.pack("<HBB", len(body), typ, sub) + body


def test_stdf():
    ptr = struct.pack("<IBBBBf", 20, 1, 1, 0, 0, 1.5) + b"\x03vos\x00" + struct.pack("<Bbbbff", 0, 0, 0, 0, -3, 3) + b"\x02mV"
    prr = struct.pack("<BBBHHHhhI", 1, 1, 0, 1, 1, 1, 4, 5, 10) + b"\x011"
    data = rec(0, 10, b"\x02\x04") + rec(5, 10, b"\x01\x01") + rec(15, 10, ptr) + rec(5, 20, prr)
    df, _ = stdf.read(io.BytesIO(data))
    assert df[["x", "y", "value", "lsl", "usl"]].values.tolist() == [[4, 5, 1.5, -3, 3]]
