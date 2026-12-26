# ruff: noqa: E501
"""Minimal reader of old Excel files (.xls, BIFF8), standard library only: numbers and texts of every sheet.
Written because no reader is installed and the task allowed no other download. Used by vint_data.py."""

import struct
from pathlib import Path


def _stream(b: bytes) -> bytes:
    """The Workbook stream of the compound file."""
    if b[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ValueError("not a compound file")
    size = 1 << struct.unpack_from("<H", b, 30)[0]
    n_fat, dir0 = struct.unpack_from("<I", b, 44)[0], struct.unpack_from("<I", b, 48)[0]
    difat0, n_difat = struct.unpack_from("<I", b, 68)[0], struct.unpack_from("<I", b, 72)[0]

    def sec(i):
        return b[512 + i * size if size == 512 else (i + 1) * size :][:size]

    difat = list(struct.unpack_from("<109I", b, 76))
    for _ in range(n_difat):
        x = struct.unpack(f"<{size // 4}I", sec(difat0))
        difat, difat0 = difat + list(x[:-1]), x[-1]
    fat = []
    for i in difat[:n_fat]:
        fat += struct.unpack(f"<{size // 4}I", sec(i))

    def chain(i):
        out = []
        while i < 0xFFFFFFFA:
            out.append(sec(i))
            i = fat[i]
        return b"".join(out)

    d = chain(dir0)
    for k in range(0, len(d), 128):
        n = struct.unpack_from("<H", d, k + 64)[0]
        name = d[k : k + max(n - 2, 0)].decode("utf-16-le")
        if name in ("Workbook", "Book"):
            start, length = struct.unpack_from("<I", d, k + 116)[0], struct.unpack_from("<I", d, k + 120)[0]
            if length < 4096:
                raise ValueError("small stream, not supported")
            return chain(start)[:length]
    raise ValueError("no workbook stream")


def _rk(v: int) -> float:
    x = float(struct.unpack("<i", struct.pack("<I", v))[0] >> 2) if v & 2 else struct.unpack("<d", b"\0\0\0\0" + struct.pack("<I", v & 0xFFFFFFFC))[0]
    return x / 100 if v & 1 else x


def _strings(parts: list[bytes]) -> list[str]:
    """Shared string table, which may run over several records (each continued text repeats its flag byte)."""
    n = struct.unpack_from("<I", parts[0], 4)[0]
    p, i, out = 0, 8, []

    def step(k):
        nonlocal p, i
        r = b""
        while len(r) < k:
            if i >= len(parts[p]):
                p, i = p + 1, 0
            t = parts[p][i : i + k - len(r)]
            r, i = r + t, i + len(t)
        return r

    for _ in range(n):
        chars, flag = struct.unpack("<HB", step(3))
        runs = struct.unpack("<H", step(2))[0] if flag & 8 else 0
        ext = struct.unpack("<I", step(4))[0] if flag & 4 else 0
        wide, s = flag & 1, ""
        while len(s) < chars:
            if i >= len(parts[p]):
                p, i = p + 1, 1
                wide = parts[p][0] & 1
            w = 2 if wide else 1
            t = parts[p][i : i + (chars - len(s)) * w]
            i += len(t)
            s += t.decode("utf-16-le" if wide else "latin-1")
        step(4 * runs + ext)
        out.append(s)
    return out


def read(path) -> dict[str, dict[tuple[int, int], object]]:
    """{sheet: {(row, column): value}}"""
    s = _stream(Path(path).read_bytes())
    rec, i = [], 0
    while i + 4 <= len(s):
        t, n = struct.unpack_from("<HH", s, i)
        rec.append((i, t, s[i + 4 : i + 4 + n]))
        i += 4 + n
    names, sst = {}, []
    for k, (_, t, d) in enumerate(rec):
        if t == 0x85:
            wide, n = d[7] & 1, d[6]
            names[struct.unpack_from("<I", d, 0)[0]] = d[8 : 8 + n * (1 + wide)].decode("utf-16-le" if wide else "latin-1")
        elif t == 0xFC:
            parts = [d]
            while rec[k + len(parts)][1] == 0x3C:
                parts.append(rec[k + len(parts)][2])
            sst = _strings(parts)
    out, cur = {}, None
    for pos, t, d in rec:
        if t == 0x809:
            cur = out.setdefault(names[pos], {}) if pos in names else None
        if cur is None:
            continue
        if t == 0x203:
            r, c, _, v = struct.unpack("<HHHd", d)
            cur[r, c] = v
        elif t == 0x27E:
            r, c, _, v = struct.unpack("<HHHI", d)
            cur[r, c] = _rk(v)
        elif t == 0xBD:
            r, c = struct.unpack_from("<HH", d, 0)
            for j in range((len(d) - 6) // 6):
                cur[r, c + j] = _rk(struct.unpack_from("<I", d, 6 + 6 * j)[0])
        elif t == 0xFD:
            r, c, _, v = struct.unpack("<HHHI", d)
            cur[r, c] = sst[v]
        elif t == 0x06:
            r, c = struct.unpack_from("<HH", d, 0)
            if d[12:14] != b"\xff\xff":
                cur[r, c] = struct.unpack_from("<d", d, 6)[0]
    return out
