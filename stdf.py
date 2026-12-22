"""Minimal streaming STDF V4 reader: FAR, WIR, PIR, PTR, PRR. Other records are counted."""
import struct
from collections import Counter
import numpy as np
import pandas as pd


class Buf:
    def __init__(self, data, end):
        self.d, self.e, self.i = data, end, 0

    def num(self, fmt):
        n = struct.calcsize(fmt)
        if self.i + n > len(self.d):
            return None
        value = struct.unpack_from(self.e + fmt, self.d, self.i)[0]
        self.i += n
        return value

    def text(self):
        n = self.num("B") or 0
        raw = self.d[self.i:self.i + n]
        self.i += n
        return raw.decode("ascii", "replace")


def read(stream):
    head = stream.read(6)
    if len(head) < 6 or head[2:4] != bytes([0, 10]) or head[5] != 4:
        raise ValueError("Not an STDF V4 file")
    end = ">" if head[4] == 1 else "<"
    rows, open_parts, defaults, counts, seen = [], {}, {}, Counter(), Counter()
    wafer = "unknown"
    while (header := stream.read(4)):
        if len(header) < 4:
            raise ValueError("Truncated record header")
        length, typ, sub = struct.unpack(end + "HBB", header)
        data = stream.read(length)
        if len(data) < length:
            raise ValueError("Truncated record")
        b, kind = Buf(data, end), (typ, sub)
        counts[kind] += 1
        if kind == (2, 10):
            b.num("B"), b.num("B"), b.num("I")
            wafer = b.text()
        elif kind == (5, 10):
            open_parts[(b.num("B"), b.num("B"))] = []
        elif kind == (15, 10):
            number, site = b.num("I"), (b.num("B"), b.num("B"))
            flag, _, result = b.num("B"), b.num("B"), b.num("f")
            name, _ = b.text(), b.text()
            opt = b.num("B")
            b.num("b"), b.num("b"), b.num("b")
            lo, hi = b.num("f"), b.num("f")
            unit = b.text()
            first = defaults.setdefault(number, {"name": name, "unit": unit, "lsl": np.nan, "usl": np.nan})
            if opt is not None:
                if lo is not None and not opt & 0x50 and np.isnan(first["lsl"]):
                    first["lsl"] = lo
                if hi is not None and not opt & 0xA0 and np.isnan(first["usl"]):
                    first["usl"] = hi
            limits = dict(first)
            if opt is not None:
                if opt & 0x40:
                    limits["lsl"] = np.nan
                elif lo is not None and not opt & 0x10:
                    limits["lsl"] = lo
                if opt & 0x80:
                    limits["usl"] = np.nan
                elif hi is not None and not opt & 0x20:
                    limits["usl"] = hi
            bad = result is None or flag & 0x3E
            open_parts.setdefault(site, []).append(
                {"test_id": str(number), "category": "parametric", "value": np.nan if bad else result, **limits})
        elif kind == (5, 20):
            site = (b.num("B"), b.num("B"))
            b.num("B"), b.num("H"), b.num("H"), b.num("H")
            x, y = b.num("h"), b.num("h")
            b.num("I")
            part = b.text()
            if x is None or y is None or -32768 in (x, y):
                x, y = -1, part or f"record{counts[kind]}"
            seen[(wafer, x, y)] += 1
            rows += [{"wafer": wafer, "x": x, "y": y, "attempt": seen[(wafer, x, y)], **r}
                     for r in open_parts.pop(site, [])]
    return pd.DataFrame(rows), {f"{t}/{s}": n for (t, s), n in counts.items()}
