import json, re, sys
from pathlib import Path
from evaluate import load_rows, summarize
from grounded import grounded


def run(split, baseline=False):
    data = load_rows("data/" + split + ".jsonl")
    v3 = "--v3" in sys.argv
    preds = load_rows(("results/v3-" if v3 else "results/hosted-") + split + ".jsonl")
    out = []
    for r, p in zip(data, preds, strict=True):
        assert r["prompt"] == p["prompt"]
        cart, msg = p["prompt"].split("\nCart: ")[1].split("\nCustomer: ")
        items = re.findall(r"[ABC]=(.*?) \((\d+)\)", cart)
        assert len(items) == 3
        program, trace = grounded(
            [x[0] for x in items],
            [int(x[1]) for x in items],
            msg,
            None if baseline else p["output"],
            revised=v3 or "--revised" in sys.argv,
        )
        out.append(
            dict(
                prompt=p["prompt"],
                pair=p["pair"],
                output=json.dumps(program, separators=(",", ":")),
                trace=trace,
            )
        )
    dst = Path("results") / (("v3-" if v3 else "live-" if "--revised" in sys.argv else "") + ("rules-" if baseline else "grounded-") + split)
    dst.with_suffix(".jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out)
    )
    metrics = summarize(data, out)
    dst.with_suffix(".metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(dst, metrics["overall"], metrics["pairs"]["both"])


if __name__ == "__main__":
    for s in sys.argv[1:]:
        if s.startswith("--"): continue
        for baseline in ([False] if "--v3" in sys.argv else [False, True]):
            run(s, baseline)
