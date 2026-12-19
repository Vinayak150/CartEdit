# Reproducing the CartEdit experiments

Run from the repository root. The standard-library scripts work on Python 3.12. Training and batched generation below use Apple Silicon with MLX. Model artifacts are separate from the source repository.

## 1. Verify the data

```sh
python3 generate.py
python3 extend.py
python3 audit.py
python3 replay.py
python3 check.py
```

Compare the printed hashes and counts with [audit.json](results/audit.json). Generating V2 requires V1. The generator fixes the random seed and selects product pools by split. V1 and V2 intentionally overlap. Each test pair has two distinct outcomes. The tests verify the effect of consistently renaming all item IDs as well as malformed commands and rollback.

## 2. Rebuild the controls

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python retrieval.py dev test challenge
hf download Qwen/Qwen3.5-0.8B --revision 2fc06364715b967f1860aea9cf38778875588b17 --local-dir checkpoints/base
python evaluate.py checkpoints/base direct-repeat
python evaluate.py checkpoints/base few-repeat --few
python evaluate.py checkpoints/base chain-repeat --few --split challenge
```

Use a new result name for each independent run. The evaluator resumes an existing JSONL by position and checks prompt equality before scoring. It uses greedy generation with thinking disabled, eight independent sequences per batch and a 64-token answer limit. The six-shot control prepends the first English example of each family in the shuffled V1 training file. The retrieval baseline uses only V2 for fitting and requires matching counts of item and number mentions. It receives no target labels at inference.

Every prediction must decode to a list of turns containing edit lists. The scorer rejects the wrong number of turns, wrong command arity, unseen item IDs, non-integer counts, invalid undo or out-of-bounds updates. A correct state requires matching all three counts and the expected status. Programs reaching the same result may be different. A collateral change counts a valid prediction that changes any product whose count should remain fixed. Invalid outputs remain in the overall denominator. The confidence interval in each metrics file resamples complete pairs 3,000 times with seed 7. It describes variation within these synthetic pairs only. Related templates are correlated.

## 3. Adaptive Data and Visualize

Use [Adaption](https://adaptionlabs.ai/app) and import data/CartEdit.csv, then independently import data/CartEditV2.csv. Choose instruction data, map prompt and completion by name, and omit context. Disable expansion, rephrasing, metadata injection, reasoning traces and prompt deduplication. Enable Checklist Verification for both and House Special for V2 only. Blueprint should preserve every item ID, quantity, sign, script and turn. Require JSON alone. A missing target means ask, removal means set zero, copy takes destination then source, undo restores the last committed state. Do not merge contrast pairs.

Ask Visualize to parse the target JSON, check cart identifiers, count customer turns and chart first operation by number of turns. Exclude the English instruction prefix for script analysis. Compare against the local audit. Generated enhancements can vary across runs. Retain the original executable targets when enhanced output would alter the label.

## 4. Local comparison run

This is an independent MLX experiment on the V2 source rows. Its measurements must be kept separate from AutoScientist results.

```sh
python prepare.py checkpoints/chat
mlx_lm.lora --model checkpoints/base --train --config local.yaml --data checkpoints/chat --adapter-path checkpoints/local
python evaluate.py checkpoints/base local-repeat --adapter checkpoints/local --split dev
python serve.py checkpoints/base --adapter checkpoints/local --label "CartEdit local"
```

Open http://127.0.0.1:8771 using the numeric loopback address. Use only synthetic input. For a merged model omit the adapter flag and pass its directory as the first argument. The server has no write access to a commerce service.

The local comparison uses a batch of two and gradient checkpointing to fit 24 GB unified memory. LoRA covers the final eight layers. Evaluate steps 600, 1200, 1800 and 2400 on development only by copying the numbered adapter file to adapters.safetensors alongside adapter_config.json in a fresh directory. Prefer the highest development state count, then pair success, then exact program count, then the earlier step. An early step-150 smoke check is excluded from selection.

## 5. Additional controls and weight packaging

The 40-case stress split uses separate free-form language and a fixed basket. It includes spelled numbers, Devanagari digits, unusual wording and less explicit context. It was constructed after inspecting the first development run, before checkpoint selection. Treat it as a diagnostic. It is too small and homogeneous for a deployment claim.

```sh
python stress.py
python retrieval.py stress
python -m pip install torch==2.16.0
python merge.py checkpoints/base checkpoints/local checkpoints/merged
python predict.py checkpoints/merged --request 'Coffee ek hi rakho'
```

The merger only accepts the pinned original base weight hash and local MLX LoRA layout. It applies the scaled low-rank update once to each corresponding original text tensor and preserves the unused vision tensors. Use an empty destination path. A different adapter format requires its own loader. Always evaluate the merged model because rounding can change predictions.

### Actual restart and checkpoint schedule

The original local command was interrupted after step 1,100. The latest saved weights were from step 1,050. To reproduce the continuation, keep that adapter, reset the optimizer and use the second shuffle seed with this command.

```sh
mlx_lm.lora --model checkpoints/base --train --config continued.yaml --data checkpoints/chat --resume-adapter-file checkpoints/local/0001050_adapters.safetensors --adapter-path checkpoints/continued
```

After the restart, cumulative steps 1200, 1800 and 2400 correspond to continuation files numbered 150, 750 and 1350. The optimizer state and example ordering are not continuous. Local development predictions after the initial smoke test use batches of two. The last four cases of the six-shot composition control were generated one at a time after memory pressure interrupted the first 296. All predictions were retained.

### Selective preview diagnostic

Run `python consensus.py dev local-dev1200` to reproduce the development analysis. Only exact agreement of both valid programs without a clarification goes into the agreement bucket. Report its denominator, the clarification count and cases requiring review alongside the unfiltered model score. Two systems can agree on an incorrect change. This offline check does not authorize any transactions or modify model predictions.

## 6. Verify the release

Run these commands from the repository root. The first two use saved outputs only. The selected checkpoint is the final continuation adapter at cumulative step 2400. Use the final continuation directory for this merge, with a new destination.

```sh
python verify.py
python explorer.py
python subset.py
python merge.py checkpoints/base checkpoints/continued checkpoints/release
for split in test challenge stress
do
    python evaluate.py checkpoints/release repeat-$split --split $split --batch 6
    python consensus.py $split repeat-$split
