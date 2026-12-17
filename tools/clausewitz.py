"""Small strict structural reader; not an EU4 engine/semantic validator."""

import re
from dataclasses import dataclass
from pathlib import Path

TOKEN = re.compile(r'\s+|#[^\n]*|"(?:\\.|[^"\\])*"|[{}]|\?=|[=<>!]+|[^\s{}=<>!#"?]+')
OPERATORS = {"=", "<", ">", "<=", ">=", "!=", "?="}


def is_operator(token):
    return token in OPERATORS or bool(re.fullmatch(r"[=<>!]+", token))


def read(path):
    data = Path(path).read_bytes()
    try:
        return data.decode("utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError:
        return data.decode("cp1252").replace("\r\n", "\n")


@dataclass
class Node:
    key: str
    op: str
    value: object
    start: int
    end: int


def parse(text):
    ts = []
    pos = 0
    for m in TOKEN.finditer(text):
        if m.start() != pos:
            raise ValueError(f"unrecognized token at {pos}")
        pos = m.end()
        if not m[0].isspace() and not m[0].startswith("#"):
            ts.append((m[0], m.start(), m.end()))
    if pos != len(text):
        raise ValueError(f"unrecognized tail at {pos}")
    i = 0

    def block(nested=False):
        nonlocal i
        nodes = []
        while i < len(ts):
            t, start, end = ts[i]
            if t == "}":
                if not nested:
                    raise ValueError(f"extra closing brace at {start}")
                i += 1
                return nodes, end
            if t == "{":
                raise ValueError(f"unexpected opening brace at {start}")
            if is_operator(t):
                raise ValueError(f"operator without key at {start}: {t}")
            i += 1
            if i < len(ts) and is_operator(ts[i][0]):
                if ts[i][0] not in OPERATORS:
                    raise ValueError(f"invalid operator at {ts[i][1]}: {ts[i][0]}")
                op = ts[i][0]
                i += 1
                if i == len(ts):
                    raise ValueError("missing value")
                v, _, end = ts[i]
                i += 1
                if v == "{":
                    v, end = block(True)
                elif v == "}":
                    raise ValueError("missing value before closing brace")
                elif is_operator(v):
                    raise ValueError(f"operator used as value at {ts[i - 1][1]}: {v}")
                nodes.append(Node(t, op, v, start, end))
            else:
                nodes.append(Node(t, "", None, start, end))
        if nested:
            raise ValueError("unclosed block")
        return nodes, len(text)

    return block()[0]


def indexed(nodes):
    counts = {}
    result = {}
    for n in nodes:
        idx = counts.get(n.key, 0)
        counts[n.key] = idx + 1
        result[(n.key, idx)] = n
    return result


def diff(a, b, path=""):
    aa, bb = indexed(a), indexed(b)
    out = []
    for key in aa.keys() | bb.keys():
        p = path + "/" + key[0] + (f"[{key[1]}]" if key[1] else "")
        x, y = aa.get(key), bb.get(key)
        if x is None or y is None:
            out.append((p, x.value if x else "<absent>", y.value if y else "<absent>"))
        elif isinstance(x.value, list) and isinstance(y.value, list):
            if x.op != y.op:
                out.append((p + "/operator", x.op, y.op))
            out.extend(diff(x.value, y.value, p))
        elif (x.op, x.value) != (y.op, y.value):
            out.append((p, x.value, y.value))
    return sorted(out, key=lambda v: v[0])


def find(nodes, *path):
    for key in path:
        matches = [n for n in nodes if n.key == key]
        if len(matches) != 1:
            raise ValueError(f"nonunique path {path}: {key}")
        node = matches[0]
        nodes = node.value
    return node


def walk(nodes):
    for node in nodes:
        yield node
        if isinstance(node.value, list):
            yield from walk(node.value)


def render(nodes, level=0):
    out = []
    pad = "\t" * level
    for node in nodes:
        if isinstance(node.value, list):
            out.append(
                f"{pad}{node.key} {node.op} {{\n{render(node.value, level + 1)}{pad}}}\n"
            )
        elif node.op:
            out.append(f"{pad}{node.key} {node.op} {node.value}\n")
        else:
            out.append(pad + node.key + "\n")
    return "".join(out)


def format_script(text):
    """Canonical layout for owned scripts, retaining every comment in order."""
    nodes = parse(text)
    comments = [(m.start(), m[0]) for m in TOKEN.finditer(text) if m[0].startswith("#")]
    cursor = 0
    output = []

    def emit_comments(before, level):
        nonlocal cursor
        while cursor < len(comments) and comments[cursor][0] < before:
            output.append("\t" * level + comments[cursor][1] + "\n")
            cursor += 1

    def emit(items, level):
        pad = "\t" * level
        for node in items:
            emit_comments(node.start, level)
            if isinstance(node.value, list):
                output.append(f"{pad}{node.key} {node.op} {{\n")
                emit(node.value, level + 1)
                emit_comments(node.end, level + 1)
                output.append(pad + "}\n")
            else:
                output.append(render([node], level))
                emit_comments(node.end, level)

    emit(nodes, 0)
    emit_comments(len(text) + 1, 0)
    return "".join(output)


def pack(node):
    return {
        "key": node.key,
        "op": node.op,
        "value": [pack(c) for c in node.value]
        if isinstance(node.value, list)
        else node.value,
    }


def unpack(data):
    value = data["value"]
    return Node(
        data["key"],
        data["op"],
        [unpack(c) for c in value] if isinstance(value, list) else value,
        0,
        0,
    )


if __name__ == "__main__":
    import sys

    base, mod = map(Path, sys.argv[1:3])
    for p in sorted(mod.glob("common/**/*.txt")):
        q = base / p.relative_to(mod)
        if q.exists():
            changes = diff(parse(read(q)), parse(read(p)))
            print("\nFILE", p.relative_to(mod), "changes", len(changes))
            for path, a, b in changes:
                print(path, ":", str(a)[:300], "=>", str(b)[:300])
