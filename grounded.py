"""Ground proposed edits in customer text. Does not use benchmark labels, split or pair IDs."""

import json, re, unicodedata
from quantities import normalize
from replay import replay


def clean(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def extract(names, turn, revised=False):
    lookup = {clean(n): k for k, n in zip("ABC", names)}
    if len(lookup) != 3 or any(not n for n in lookup):
        raise ValueError("Ambiguous product names")
    text = clean(turn)
    pattern = (
        r"(?<![\w\u0900-\u097f])(?:"
        + "|".join(map(re.escape, sorted(lookup, key=len, reverse=True)))
        + r")(?![\w\u0900-\u097f])"
    )
    # Mask product names before interpreting numbers. Keep token order for role assignment.
    hits = []

    def mask(m):
        hits.append(lookup[m.group()])
        return " @ "

    masked = re.sub(pattern, mask, text)
    if revised:
        masked = re.sub(r"[.,?!;:।…]+", " ", masked)
    masked = re.sub(r"(एक|दोन|तीन|चार|पाच)च(?=\s|$)", r"\1 च", masked)
    masked = re.sub(r"(हटा|रहने|घटा|पलट|बढ़ा|निकाल|कर|जोड़)\s+दो(?=\s|$)", r"\1", masked)
    masked = re.sub(r"[.,?!;:।…]+", " ", masked)
    tokens = normalize(masked).split()
    return hits, tokens


def resolve(names, text, previous, suggestion, revised=False):
    refs, tokens = extract(names, text, revised)
    words = set(tokens)
    phrase = " " + " ".join(tokens) + " "

    def has(s):
        return bool(words.intersection(s.split()))

    def contains(*patterns):
        return any(" " + s + " " in phrase for s in patterns)

    nums = [int(w) for w in tokens if w.isdecimal()]
    ask = ["ask"]
    if re.search(
        r"[+\-−]\s*\d|\d[.,/]\d|\d\s*(kg|g|ml|lb|litre|किलो|ग्राम)\b", clean(text)
    ) or has("half dozen double twice kg kilos grams litres liters किलो ग्राम दर्जन"):
        return ask, "unsupported quantity"
    if not words or re.search(r"\d+\s*[%×]|[½¼¾]|\d+\s*[-–]\s*\d+", text):
        return ask, "unsupported quantity"
    if (
        "@" in text
        or "<|" in text
        or has("except excluding apart besides सिवाय छोड़कर वगळून")
        or contains("all but", "not sure")
    ):
        return ask, "unsupported exception"
    if (
        has("if unless maybe perhaps or या अथवा अगर किंवा जर शायद")
        or contains("do not", "don't", "never", "मत हटाओ", "बदलू नका")
        and len(refs) < 2
    ):
        return ask, "conditional or negated"
    if len(nums) > 1 or any(n > 999 for n in nums) or len(refs) > 2:
        return ask, "multiple or invalid values"
    if revised:
        if has("litre liter ml milliliters g gram kilogram kilograms pounds pound oz dozen dozens आधा पाव अर्धा kg किलो लीटर लिटर"):
            return ask, "unsupported unit"
        if has("organic decaf unsweetened skimmed gluten-free देसी देशी desi deshi") or contains("green @","oat @","almond @","black @","brown @","sugar free @"):
            return ask, "unmatched product modifier"
        if not refs and not nums and (phrase.strip() in {"फिर से पहले जैसा करो","पहले जैसा करो","pehle jaisa kar do","pehle jaisa karo"}):
            return ["undo"], "return to prior state"
        if len(refs)==1 and not nums and contains("मत बदलना","मत बदलो","mat badalna","mat badlo"):
            return ["keep"], "explicit preservation"
        if len(refs)==1 and len(nums)==1 and has("ata आता") and has("have हवेत हवे") and not has("ajun आणखी अजून kami कमी jast जास्त"):
            return ["set",refs[0],nums[0]], "requested amount"
        if len(refs)==1 and (has("मत नका mat naka") or contains("no longer sure")):
            return ask, "negated request"
        if len(refs)==1 and previous and not nums and contains("@ पण तेवढे","@ पण तितकेच") and refs[0]!=previous:
            return ["copy",refs[0],previous], "prior reference"
        if len(refs)==1 and nums and contains("down by "+str(nums[0])) and not has("up more extra add total"):
            return ["add",refs[0],-nums[0]], "relative reduction"
    if len(refs) == 1 and has("and plus also और आणि") and not nums:
        return ask, "possible second product"
    if len(refs) == 1 and has("and also but लेकिन परंतु पण आणि"):
        return ask, "compound request"
    if not refs:
        if nums:
            return ask, "missing item"
        whole = has(
            "all everything entire whole every empty everyone सब पूरा सारा सर्व संपूर्ण अख्खी sagla poora saari sab saglya"
        )
        cancel = has(
            "clear empty remove drop cancel discard scrap रद्द हटाओ हटा खाली काढा काढून कैंसल cancel kadha hatao khali radd"
        )
        if cancel and has("last previous मागचा पिछला") and not whole:
            return ["undo"], "reverse change"
        if (
            cancel
            and (whole or has("cart basket order कार्ट ऑर्डर"))
            and not has("not except without keep retain leave")
        ):
            return ["clear"], "whole basket"
        if has(
            "undo revert restore reverse अनडू पलटो पलट मागे wapas mage palat पूर्वीसारखे purvisarkhe"
        ) or contains(
            "put it back",
            "put that back",
            "वापस लो",
            "परत ठेवा",
            "last change",
            "पिछला बदलाव",
            "मागचा बदल",
            "pichla edit",
            "magcha edit",
        ):
            return ["undo"], "reverse change"
        return ask, "no grounded product"
    x = refs[0]
    if len(refs) == 2:
        if has("not") and not has("drop remove delete take"):
            return ask, "unclear negation"
        if nums or refs[0] == refs[1]:
            return ask, "multiple targets"
        y = refs[1]
        if has(
            "copy match same एवढी evdhi लगाओ जितना जितनी बराबर एवढे इतके इतकेच जितने jitna barabar evdhe itkech"
        ):
            if contains(
                "count of @", "@ जितना", "@ इतके", "@ इतकेच", "@ jitna hi", "@ itkech"
            ) and (
                has("copy")
                or tokens.index("@") == 0
                and tokens[tokens.index("@") + 1]
                in ("जितना", "इतके", "इतकेच", "jitna", "itkech")
            ):
                return ["copy", y, x], "source first"
            if contains("@ की संख्या @", "@ ka count @") and has("लगाओ"):
                return ["copy", y, x], "source first"
            return ["copy", x, y], "destination first"
        # English imperatives precede the item. Hindi and Marathi usually follow it.
        ix = [i for i, t in enumerate(tokens) if t == "@"]
        before = tokens[: ix[0]]
        between = tokens[ix[0] + 1 : ix[1]]
        after = tokens[ix[1] + 1 :]

        def role(t):
            p = " ".join(t)
            if revised and set(t).intersection({"stays","ठेवून"}) and not set(t).intersection({"goes","remove","drop","काढा"}):
                return 1
            if any(
                v in p
                for v in (
                    "मत हटा",
                    "बदलू नका",
                    "mat hata",
                    "badlu naka",
                    "do not remove",
                    "don't remove",
                )
            ):
                return 1
            drop = bool(
                set(t)
                & set(
                    "remove exclude discard drop delete skip bin omit cancel cut goes हटाओ हटाना हटा निकाल निकालो निकालिए नको काढा काढून वगळा रद्द hatao hata nikaal nikal nikalo nikaliye nako kadha kadhun vagla radd".split()
                )
            ) or any(
                s in p for s in ["get rid", "take out", "नहीं चाहिए", "nahi chahiye"]
            )
            keep = bool(
                set(t)
                & set(
                    "retain keep leave preserve include need रखो रखना रहने राहू ठेवा चालेल असू rakho rakhna rehne rahu theva asu".split()
                )
            )
            return 0 if drop == keep else (-1 if drop else 1)

        en = role(before)
        a, b = (en, role(between)) if en else (role(between), role(after))
        if not a and "goes" in between and "need" in between:
            return ["set", x, 0], "protect second item"
        if (a, b) == (1, -1):
            return ["set", y, 0], "protect first item"
        if (a, b) == (-1, 1) or (a == -1 and has("not नहीं नाही nahi")):
            return ["set", x, 0], "protect second item"
        return ask, "unresolved scope"
    if has("not") or contains(
        "do not",
        "don't",
        "मत निकालो",
        "मत हटाना",
        "mat hatao",
        "नका",
        "नहीं हटाना",
        "not remove",
        "never remove",
    ):
        return ask, "negation"
    if nums:
        n = nums[0]
        absolute = has(
            "total exactly only altogether बस सिर्फ कुल मिलाकर ही फक्त एकूण केवळ च hi bas keval sirf ekun fakt kevhal ch milun"
        ) or contains("to " + str(n), "down to", "मिळून", "mila ke", "वर आणा", "घटाकर")
        minus = (
            has(
                "less fewer minus off decrease subtract घटाओ घटा कम निकालो निकालिए कमी काढा घटवा kam kami vaja ghata kadha hatao"
            )
            or has("reduce cut away")
            and not absolute
        )
        plus = has(
            "more add extra plus another increase bump additional आणखी अजून जादा जास्त वाढवा घाला घालाल और जोड़ो जोड़ जोडो बढ़ाओ बढ़ा ज्यादा डालो डाल जोड़ना aur jodo zyada badhao ajun aanakhi jast vadhva taka daalo"
        )
        if has("remove delete discard drop skip exclude") and not contains(
            "remove " + str(n), "remove @"
        ):
            return ask, "uncertain deletion"
        if has("remove") and not absolute:
            minus = True
        if absolute and has("ही hi फक्त only बस bas total exactly"):
            plus = False
        if minus and plus:
            return ask, "conflicting direction"
        if absolute:
            return ["set", x, n], "explicit total"
        if minus or plus:
            return ["add", x, (-n if minus else n)], "signed change"
        if contains("should be") or has(
            "set make bring keep need want करो रखो करा ठेवा चाहिए हवे हवेत karo rakho kara theva chahiye pahije"
        ):
            return ["set", x, n], "requested count"
        if (
            suggestion
            and len(suggestion) == 3
            and suggestion[0] in ("set", "add")
            and suggestion[1] == x
            and type(suggestion[2]) == int
            and abs(suggestion[2]) == n
        ):
            return suggestion, "model with quantity check"
        return ask, "unresolved amount"
    if has(
        "unchanged original before alone old previous पुराना पुरानी पहले तसंच आधीइतके जुनी तसेच pehle purana tasach adhiitke juni asach"
    ) or contains(
        "जितने थे",
        "वैसे ही",
        "no change",
        "मत बदलना",
        "मत बदलो",
        "mat badalna",
        "mat badlo",
        "जैसा है",
        "राहू द्या",
        "rahu dya",
        "as it is",
        "jaisa hai",
    ):
        return ["keep"], "preserve count"
    if has(
        "same match many copy तितकेच titkech उतना उतने इतने तेवढे एवढे उतनी utna itne tevdhech titkach tevde बराबर barabar"
    ) or contains("that many"):
        return (
            (["copy", x, previous], "prior reference")
            if previous and previous != x
            else (ask, "missing source")
        )
    if has(
        "remove discard delete drop skip exclude omit bin हटाओ हटा निकालो निकाल नको नकोय काढा काढून रद्द hatao hata nikalo nikaal nako nakoy kadha kadhun"
    ) or contains("take @ out", "no @", "नहीं चाहिए", "nahi chahiye", "पूर्ण काढून"):
        return ["set", x, 0], "explicit removal"
    if has("keep leave retain रखो ठेवा theva rakho"):
        return ["keep"], "preserve item"
    if suggestion == ["keep"]:
        return suggestion, "model preserve"
    return ask, "unconfirmed operation"


def grounded(names, values, message, raw, *, revised=True):
    try:
        model = json.loads(raw)
    except (ValueError, TypeError, RecursionError):
        model = None
    turns = message.split("/")
    cart = dict(zip("ABC", values))
    program = []
    reasons = []
    previous = None
    if len(turns) > 3 or not all(t.strip() for t in turns):
        return None, ["invalid turns"]
    for i, text in enumerate(turns):
        proposed = None
        if (
            type(model) == list
            and len(model) == len(turns)
            and type(model[i]) == list
            and len(model[i]) == 1
            and type(model[i][0]) == list
        ):
            proposed = model[i][0]
        op, reason = resolve(names, text, previous, proposed, revised)
        trial = program + [[op]]
        status, _, _ = replay(cart, trial)
        if status == "ask":
            if op != ["ask"]:
                reason = "invalid transition"
            if i < len(turns) - 1:
                return None, reasons + [reason]
            op = ["ask"]
        program.append([op])
        reasons.append(reason)
        if len(op) == 3:
            previous = op[1]
        if op[0] in ("undo", "clear"):
            previous = None
    return program, reasons