done
```

The small Adaptive Data control uses the same Checklist recipe as V1 and a seeded one-eighth sample of the V2 pairs within each language and task group. The preview in serve.py applies quantities.py before generation. It can misinterpret homonyms or product names. Neither preprocessing nor agreement filtering is used for published model scores. To see unmodified output use predict.py.

The reference merged model.safetensors SHA-256 is `c497ed0b5e8ff2560221cfcc33f1b25362dba9a233f971d793d7f19403eef43d`. Retraining may differ across environments.

## 7. Follow-up experiment on word order

This is a post-hoc experiment prompted by the 0/100 scope result. The original main, composition and stress splits are now regression checks. Keep their first measurements intact. A new 100-pair [order probe](data/order.jsonl) uses four new products and separate clause templates. It tests an intentionally narrow request type. Each pair swaps the product names between two clauses. The order of the clauses varies across pairs. The sample contains 118 keep-first requests and 82 remove-first requests. It has no independent linguistic review.

The repair curriculum uses 400 newly generated pairs with varied order and 400 pairs sampled from V2. No probe answers go into training. Continue the original step-2400 adapter with a new optimizer for a fixed 800 steps. Merge only the final adapter into the original base, since the continuation already incorporates previous updates.

```sh
python repair.py checkpoints/repairdata
python evaluate.py checkpoints/release original-order --split order --batch 2
mlx_lm.lora --model checkpoints/base --train --config repair.yaml --data checkpoints/repairdata --resume-adapter-file checkpoints/continued/adapters.safetensors --adapter-path checkpoints/repairadapter
python merge.py checkpoints/base checkpoints/repairadapter checkpoints/repaired
for split in order dev test challenge stress
do
    python evaluate.py checkpoints/repaired followup-$split --split $split --batch 6
