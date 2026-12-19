"""Loopback-only preview. No persistence, remote tools or orders."""

import json, argparse, re, os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from generate import RULE
from grounded import grounded, clean
from product_check import needs_product_confirmation
from evaluate import inspect_result
from replay import replay


def predict(data):
    names, values, msg = data["names"], data["values"], data["message"]
    if not (
        type(names) == type(values) == list
        and len(names) == len(values) == 3
        and all(
            type(x) == str
            and 0 < len(x) <= 32
            and all(c.isalnum() or c in "- .ʼ" or "\u0900" <= c <= "\u097f" for c in x)
            and x.strip()
            for x in names
        )
        and len(set(n.strip().casefold() for n in names)) == 3
        and all(type(v) == int and 0 <= v <= 999 for v in values)
    ):
        raise ValueError(
            "Provide three distinct product names and integer counts between 0 and 999."
        )
    if (
        not isinstance(msg, str)
        or len(msg) > 400
        or not all(s.strip() for s in msg.split("/"))
        or msg.count("/") > 2
    ):
        raise ValueError("Enter one to three turns separated by /.")
    names = [" ".join(n.split()) for n in names]
    msg = " / ".join(" ".join(t.split()) for t in msg.split("/"))
    cart = dict(zip("ABC", values))
    prompt = (
        RULE
        + "\nCart: "
        + ", ".join(f"{k}={label} ({cart[k]})" for k, label in zip(cart, names))
        + "\nCustomer: "
        + msg
    )
    tokens = tok.apply_chat_template(
        [dict(role="user", content=prompt)],
        enable_thinking=False,
        add_generation_prompt=True,
        tokenize=True,
    )
    raw = generate(model, tok, prompt=tokens, max_tokens=64)
    return preview(names, values, msg, raw)


def preview(names, values, msg, raw):
    cart = dict(zip("ABC", values))
    p, reasons = grounded(names, values, msg, raw)
    if p is not None:
        for i,turn in enumerate(msg.split("/")):
            if (i and p[i] == [["ask"]] and len(p[i-1]) == 1
                    and p[i-1][0][0] == "set" and p[i-1][0][2] == 0
                    and re.fullmatch(r"(?:अरे[ ,]+)?वापस रख (?:दो|दीजिए)[।.!]?",clean(turn))):
                p[i] = [["undo"]]
                reasons[i] = "restore the last removed product"
            if p[i] != [["ask"]] and needs_product_confirmation(names,turn):
                reasons[i] = "confirm the exact product name"
                if i == len(p)-1:
                    p[i] = [["ask"]]
                else:
                    p = None
                break
    evidence = dict(raw=raw, program=p, reasons=reasons)
    if p is None:
        return dict(**evidence, status="invalid", steps=[], final=values)
    dummy = dict(
        cart=cart,
        completion=json.dumps([[]] * (1 + msg.count("/"))),
        status="",
        final=cart,
    )
    if not inspect_result(dummy, json.dumps(p))["valid"]:
        return dict(**evidence, status="invalid", steps=[], final=values)
    steps = []
    for i in range(len(p)):
        status, state, stop = replay(cart, p[: i + 1])
        steps.append(dict(ops=p[i], counts=list(state.values()), reason=reasons[i]))
        if stop:
            break
    return dict(**evidence, status=status, steps=steps, final=list(state.values()))


class Handler(BaseHTTPRequestHandler):
    def send(self, code, obj):
        out = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def do_GET(self):
        if self.path == "/health":
            return self.send(200, {"model": args.label})
        if self.path != "/":
            return self.send(404, {})
        out = Path(__file__).with_name("index.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def do_POST(self):
        port = self.server.server_port
        if (
            self.path != "/interpret"
            or self.headers.get("Host") != f"127.0.0.1:{port}"
            or self.headers.get("Origin", "") not in ("", f"http://127.0.0.1:{port}")
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send(403, {})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 6000:
                raise ValueError("Request too large.")
            self.send(200, predict(json.loads(self.rfile.read(n))))
        except (KeyError, TypeError, ValueError) as exc:
            self.send(400, {"error": str(exc)})


if __name__ == "__main__":
    from mlx_lm import load, generate

    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--adapter")
    ap.add_argument("--port", type=int, default=8771)
    ap.add_argument("--label", default="Qwen base")
    args = ap.parse_args()
    model, tok = load(args.model, adapter_path=args.adapter)
    print(f"Local preview at http://127.0.0.1:{args.port}", flush=True)
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
