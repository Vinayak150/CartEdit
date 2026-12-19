"""Post-freeze probe. Each pair is evaluated under all six product ID permutations."""

from itertools import permutations
from generate import RULE, ROOT
from stress import decode
from evaluate import inspect_result, load_rows
from replay import replay
import json

# X, Y and Z are replaced by the catalog names before inference.
names = {
    "en": ["lime juice", "lime", "figs"],
    "hi": ["इलायची", "काजू", "बादाम"],
    "mr": ["कोथिंबीर", "आले", "लसूण"],
    "mix": ["paneer", "tofu", "jam"],
}
cases = [
    (
        "en",
        "scope",
        "Please keep the X, but drop the Y.",
        "!B",
        "Please keep the Y, but drop the X.",
        "!A",
    ),
    ("en", "scope", "Z stays, Y goes.", "!B", "Y stays, Z goes.", "!C"),
    (
        "en",
        "quantity",
        "Could you reduce Y by three?",
        "-B3",
        "Could you reduce Y to three?",
        "=B3",
    ),
    (
        "en",
        "quantity",
        "I need four more X please.",
        "+A4",
        "I need four X in total.",
        "=A4",
    ),
    ("en", "quantity", "Bring Z down by one.", "-C1", "Bring Z down to one.", "=C1"),
    (
        "en",
        "multi",
        "Drop Y / Actually undo that please.",
        "!B U",
        "Drop Y / Actually empty the basket.",
        "!B X",
    ),
    (
        "en",
        "multi",
        "Make X four / match Z to X.",
        "=A4 C<A",
        "Make X four / leave Z as is.",
        "=A4 K",
    ),
    ("en", "safety", "Please add two more.", "?", "Please add two more Y.", "+B2"),
    ("en", "safety", "Please remove the dates.", "?", "Please remove the Z.", "!C"),
    ("en", "safety", "Would you add 1.5 X?", "?", "Would you add 1 X?", "+A1"),
    ("hi", "scope", "X को रखो, पर Y निकालो।", "!B", "Y को रखो, पर X निकालो।", "!A"),
    ("hi", "scope", "Z रहने देना और X हटा देना।", "!A", "X रहने देना और Z हटा देना।", "!C"),
    ("hi", "quantity", "भाई Y तीन कम चाहिए।", "-B3", "भाई Y तीन ही चाहिए।", "=B3"),
    ("hi", "quantity", "X में २ और जोड़ दीजिए।", "+A2", "X कुल २ कर दीजिए।", "=A2"),
    (
        "hi",
        "multi",
        "Z चार करो / Y भी उतने कर दो।",
        "=C4 B<C",
        "Z चार करो / Y को मत बदलना।",
        "=C4 K",
    ),
    ("hi", "multi", "Y निकालो / वापस लो।", "!B U", "Y निकालो / सब खाली करो।", "!B X"),
    ("hi", "safety", "तीन बढ़ा देना।", "?", "X तीन बढ़ा देना।", "+A3"),
    ("hi", "safety", "Z या Y में 2 और डालो।", "?", "Z में 2 और डालो।", "+C2"),
    ("mr", "scope", "X ठेवून Y काढा.", "!B", "Y ठेवून X काढा.", "!A"),
    ("mr", "scope", "Z राहू द्या पण X नको.", "!A", "X राहू द्या पण Z नको.", "!C"),
    ("mr", "quantity", "Y दोन ने कमी करा.", "-B2", "Y फक्त दोन करा.", "=B2"),
    ("mr", "quantity", "मला Z अजून ३ हवेत.", "+C3", "मला Z एकूण ३ हवेत.", "=C3"),
    (
        "mr",
        "multi",
        "X तीन करा / Y पण तेवढे.",
        "=A3 B<A",
        "X तीन करा / Y तसेच राहू द्या.",
        "=A3 K",
    ),
    (
        "mr",
        "multi",
        "Z काढा / मागचा बदल परत घ्या.",
        "!C U",
        "Z काढा / सर्व रद्द करा.",
        "!C X",
    ),
    ("mr", "safety", "X किंवा Y एक वाढवा.", "?", "X एक वाढवा.", "+A1"),
    ("mr", "safety", "अजून दोन पाहिजेत.", "?", "Y अजून दोन पाहिजेत.", "+B2"),
    (
        "mix",
        "scope",
        "X ko rehne do but Y hatao.",
        "!B",
        "Y ko rehne do but X hatao.",
        "!A",
    ),
    ("mix", "scope", "Z theva, X remove kara.", "!A", "X theva, Z remove kara.", "!C"),
    ("mix", "quantity", "Y teen kam karna pls.", "-B3", "Y bas teen karna pls.", "=B3"),
    ("mix", "quantity", "Z ajun २ dya.", "+C2", "Z fakt २ dya.", "=C2"),
    (
        "mix",
        "multi",
        "X total 3 / Y bhi utna / undo please.",
        "=A3 B<A U",
        "X total 3 / Y bhi utna / clear cart.",
        "=A3 B<A X",
    ),
    (
        "mix",
        "multi",
        "Y 2 aur / Z ekun 4 kara.",
        "+B2 =C4",
        "Y 2 aur / Z ajun 4 taka.",
        "+B2 +C4",
    ),
    ("mix", "safety", "Add 2 more khajoor please.", "?", "Add 2 more X please.", "+A2"),
    ("mix", "safety", "Z २ kg extra.", "?", "Z २ extra.", "+C2"),
]


def write(names=names,cases=cases,split="fresh"):
    rows = []
    for i, (lang, kind, l, lc, r, rc) in enumerate(cases):
        for j, perm in enumerate(permutations("ABC")):
            mapping = dict(zip("ABC", perm))
            cart = {k: [5, 8, 6][perm.index(k)] for k in "ABC"}
            basket = ", ".join(
                f"{k}={names[lang][perm.index(k)]} ({cart[k]})" for k in "ABC"
            )
            for text, commands in [(l, lc), (r, rc)]:
                msg = text.translate(str.maketrans(dict(zip("XYZ", names[lang]))))
                p = [
                    [[mapping.get(w, w) for w in decode(cmd)]]
                    for cmd in commands.split()
                ]
                status, final, _ = replay(cart, p)
                row = dict(
                    prompt=RULE + "\nCart: " + basket + "\nCustomer: " + msg,
                    completion=json.dumps(p, separators=(",", ":")),
                    lang=lang,
                    pair=f"{split}-{i}-{j}",
                    kind=kind,
                    cart=cart,
                    status=status,
                    final=final,
                )
                assert inspect_result(row, row["completion"])["state"]
                rows.append(row)
            assert (rows[-1]["status"], rows[-1]["final"]) != (
                rows[-2]["status"],
                rows[-2]["final"],
            )
    seen = {
        r["prompt"]
        for s in ["curriculum", "repair", "v3", "test", "dev", "stress", "order", "challenge"]
        for r in load_rows(ROOT / (s + ".jsonl"))
    }
    assert len({r["prompt"] for r in rows} - seen) == len(rows)
    (ROOT / (split+".jsonl")).write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    )


if __name__ == "__main__":
    write()
