# Wave Plan — TOOLSCOPE

Part of the **Multimodal Foundations Program** (founder's order, Dec 15, 2026):
build the buildable foundation repositories into working editions, in waves,
honestly labelled at their true scale. Wave 1 (LOCALMIND / PRIVATE-DOCUMENT-QA,
MINICPM-OCR, RAG-ANYTHING) was built first. This repository is **Wave 2**.

## Wave 2 target — demonstration scale

A vision-guided tool-use demo at small scale, in the direction of upstream
ToolScope (dengmengjie/ToolScope — license unconfirmed; it must be read and
honoured before any use of upstream material):

1. A task is given in plain words with an image in view (e.g. "read the sign
   in this photo and find the matching entry in the library").
2. A small planner breaks the task into steps and picks from a fixed toolbox
   of the fleet's own working tools: OCR (MINICPM-OCR pipeline), retrieval
   (RAG-ANYTHING core), image-caption lookup, and a calculator/file reader.
3. Each step's result is checked before the next step is taken — the crew's
   own way of working, made visible: the demo prints the plan, the tool
   chosen at each step, and what came back.
4. The run ends with a composed answer citing its steps and sources.

## Evidence required before any status change

- Recorded runs of at least 3 prepared multi-step tasks, with the step logs
  saved as demo output and the final answers verified by hand.
- README status changes only to what the runs prove, labelled
  **"Demonstration — small scale"**.

## Honest ceilings

- The planner is a small rule-guided demonstrator over a fixed toolbox — not
  a multimodal LLM agent, and it will never claim to be one.
- Tasks are limited to what the four honest tools can truly do.

*Plan written Dec 15, 2026. Status remains: foundation — not yet built.*

---

## True results — Dec 15, 2026

Built locally and tested for real on Dec 15, 2026. Status is now
**Demonstration — small scale**, only as far as these runs prove.
Full output: `docs/DEMO-RESULTS.md`.

What was built (our own code, no upstream code copied):

- A rule-guided planner (hand-written rules, NOT an LLM) over a fixed
  toolbox of four tools: `ocr_read` (saved RapidOCR output by default,
  optional live `--ocr` re-run), `retrieve` (TF-IDF over two short library
  documents, pattern adapted from our Wave 1 RAG-ANYTHING),
  `caption_lookup` (human-written captions in `library/images.json`, not
  vision-model output), and `calculator` (AST-based, no `eval()`).
- Two original sample images drawn with Pillow (a community-meeting notice
  and a rainfall bar chart), OCR'd once for real with RapidOCR; the saved
  output ships in `samples/ocr_outputs.json` so the demo runs
  standard-library-only.
- Every run prints a step log (step, tool, why chosen, input, output),
  saves it as JSON + readable text, and composes a final answer citing
  the tool outputs. Later steps use numbers earlier tools actually found.

Evidence (exceeds the plan's "at least 3 tasks"):

- **8/8 prepared tasks passed** (`python3 run_demo.py`): exact expected
  tool sequence, expected words/numbers in the answer, and step log saved
  as JSON + text, for every task. Sequences proved:
  `ocr_read -> calculator` (450 x 12 = 5400),
  `caption_lookup -> retrieve`, `ocr_read -> retrieve`,
  `caption_lookup -> ocr_read -> calculator` (450 x 8 = 3600),
  `retrieve -> calculator` (twice; 3 x 400 + 200 = 1400 and
  3000 x 3 = 9000 from a library figure), `ocr_read` alone (highest
  chart number 120), and one honest-refusal task ("book a flight" is not
  in the fixed toolbox).
- **4/4 calculator safety checks passed** (code injection, huge exponent,
  and division by zero refused).
- **Real OCR:** notice 5 blocks, chart 6 blocks, all numbers correct
  (450 yen; 60/45/80/120). A live `--ocr` re-run of the first task also
  produced 450 x 12 = 5400. Honest warts: the title read as
  "COMMUNITYMEETING", and trial renders of a "500 yen" fee were misread
  as "5o0", so the sample fee is 450 yen.

Honest ceilings, unchanged from the plan: rule-guided planner, not an
LLM; fixed small toolbox; human-written captions; OCR on clean rendered
samples only; word-matching retrieval. Tasks outside the toolbox are
refused plainly, never faked.