done
```

## 8. Download the released variation

The [Kaggle Transformers variation](https://www.kaggle.com/models/vinayakmahindrakar/cartedit-0-8b/transformers/default/1) contains the eleven release artifacts. The downloaded version 1 archive was verified file by file against the local build. Install kagglehub, torch and transformers, then run this from the source directory.

```python
import hashlib, kagglehub, subprocess, sys
from pathlib import Path
path = Path(kagglehub.model_download('vinayakmahindrakar/cartedit-0-8b/transformers/default/1'))
with (path / 'model.safetensors').open('rb') as f:
    assert hashlib.file_digest(f, 'sha256').hexdigest() == 'c497ed0b5e8ff2560221cfcc33f1b25362dba9a233f971d793d7f19403eef43d'
subprocess.run([sys.executable, 'predict.py', str(path), '--request', 'Coffee do kam karo'], check=True)
```

The [Hugging Face release](https://huggingface.co/vinayak113/CartEdit-0.8B/tree/4c2434f794da381513f6c9a8219b71e0eaee7913) contains the same eleven files. The weight digest matches Kaggle version 1.

```sh
hf download vinayak113/CartEdit-0.8B --revision 4c2434f794da381513f6c9a8219b71e0eaee7913 --local-dir checkpoints/published
python predict.py checkpoints/published --request "Coffee do kam karo"
```

## 9. AutoScientist on the original V2 labels

Use a separate environment with `adaption==0.21.0`. Provide ADAPTION_API_KEY through your environment and, if applicable, set ADAPTION_VOUCHER. Keep credentials private. The upload and train commands start remote operations that may consume credits. Check the current rate and voucher terms on your account before running them.

```sh
python hosted.py upload
python hosted.py train
python hosted.py status
python hosted.py download
```

The [raw processing route](https://docs.adaptionlabs.ai/autoscientist/run-on-non-adapted-data) passes through both original columns. It avoids relabeling simulator outputs. Our run used the same 4,800 prompts and completions as the second Adaptive Data job, without any holdout rows. The SDK confirmed 4,800 processed rows. The base is Qwen/Qwen3.5-2B with rank 16, alpha 32, one epoch per initial recipe, cosine schedule, learning rate 0.00005 and no input loss. We set an 85% target and a maximum of two iterations. AutoScientist compares responses against the base model. Its win rate is distinct from the fraction of correct states measured by evaluate.py. The published 0.8B local experiment uses a different base and runtime.

We used the following pinned model for the 2B controls. Its original weight SHA-256 is `aa33250c4fc64891ddfaba3a314fd9542ea371843c387178b425fbcc5ed680b1`.

```sh
hf download Qwen/Qwen3.5-2B --revision 15852e8c16360a2fea060d615a32b45270f8a8fc --local-dir checkpoints/base2
for split in test challenge stress
do
    python evaluate.py checkpoints/base2 base2-repeat-$split --split $split --batch 4
done
python evaluate.py checkpoints/base2 base2-repeat-few-test --few --split test --batch 2
```

## 10. Load the AutoScientist adapter and reproduce the execution results

The export includes a PEFT adapter with 192 tensors. We kept the original adapter weights. To allow resolution on public hosts we changed the configured base reference from togethercomputer/Qwen3.5-2B to Qwen/Qwen3.5-2B and pinned it to the revision in section 9. These results use that public base. The release contains the adapter only. The internal serving checkpoint was unavailable for a byte-level comparison. Use the multimodal model class for the merge because the adapter names include the language model subtree. The vision tower is unused.

```sh
python -m pip install torch==2.16.0 peft==0.22.0
hf download vinayak113/CartEdit-2B-AutoScientist --local-dir checkpoints/adapter2
python merge_hosted.py checkpoints/base2 checkpoints/adapter2 checkpoints/hosted
python predict.py checkpoints/hosted --request "Coffee 2 kam karo"
for split in test challenge stress order dev
do
    python evaluate.py checkpoints/hosted repeat-hosted-$split --split $split --batch 4
