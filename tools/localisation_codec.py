"""EU4dll escaped CP1252-in-UTF8 localisation codec.

Protocol reference: matanki-saito/EU4dll Plugin64/escape_tool.cpp.
The readable sources stay ordinary Unicode; only runtime output is escaped.
"""

UNSAFE = {
    0xA4,
    0xA3,
    0xA7,
    0x24,
    0x5B,
    0,
    0x5C,
    0x20,
    13,
    10,
    0x22,
    0x7B,
    0x7D,
    0x40,
    0x80,
    0x7E,
    0x2F,
    0x5F,
    0xBD,
    0x3B,
    0x5D,
    0x3D,
    0x23,
    0x3F,
    0x3A,
    0x3C,
    0x3E,
    0x2A,
    0x7C,
}


def cpchar(b):
    try:
        return bytes([b]).decode("cp1252")
    except UnicodeDecodeError:
        return chr(b)


def cpbyte(c):
    try:
        return c.encode("cp1252")[0]
    except UnicodeEncodeError:
        return ord(c)


def encode(s):
    out = []
    for c in s:
        cp = ord(c)
        if cp < 256 or cpbyte(c) < 256:
            out.append(c)
            continue
        if cp > 65535:
            raise ValueError("EU4 font requires BMP characters")
        if 0x100 < cp < 0xA00:
            cp += 0xE000
        low, high = cp & 255, cp >> 8
        lo, hi = low in UNSAFE, high in UNSAFE
        out.extend(
            [
                chr(16 + lo + 2 * hi),
                cpchar((low + 14 * lo) & 255),
                cpchar((high - 9 * hi) & 255),
            ]
        )
    return "".join(out)


def decode(s):
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        i += 1
        if 16 <= ord(c) <= 19:
            if i + 1 >= len(s):
                raise ValueError(f"Truncated localisation escape at character {i - 1}")
            cp = cpbyte(s[i]) + 256 * cpbyte(s[i + 1])
            i += 2
            cp += {16: 0, 17: -14, 18: 2304, 19: 2290}[ord(c)]
            if 0xE100 < cp < 0xEA00:
                cp -= 0xE000
            out.append(chr(cp))
        else:
            out.append(c)
    return "".join(out)
