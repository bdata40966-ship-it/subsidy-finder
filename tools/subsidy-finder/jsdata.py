"""cert.html / index.html 안의 JS 객체 리터럴을 파이썬 dict로 읽고, 다시 JS/JSON으로 씁니다.

두 파일에 인라인으로 들어 있는 CERTS·MAJOR_RECS·MAJORS·NCS_TO_MAJOR·QNET_2025 데이터를
손으로 다시 옮겨 적지 않고 그대로 읽어 오기 위한 최소 토크나이저입니다.
"""
import json
import re

_IDENT = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")


class ParseError(Exception):
    pass


class _Tokenizer:
    def __init__(self, src):
        self.src = src
        self.i = 0
        self.n = len(src)

    def tokens(self):
        out = []
        s, n = self.src, self.n
        i = 0
        while i < n:
            c = s[i]
            if c in " \t\r\n":
                i += 1
                continue
            if c == "/" and i + 1 < n and s[i + 1] == "/":
                j = s.find("\n", i)
                i = n if j < 0 else j
                continue
            if c == "/" and i + 1 < n and s[i + 1] == "*":
                j = s.find("*/", i + 2)
                i = n if j < 0 else j + 2
                continue
            if c in "{}[]:,":
                out.append((c, c))
                i += 1
                continue
            if c in "'\"":
                quote = c
                i += 1
                buf = []
                while i < n:
                    ch = s[i]
                    if ch == "\\":
                        nxt = s[i + 1]
                        buf.append({"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"', "/": "/"}.get(nxt, nxt))
                        i += 2
                        continue
                    if ch == quote:
                        i += 1
                        break
                    buf.append(ch)
                    i += 1
                else:
                    raise ParseError("unterminated string")
                out.append(("str", "".join(buf)))
                continue
            m = _IDENT.match(s, i)
            if m:
                word = m.group(0)
                out.append(("word", word))
                i = m.end()
                continue
            m = re.match(r"-?\d+(\.\d+)?([eE][+-]?\d+)?", s[i:])
            if m:
                out.append(("num", m.group(0)))
                i += m.end()
                continue
            raise ParseError(f"unexpected char {c!r} at {i}: {s[max(0,i-40):i+40]!r}")
        return out


def parse(src):
    toks = _Tokenizer(src).tokens()
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else (None, None)

    def take():
        nonlocal pos
        tok = toks[pos]
        pos += 1
        return tok

    def value():
        nonlocal pos
        kind, val = take()
        if kind == "{":
            obj = {}
            while True:
                kind, val = peek()
                if kind == "}":
                    take()
                    return obj
                if kind == "str":
                    take()
                    key = val
                elif kind == "word":
                    take()
                    key = val
                else:
                    raise ParseError(f"bad key {kind} {val!r} at token {pos}")
                k2, _ = take()
                if k2 != ":":
                    raise ParseError(f"expected ':' got {k2} at token {pos}")
                obj[key] = value()
                k3, _ = peek()
                if k3 == ",":
                    take()
        if kind == "[":
            arr = []
            while True:
                kind, _ = peek()
                if kind == "]":
                    take()
                    return arr
                arr.append(value())
                k3, _ = peek()
                if k3 == ",":
                    take()
        if kind == "str":
            return val
        if kind == "num":
            return float(val) if ("." in val or "e" in val or "E" in val) else int(val)
        if kind == "word":
            if val == "true":
                return True
            if val == "false":
                return False
            if val == "null":
                return None
            raise ParseError(f"unexpected word {val!r} at token {pos}")
        raise ParseError(f"unexpected token {kind} {val!r} at token {pos}")

    result = value()
    if pos != len(toks):
        raise ParseError(f"trailing tokens at {pos}: {toks[pos:pos+5]}")
    return result


def extract(src, var_name):
    """`const NAME = <literal>;` 안의 리터럴 텍스트를 잘라 돌려줍니다."""
    for prefix in (f"const {var_name} = ", f"let {var_name} = ", f"var {var_name} = "):
        start = src.find(prefix)
        if start >= 0:
            break
    else:
        raise ParseError(f"{var_name} not found")
    i = start + len(prefix)
    n = len(src)
    depth = 0
    while i < n:
        c = src[i]
        if c in "'\"":
            q = c
            i += 1
            while i < n:
                if src[i] == "\\":
                    i += 2
                    continue
                if src[i] == q:
                    break
                i += 1
            i += 1
            continue
        if c in "{[(":
            depth += 1
        elif c in "}])":
            depth -= 1
            if depth == 0:
                return src[start + len(prefix):i + 1]
        i += 1
    raise ParseError(f"{var_name}: unbalanced literal")


def js_dump(obj, indent=2):
    """JS 객체 리터럴로 씁니다(키는 필요한 경우에만 따옴표)."""
    def is_ident(k):
        return bool(_IDENT.fullmatch(k)) and k not in ("true", "false", "null")

    def enc(v, level):
        pad = " " * (indent * level)
        pad_in = " " * (indent * (level + 1))
        if isinstance(v, dict):
            if not v:
                return "{}"
            items = []
            for k, val in v.items():
                key = k if is_ident(k) else json.dumps(k, ensure_ascii=False)
                items.append(f"{pad_in}{key}: {enc(val, level + 1)}")
            return "{\n" + ",\n".join(items) + "\n" + pad + "}"
        if isinstance(v, list):
            if not v:
                return "[]"
            items = [f"{pad_in}{enc(x, level + 1)}" for x in v]
            return "[\n" + ",\n".join(items) + "\n" + pad + "]"
        if isinstance(v, str):
            return json.dumps(v, ensure_ascii=False)
        if isinstance(v, bool):
            return "true" if v else "false"
        if v is None:
            return "null"
        if isinstance(v, float):
            return repr(v)
        return str(v)

    return enc(obj, 0)
