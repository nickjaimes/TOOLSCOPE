# TOOLSCOPE

**See the task. Choose the tool. Check the result. Take the next step.**

A small working demo of vision-guided tool use: you give a task in plain
words, a small planner picks tools step by step, runs them, shows its step
log, and composes a final answer that cites what each tool actually found.

## Status

**Demonstration — small scale.** Built and tested Dec 15, 2026 (Wave 2 of
the Multimodal Foundations Program). It proves the step-by-step tool-use
shape at small scale only — see the honest ceilings below.

## The QUENNE direction

The crew itself works this way: see the task, choose the tool, check the
result, take the next step. A foundation for studying how our own agents
should plan long work with their eyes open.

## What works

- **A rule-guided planner** — hand-written rules, **NOT an LLM** and not a
  vision model. It reads plain-word cues in the task ("read the notice",
  "what does the chart show", "what does the guide say", "work out the
  total") and builds a step plan.
- **A fixed toolbox of four tools:**
  - `ocr_read` — reads text from a sample image. By default it uses the
    saved RapidOCR output in `samples/ocr_outputs.json`, so the demo runs
    anywhere with the Python standard library only. With `--ocr` it tries
    a live RapidOCR re-run; if RapidOCR is not installed it says so plainly
    and falls back to the saved output, labelled as a fallback.
  - `retrieve` — TF-IDF word-matching search over the small text library
    in `library/` (pattern adapted from our own Wave 1 RAG-ANYTHING).
  - `caption_lookup` — looks up **human-written** image descriptions in
    `library/images.json`. A person wrote them; no vision model did.
  - `calculator` — safe arithmetic by walking the Python AST. No `eval()`.
    Only numbers and `+ - * / // % **` (small exponents) are allowed.
- **Real chains:** later steps use what earlier tools actually returned.
  Example: OCR reads "Meeting fee: 450 yen per person" from the notice
  image, then the calculator works out `450 * 12 = 5400` for 12 people.
  Another: the library says hall rental is 3000 yen per hour, then the
  calculator works out `3000 * 3 = 9000` for 3 hours.
- **A visible step log** for every run: step number, tool, why it was
  chosen, its input, and its output — printed on screen and saved as both
  JSON and readable text (to `./logs/` by default).
- **An honest refusal:** ask for something outside the toolbox (for
  example "book a flight") and it says plainly that it cannot do that part.

## How to run

No installs needed for the demo (Python 3 standard library only):

```bash
python3 run_demo.py
python3 toolscope.py "Read the notice image, find the meeting fee, and work out the total for 12 people"
python3 toolscope.py "What does the chart image show and what does the guide say about rainfall safety?"
python3 toolscope.py --list-tools
```

Optional, only if you want to re-make the samples or re-run OCR live
(free/open-source tools; nothing here needs a paid service):

```bash
pip install pillow rapidocr-onnxruntime
python3 toolscope.py --make-samples   # redraw samples/notice.png + chart.png
python3 toolscope.py --ocr-samples    # real OCR run, saves samples/ocr_outputs.json
python3 toolscope.py --ocr "Read the notice image"   # live OCR for one task
```

## Tested — real numbers (Dec 15, 2026)

Full output in `docs/DEMO-RESULTS.md`. In short:

- **8/8 prepared tasks passed.** A task passes only if the exact expected
  tool sequence ran, every expected word/number is in the final answer,
  and the step log was saved as JSON + text. Sequences proved include
  `ocr_read -> calculator`, `caption_lookup -> retrieve`,
  `ocr_read -> retrieve`, `caption_lookup -> ocr_read -> calculator`,
  `retrieve -> calculator`, and an honest-refusal task.
- **Calculator values checked:** 450 x 12 = 5400, 450 x 8 = 3600,
  3 x 400 + 200 = 1400, 3000 x 3 = 9000.
- **4/4 calculator safety checks passed** — code-injection attempts,
  `2 ** 100`, and division by zero are all refused.
- **Real OCR run** (RapidOCR): notice image 5 text blocks, chart image 6
  text blocks, all numbers read correctly (fee 450 yen; rainfall
  60 / 45 / 80 / 120). A live `--ocr` re-run of Task 1 also passed.
  One honest wart: the title was read as "COMMUNITYMEETING" (missing
  space), and in trials a "500 yen" fee was misread as "5o0" — which is
  why the sample fee is 450 yen. OCR is good, not perfect.

## Honest ceilings

- The planner is **rule-guided, not an LLM**. It only understands tasks
  phrased with cues its rules know. It does not reason freely.
- The toolbox is **fixed and small**: four tools, two sample images, two
  short library documents (6 passages). Nothing outside that can be done,
  and the demo says so instead of pretending.
- Captions are **human-written**, not vision-model output. The demo never
  truly "sees" a new image; it reads saved OCR text and written captions.
- OCR was run on **clean, rendered sample images**, not messy real-world
  photos. Real photos will read worse.
- Retrieval is **word matching** (TF-IDF), not understanding. It finds
  passages that share words with the question.
- This is a demonstration of the tool-use shape, not a general agent.

## Upstream credit

This foundation studies and prepares around an open-source work that is
**not ours**:

- **Upstream project:** ToolScope
- **Upstream home:** https://github.com/dengmengjie/ToolScope
- **Upstream license:** as stated in the upstream repository (not
  confirmed at founding; check the upstream LICENSE before any use)

All credit for the upstream work belongs to its authors. No upstream code
is copied into this repository, and nothing here presents their work as
ours. Before any future use, the upstream license must be read and
followed in full. The code here is our own small implementation; the
retrieval pattern is adapted from our own Wave 1 RAG-ANYTHING, and OCR
uses RapidOCR (rapidocr-onnxruntime, free/open-source).

## In this repository

- `README.md` — this file
- `toolscope.py` — planner + four tools (standard library; Pillow/RapidOCR
  only for the optional sample/OCR commands)
- `run_demo.py` — 8-task test/demo harness with PASS/FAIL
- `samples/` — two original sample images + saved real OCR output
- `library/` — two short guide documents + human-written image captions
- `docs/WAVE-PLAN.md` — the Wave 2 plan and its true results
- `docs/DEMO-RESULTS.md` — real run output, in full
- `LICENSE-NOTE.md` — whose words are whose, in plain language

---

*Founded by Nick Santiago · QUENNE Initiative · December 14, 2026.
Demonstration edition built December 15, 2026.*