done
python explorer.py --hosted
python serve.py checkpoints/hosted --label "CartEdit 2B"
```

The merger checks the base SHA-256 and every loaded adapter tensor before applying the updates. Each split is scored by the same interpreter. The order split is an additional post-hoc diagnostic and is excluded from the 470-pair explorer.

Run `python compare.py` to regenerate the paired state differences. In each comparison 10 means only the left model succeeded and 01 means only the right model succeeded. The interval uses 5,000 draws with replacement from the 300 pairs, with both sides kept together. This estimates uncertainty across the observed synthetic pairs and does not account for repeated phrasing across pairs.

For the matched six-shot comparison, keep the exact same demonstration selection and batch size as the 2B base control. This was a follow-up after direct scoring.

```sh
for split in test challenge stress
do
    python evaluate.py checkpoints/hosted repeat-hosted-few-$split --few --split $split --batch 2
done
```

## 11. Audit the preview

Run from the repository root on Python 3.12. These commands reuse the stored direct 2B predictions. The live server also returns the original proposal alongside the checked program and a reason for every turn.

```sh
python fresh.py
python test_grounded.py
python run_grounded.py dev test order stress challenge fresh
python robustness.py
python explorer.py --preview
python verify.py
```

The grounding code was frozen in d3af8f4 before writing the fresh probe. Each scenario has two instructions and six permutations of the same three products. The 408 observations are correlated. Use the 34 complete scenarios for the strictest comparison. Earlier benchmarks guided development. The rules-only control receives no model output.

## 12. Generate the V3 intervention

`python curriculum3.py` writes the 8,000-row CSV and annotated JSONL. It combines V2 with 800 clause-order examples and 2,400 rows from 200 synthetic contrast scenarios in six item orders. Checks cover duplicate prompts, evaluation prompt collisions and replay consistency. Concepts and wording patterns can overlap across sets. This is a targeted intervention after error analysis.

### Revised live checker

The live preview now handles more unit and modifier ambiguity, relative reductions, Marathi preservation and Hindi undo. To retain the original experiment, `run_grounded.py` defaults to the pre-probe behavior. Use `python run_grounded.py --revised dev test order stress challenge fresh` to regenerate the separate live files. The revised 408/408 on the probe is a regression check after reading its errors. It gives no independent estimate of future accuracy.

## 13. Scaling and decoding controls

The 4B run changes model size on the V2 data. The V3 run changes both the training data and requested epoch count on the 2B base. This means the V3 comparison cannot isolate a pure data effect. For the hosted commands above, pass `--recipe hosted4 --state checkpoints/hosted4` or `--recipe v3 --state checkpoints/v3` on **each** action. Upload and train create resources in your Adaption account. Check costs first.

Two additional Adaptive Data jobs were requested independently. Neither supplies examples to these checkpoints. To inspect estimates only with the authenticated SDK use the following commands, where `dataset_id` is the V3 raw upload.

```python
from pathlib import Path
from adaption import Adaption
client = Adaption()
print(client.datasets.expand(dataset_id, languages=['kn','ta','te','gu','bn','pa','ml','hi','mr'], rows=72000, estimate=True))
print(client.datasets.invent(name='CartEdit semantic near misses', training_type='preference_pairs',
      dataset_prompt=Path('preference-brief.txt').read_text().strip(), rows=4520, estimate=True))
```

### Token constraints

`constrained.py` enumerates per-turn programs from product and number mentions, filters illegal transitions and masks all next tokens outside the resulting prefix tree. The model chooses among remaining tokens. No expected answers, pair IDs or benchmark categories enter candidate generation. The candidate language assumes one edit per turn, so it cannot represent arbitrary orders. The constrained decoder is an experiment. It is not enabled in the preview.

```sh
for split in dev test fresh order challenge stress; do
  python constrained.py checkpoints/hosted constrained "$split"
