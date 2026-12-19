# CartEdit

**“Two fewer” and “two total” are different orders.** CartEdit translates conversational grocery corrections into small JSON programs. A local interpreter previews the change, preserves unrelated items and can reverse the last edit. The benchmark asks whether a model gets **both** sides of a contrast right.

## CartEdit 4B · Which score would you trust?

[Download CartEdit.html · demo and searchable comparison](https://github.com/Vinayak150/CartEdit/releases/download/v4.0.0/CartEdit.html) · [Kaggle 4B](https://www.kaggle.com/models/vinayakmahindrakar/cartedit-4b-autoscientist) · [Open weights on Hugging Face](https://huggingface.co/vinayak113/CartEdit-4B-AutoScientist) · [Download the offline comparison](https://github.com/Vinayak150/CartEdit/releases/download/v4.0.0/scale-explorer.html) · [Adapter ZIP](https://github.com/Vinayak150/CartEdit/releases/tag/v4.0.0) · [Reproduce](REPRODUCE.md#15-compare-three-hosted-adapters)

**Try it first.** Open CartEdit.html in a browser and switch between “Do kam” and “Do hi”. The raw 4B adapter removes the coffee in both cases. The checker recovers the intended counts of three and two. Compare “Reduce by” and “Reduce to” to see where the model succeeds on its own. These 12 examples illustrate behavior and are excluded from the benchmark scores.

**The model with the lowest preference score got the most baskets right.** We trained three adapters with Adaption AutoScientist, ran their raw JSON through the same interpreter, and compared every product count and clarification decision. Invalid programs fail. No rules repair these outputs.

| AutoScientist model | Preference wins | Main correct / 600 | Both sides / 300 | Composition / 300 | Post-training / 240 |
|---|---:|---:|---:|---:|---:|
| [2B V2](results/autoscientist.json) | 92.60% | 312 | 96 | 118 | 112 |
| [2B V3](results/autoscientist-v3.json) | 97.76% | 482 | 195 | 180 | 188 |
| [4B](results/autoscientist-hosted4.json) | 78.06% | **581** | **281** | **198** | **198** |

**Why this matters.** A preference win compares an adapter with its own base. Execution tests all models against the same expected outcome. The 4B run missed its 85% platform target after two iterations, yet [solved 96.83% of main requests](results/hosted4-test.metrics.json). It corrected 99/100 scope cases and all 50 required clarifications. Romanized Marathi accounted for 18 of the 19 errors. Under identical token constraints the unadapted 4B scored 266/600 versus 581 for the tuned model. Training data and recipes vary across runs, so model size alone cannot explain these differences.

**Where it breaks.** The [post-training probe](data/blind.jsonl) tests 20 synthetic contrast scenarios in six product orders. On those cases 4B got 186/192 actionable requests right, but only 12/48 required clarifications. It changed unrelated counts on 33 requests versus 21 for V3. Its state advantage over V3 was 4.17 points with a scenario bootstrap interval of −9.17 to +17.50. There is no clear winner on this small probe. The 600-case main test guided development and is a regression benchmark.

**A second opinion.** We tried letting [V3 veto a proposed edit](veto.py) by asking for clarification. It cannot substitute a different product. On the probe, outcomes improved to 211/240 with 15 unrelated changes. On main, correct outcomes fell to 571/600 and unrelated changes fell to three. This is an exploratory intervention designed after seeing errors. It is excluded from the headline results.

In CartEdit.html choose **894 contrast pairs → Post-training probe → V3 beats 4B** to inspect the trade-off. All 894 pairs are embedded. Use the raw models for research and a human-reviewed preview for demonstrations. No checkout is connected.

### What happens with a partial product name?

“Add 2 mango lassi” should trigger a question if the basket contains only plain lassi. The live checker now flags unfamiliar words around a single recognized product in English add and removal commands. It also understands “वापस रख दो” immediately after a removal. [Replaying frozen 4B predictions](results/product-confirmation.json) corrected 18 preview errors across three scenarios in six item orders. These scenarios informed the fix. This is a regression check, and the raw scores above remain unchanged. The check can ask unnecessarily about unfamiliar wording.

## Earlier 2B preview audit

[Download the offline comparison](https://github.com/Vinayak150/CartEdit/releases/download/v1.1.0/grounded-explorer.html) · [Inspect the grounding rules](grounded.py) · [Reproduce the audit](REPRODUCE.md#11-audit-the-preview)

With five coffees, **“Coffee do kam karo”** should leave three. **“Coffee do hi rakho”** should leave two. In our local demonstration the raw 2B model proposed subtracting one and adding zero. The preview checked the quantity and direction against the request and produced three and two. Open the comparison to inspect failures as well as fixes.

| Fresh synthetic probe | Correct state / 408 | Both requests correct in all six cart orders / 34 | Unrelated count changed |
|---|---:|---:|---:|
| Raw 2B | 174 | 3 | 29 |
| Rules alone | 366 | 29 | 0 |
| 2B with grounding | 366 | 29 | 0 |

**Where the gain comes from.** Rules account for the full aggregate gain on this probe. The checked preview asked unnecessarily 36 times and accepted six wrong edits. Zero unrelated changes still leaves room for wrong quantities on the requested item. On the earlier 600 development-exposed test cases, grounding with the model scored 575 versus 560 for rules alone. All results are synthetic. This is a preview and cannot place orders.

## CartEdit V3 · Can the model preserve the right product?

[Kaggle V3](https://www.kaggle.com/models/vinayakmahindrakar/cartedit-2b-v3-autoscientist) · [Hugging Face V3](https://huggingface.co/vinayak113/CartEdit-2B-V3-AutoScientist) · [Download the offline explorer](https://github.com/Vinayak150/CartEdit/releases/download/v3.0.0/v3-explorer.html) · [Download adapter and model card](https://github.com/Vinayak150/CartEdit/releases/download/v3.0.0/CartEdit-2B-V3.zip) · [Training record](results/autoscientist-v3.json)

**Five coffees. “Do kam karo” leaves three. “Do hi rakho” leaves two.** The harder problem is scope. Ask to remove coffee but keep tea, then swap the names. Our first 2B adapter failed every main scope case. We added clause reversals, near-matching products, quantity contrasts and six ways to order the same cart. We also requested two epochs instead of one. The V3 model now solves **87/100** scope cases without a rule engine.

| Synthetic evaluation | V2 direct | V3 direct | V3 constrained | V3 with checker |
|---|---:|---:|---:|---:|
| Main, 600 requests | 312 | 482 | 536 | 580 |
| Both sides of 300 main pairs | 96 | 195 | 240 | 280 |
| Unrelated changes on main, lower is better | 74 | 54 | 14 | 0 |
| New post-training probe, 240 requests | 112 | 188 | 174 | 177 |

**What the model learned.** Adaption AutoScientist trained a Qwen3.5-2B LoRA on [8,000 simulator-verified examples](data/CartEditV3.csv). Adaption reported 97.76% preference wins. The stricter test replays each prediction and compares all three product counts and whether clarification was needed. Direct accuracy rose from 52.0% to **80.3%**. A paired bootstrap over 300 contrasts gives a gain of 28.33 percentage points (95% interval +23.83 to +33.00). The [constrained decoder](constrained.py) masks illegal continuations. The [checker](grounded.py) separately applies language rules and can override the model. These are distinct evaluations.

**Where it still fails.** Direct V3 gets only 12/50 required clarifications right on the main set. The main set guided development. The [new probe](blind.py) was frozen before inference and uses 20 additional synthetic scenarios in all six item orders. V3 beats V2 on that probe, but the checker loses 11 correct outcomes relative to direct V3. Rules alone score 156/240. This small synthetic study cannot establish real-world accuracy. Keep every proposed change reviewable.

**Inspect a failure.** Download the explorer and open it in a browser. Choose “Post-training probe” and “Preview regressions” to see where the model got more of a pair right than the checker. The file contains saved predictions across 894 contrast pairs. No network or model download is required.

## Earlier release · CartEdit 2B V2

[AutoScientist adapter on Hugging Face](https://huggingface.co/vinayak113/CartEdit-2B-AutoScientist) · [Kaggle](https://www.kaggle.com/models/vinayakmahindrakar/cartedit-2b-autoscientist) · [Download the 2B pair explorer](https://github.com/Vinayak150/CartEdit/releases/download/v1.0.0/hosted-explorer.html) · [Reproduce](REPRODUCE.md#10-load-the-autoscientist-adapter-and-reproduce-the-execution-results)

**Can a model win a preference comparison and still edit the wrong basket?** Adaption AutoScientist reported a [92.6% win rate](results/autoscientist.json) after one iteration on 4,800 simulator-verified source rows. On our separate main test, 475 programs passed validation and 312 of the 600 final states matched exactly. The adapter solved both sides of 96 pairs, up from 44 for the same base with six demonstrations.

| System on 600 cases | Valid | Exact program | State | Both sides |
|---|---:|---:|---:|---:|
| [Qwen3.5-2B direct](results/qwen2b-test.metrics.json) | 0 | 0 | 0 | 0/300 |
| [Qwen3.5-2B six-shot](results/qwen2b-few-test.metrics.json) | 430 | 205 | 230 | 44/300 |
| [CartEdit 2B direct](results/hosted-test.metrics.json) | 475 | 302 | 312 | 96/300 |
| [CartEdit 2B six-shot](results/hosted-few-test.metrics.json) | 491 | 302 | 322 | 116/300 |
| [Retrieval](results/retrieval-test.metrics.json) | 581 | 324 | 334 | 124/300 |

**With identical prompts and six demonstrations**, training improved state matches from 230 to 322 out of 600 (+15.3 points, paired interval +11.5 to +19.3). Complete pairs improved from 44 to 116 out of 300. This follow-up control yielded [114/300 on composition](results/hosted-few-challenge.metrics.json) and [18/40 on stress](results/hosted-few-stress.metrics.json). We kept the original direct results in the release and explorer.

Compared with the six-shot base, the direct hosted model fixed 126 cases and regressed on 44, a gain of 13.7 percentage points. A [paired bootstrap](results/paired-comparisons.json) gives a 95% interval of +10.2 to +17.3 points within this synthetic sample. Repeated templates limit generalization. Retrieval still led by 22 cases. The hosted model achieved [118/300 on composition](results/hosted-challenge.metrics.json) and [16/40 on free-form examples](results/hosted-stress.metrics.json). It failed all 100 main scope requests. Use the offline explorer's failure filter to inspect mistakes.

The public adapter contains all 192 original AutoScientist LoRA tensors. We changed its base reference to the pinned public Qwen checkpoint for reproducible loading. The initial Adaptive Data enhancements were still processing at training time. We used Adaption's raw processing path to preserve the verified V2 labels. Only the following smaller comparison model was trained locally.

## Local comparison · CartEdit 0.8B

[Hugging Face weights](https://huggingface.co/vinayak113/CartEdit-0.8B) · [Kaggle weights](https://www.kaggle.com/models/vinayakmahindrakar/cartedit-0-8b) · [Interactive examples](index.html) · [Dataset audit](results/audit.json) · [Evaluation](evaluate.py) · [Execution engine](replay.py) · [Reproduction](REPRODUCE.md)

### Inspect the local model evidence

[Download the offline pair explorer](https://github.com/Vinayak150/CartEdit/releases/download/v0.1.0/explorer.html) and open the saved HTML file. Filter 470 pairs by outcome, compare each prediction with retrieval and inspect which items changed. All predictions are recorded. No account or model runtime is needed.

**The local model handles the small free-form probe better than retrieval, but struggles with compositional requests.** On the main test it wins three more pairs while missing eight more individual states. A 95% pair bootstrap interval for its main state score is 49.2% to 59.0%. The same templates recur, which limits interpretation.

| Split | Model | Valid | Exact program | Correct state | Both in pair |
|---|---|---:|---:|---:|---:|
| test | Retrieval | 581/600 | 324/600 | 334/600 (55.7%) | 124/300 |
| test | CartEdit | 582/600 | 323/600 | 326/600 (54.3%) | 127/300 |
| challenge | Retrieval | 300/300 | 134/300 | 156/300 (52.0%) | 54/150 |
| challenge | CartEdit | 293/300 | 69/300 | 81/300 (27.0%) | 20/150 |
| stress | Retrieval | 32/40 | 12/40 | 12/40 (30.0%) | 6/20 |
| stress | CartEdit | 40/40 | 27/40 | 27/40 (67.5%) | 9/20 |

The entire held-out scope family failed for both systems (0/100 each). Reversing the order of “keep” and “remove” exposes a systematic error. Even when both systems agreed on a valid non-clarifying program in the main test, only 210/337 states were right. Agreement alone cannot authorize an edit.

The merged Qwen3.5-0.8B checkpoint is an independent MLX run using the verified V2 source labels. Development state scores at steps 600, 1200, 1800 and 2400 were 143, 202, 233 and 240 out of 300. We selected 2400 on development and evaluated the merged weights. See [model predictions and scores](results) and [reproduction notes](REPRODUCE.md). Adaption data quality scores are separate from these measurements.

## One shopping basket, two outcomes

Start with **A** tea × 2, **B** coffee × 5, **C** sugar × 3.

| Message | Edit program | Final A / B / C |
|---|---|---|
| Coffee do kam karo | `[[["add","B",-2]]]` | 2 / 3 / 3 |
| Coffee do hi rakho | `[[["set","B",2]]]` | 2 / 2 / 3 |
| Tea 4 karo / Coffee bhi utna / last change undo | `[[["set","A",4]],[["copy","B","A"]],[["undo"]]]` | 4 / 5 / 3 |
| आणखी एक डबा द्या | `[[["ask"]]]` | 2 / 5 / 3, clarification required |

These are reference answers. The raw local checkpoint incorrectly removed coffee for “Coffee do hi rakho”. The live preview converts selected number words into digits before inference and flags quantity mismatches. After normalization, the first two messages produced three and two coffees respectively. This intervention is excluded from the reported model scores. It cannot verify the intended sign, item or meaning.

Open the downloaded **index.html** to explore reference programs. For model predictions, run **serve.py** as described in the [reproduction notes](REPRODUCE.md). All paths end at a preview. Nothing is sent to a store.

## The experiment

A short answer may be valid JSON and still change the wrong product. The evaluation measures exact command equality, the executed basket plus clarification status, both members of each pair, and changes to items that should have stayed untouched. The code counts malformed predictions as failures. Each case includes a three-item basket and up to three customer turns. Each turn produces a list of edits. The interpreter rejects unknown item IDs and out-of-range quantities and rolls back the failed turn. It cannot tell whether a valid command reflects the customer's actual intent.

### A data problem found with Adaption Visualize

The first 2,400 examples passed format checks. Visualize then exposed a shortcut. **All 800 two-turn programs began with set.** A model could use conversation length to guess the first operation. The second curriculum adds relative changes, copying, code switching and reversals. It includes all of V1. The original test set stayed separate.

| First operation on two-turn examples | V1 | V2 |
|---|---:|---:|
| Set | 800 | 1,246 |
| Add or subtract | 0 | 970 |
| Copy | 0 | 184 |
| **Share starting with set** | **100%** | **51.92%** |

Adaption Adaptive Data received only the prompt and completion columns. Blueprint defined the JSON contract, script preservation, signed deltas and reversal rules. Prompt rewriting and deduplication were disabled to keep contrast pairs intact. V1 used Checklist Verification. V2 added House Special. Two Visualize analyses and the local [audit](audit.py) agree on the input counts. The platform's initial quality heuristic rated both input sets 5/10 and incorrectly identified some languages in V1. Script counts below come from customer text alone.

## Data

| Partition | Rows | Purpose |
|---|---:|---|
| [V1](data/train.jsonl) | 2,400 | Six types of contrasts across five language/script groups |
| [V2](data/curriculum.jsonl) | 4,800 | V1 plus 2,400 additional two- and three-turn examples |
| [Mini](data/CartEditMini.csv) | 600 | One eighth of each V2 language and task group, preserving pairs |
| [Stress](data/stress.jsonl) | 40 | Separately written conversational pairs with a fixed basket |
| [Development](data/dev.jsonl) | 300 | Checkpoint selection |
| [Main test](data/test.jsonl) | 600 | 300 contrast pairs with held-out products and phrase variants |
| [Composition test](data/challenge.jsonl) | 300 | 150 longer pairs with alternate wording and mixed turns |

The 4,800 training prompts include 1,280 Devanagari-only, 2,400 Latin-only and 1,120 mixed-script customer messages. Language groups cover English, Hindi, Marathi and Romanized Hindi and Marathi. Message variants are synthetic, generated from programs and manually specified templates with AI assistance. Labels use deterministic execution. No customer records were collected. Exact prompts do not overlap across V2, development and either test. Related wording and operations occur across splits. The two tests share a held-out product pool. Neither is a real-world sample or an independent assessment of language proficiency.

## Controls on the main test

| System | Valid programs | Exact programs | Correct executed states | Both sides correct |
|---|---:|---:|---:|---:|
| [Qwen3.5-0.8B, direct](results/qwen-base.metrics.json) | 0/600 | 0/600 | 0/600 | 0/300 |
| [Same base, six demonstrations](results/qwen-few.metrics.json) | 414/600 | 112/600 | 124/600 | 5/300 |
| [TF-IDF template retrieval](results/retrieval-test.metrics.json) | 581/600 | 324/600 | 334/600 | 124/300 |

The direct model usually produced a flat list instead of the required turn structure. Its zero measures strict interface failure. The six-shot and retrieval controls provide more informative comparisons. The retrieval control learns 212 normalized patterns with character and word features, then restores quantities and item references. Raw predictions accompany every score. See [how to reproduce](REPRODUCE.md).

## AutoScientist comparison

The hosted experiment uses Qwen3.5-2B on the original 4,800 V2 rows, processed through Adaption's raw SDK route. We checked the base separately. [Direct generation](results/qwen2b-test.metrics.json) returned no valid nested programs in 600 attempts. [Six examples](results/qwen2b-few-test.metrics.json) yielded 430 valid programs, 205 exact programs, 230 correct states and 44 successful pairs. These are **base model controls**. AutoScientist's pairwise preference win rate is a different metric. See the [hosted recipe](REPRODUCE.md#9-autoscientist-on-the-original-v2-labels).

## What happened when we changed the word order?

The original scope failure led to a second experiment. We added 400 pairs with varied clause order, replayed 400 other training pairs and trained for another 800 updates. The [new probe](data/order.jsonl) uses previously unseen products and alternate wording.

| Correct states | Released model | Follow-up |
|---|---:|---:|
| Keep clause first | 1/118 | 10/118 |
| Remove clause first | 61/82 | 63/82 |
| Whole order probe | 62/200 | 73/200 |
| Development | 240/300 | 204/300 |
| Main regression check | 326/600 | 380/600 |
| Composition regression check | 81/300 | 111/300 |
| Free-form regression check | 27/40 | 25/40 |

The intervention improved the initial scope family from 0 to 48 correct out of 100. It still failed most keep-first examples in the [new evaluation](results/repaired-order.metrics.json), and development performance fell. We retained the original checkpoint. Treat the follow-up scores on previously examined tests as regression checks. See the [training recipe](REPRODUCE.md#7-follow-up-experiment-on-word-order) and [raw follow-up outputs](results/repaired-order.jsonl).

## Scope and prior work

CartEdit explores a narrow retail setting with three known product IDs, integer counts, slash-delimited turns and one intended primitive per turn. The current benchmark underrepresents ambiguity, units, unrecognized products and complex compound requests. The labels have no independent native-speaker adjudication. Use a human review step for any real order.

The design draws on [selective state updates](https://aclanthology.org/2020.acl-main.53/), [contrast sets](https://aclanthology.org/2020.findings-emnlp.117/), [CheckDST](https://github.com/wise-east/CheckDST), [code-mixed goal-oriented dialogue](https://aclanthology.org/C18-1319/) and [Taskmaster](https://github.com/google-research-datasets/Taskmaster). These sources informed the design. No rows were imported from their datasets.

Built for the [Adaptive Intelligence Challenge](https://hackculture.io/hackathons/adaptive-intelligence-challenge). The code and original synthetic examples are released under [Apache 2.0](LICENSE). The [Qwen base](https://huggingface.co/Qwen/Qwen3.5-0.8B) is separately licensed under Apache 2.0.

### Updates after the probe

The live checker addresses the observed failures, including “bring down by one” versus “bring down to one.” [Main regression](results/live-grounded-test.metrics.json) now has 580/600 correct states and no unrelated edits. [Probe regression](results/live-grounded-fresh.metrics.json) covers all 408 cases after repair. The offline comparison retains the original errors. Unknown modifiers, unsupported units and implicit references remain open problems.

## Does training help when both models must output legal edits?

We forced both models to choose among the same executable programs built from each request's item and quantity mentions. [Decoder](constrained.py) · [Reproduction](REPRODUCE.md#token-constraints)

| System | Main correct | Main unrelated edits | Permutation probe correct |
|---|---:|---:|---:|
| [Base 2B constrained](results/constrained-base-test.metrics.json) | 231/600 | 177 | 157/408 |
| [AutoScientist 2B constrained](results/constrained-test.metrics.json) | 374/600 | 121 | 218/408 |
| [AutoScientist 2B direct](results/hosted-test.metrics.json) | 312/600 | 74 | 174/408 |

Holding the decoder fixed, adaptation gains **23.83 percentage points** on the main set (95% paired bootstrap interval +19.33 to +28.50). On the probe it gains 14.95 points (+5.88 to +25.25). [Resampling](compare_pairs.py) keeps both requests together and groups all six permutations on the probe. These intervals describe the sampled synthetic cases. Templates recur across groups.

**Failure mode.** Masking invalid tokens makes every output well formed. It can also turn invalid output into a valid edit to the wrong product. The direct model's 125 invalid answers count as failures but never as executed unrelated edits. The constrained adapter changed unrelated counts on 84 of 100 scope cases. Keep human review in the loop.