done
for split in test fresh dev; do
  python constrained.py checkpoints/base2 constrained-base "$split"
done
```

## 14. Reproduce the V3 comparison

Download CartEdit-2B-V3.zip from release v3.0.0. Unpack into checkpoints/adapter3. Use the pinned Qwen3.5-2B base from section 10 and the same Python environment. The directory checkpoints/hosted below holds the older merged V2 adapter.

```sh
python blind.py
python merge_hosted.py checkpoints/base2 checkpoints/adapter3 checkpoints/merged3
for split in test fresh challenge stress order dev blind; do
  python evaluate.py checkpoints/merged3 "v3-$split" --split "$split" --batch 6
done
python evaluate.py checkpoints/hosted hosted-blind --split blind --batch 6
for split in test blind fresh; do
  python constrained.py checkpoints/merged3 constrained-v3 "$split"
done
python run_grounded.py --v3 test fresh challenge stress order dev blind
python run_grounded.py --revised blind
python compare_pairs.py test hosted v3
python compare_pairs.py blind hosted v3
python explorer.py --v3
python verify.py
```

Evaluation commands resume from existing predictions. To run new inference, use a separate checkout with the corresponding prediction JSONL files moved aside first. The blind probe was written after freezing the V3 training set. It is synthetic and authored within the project. We do not claim independent validation.

## 15. Compare three hosted adapters

Download the [4B adapter ZIP](https://github.com/Vinayak150/CartEdit/releases/download/v4.0.0/CartEdit-4B.zip) into an empty checkpoints/adapter4 directory and extract it there. Install the same dependencies as section 10. Run on Apple silicon with sufficient unified memory. The 4B run used the V2 raw data. AutoScientist selected rank 64, alpha 128, dropout 0.05, five epochs and learning rate 0.00015 on its second iteration.

```sh
hf download Qwen/Qwen3.5-4B --revision 851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a --local-dir checkpoints/base4
python merge_hosted.py checkpoints/base4 checkpoints/adapter4 checkpoints/merged4
for split in test fresh challenge stress order dev blind; do
  python evaluate.py checkpoints/merged4 "hosted4-$split" --split "$split" --batch 4
done
python constrained.py checkpoints/base4 constrained-qwen4 test
python constrained.py checkpoints/merged4 constrained-hosted4 test
python compare_pairs.py blind v3 hosted4
python veto.py dev test challenge stress order fresh blind
python explorer.py --scale
python verify.py
```

The adapter directory contains no private trainer state. The merge checks both base shards and all 256 adapter tensors. The offline explorer reads frozen direct outputs. Veto scores are separate. A veto on the last turn of a multistep request requires agreement on every prior turn.

### Rebuild the recorded 4B demo

Run `python offline.py` with the committed records to check each preview against replay and build cartedit-demo.html. To regenerate actual predictions use `python record_demo.py checkpoints/merged4` first. This uses the same local inference function as the live server. The offline page contains saved results for twelve fixed examples and makes no inference requests.

### Rebuild the single-file comparison

Run `python offline.py`, `python explorer.py --scale` and `python showcase.py`. Open CartEdit.html locally and select **894 contrast pairs**. Search by request, product or pair ID. The counts apply to the selected pairs. A missed clarification means the reference asks and the first system fails to ask, including invalid output. Use the arrow keys outside input fields to navigate.

### Preview regressions and digit conversion

Run `python test_grounded.py` and `python product_audit.py` to compare the live checker against its prior behavior across 2,088 recorded 4B predictions. The check covers partial product matches and Hindi undo. We developed the intervention after inspecting the errors.

We also tested converting number words and native digits before model inference. Run `python number_audit.py checkpoints/merged4` to reproduce. The script reuses unchanged outputs and records the alternate input for each changed request. On the stress set this improved 37/40 to 40/40. On composition it fell from 198/300 to 193/300. The new probe stayed at 198/240. Conversion remains disabled in the inference path.
