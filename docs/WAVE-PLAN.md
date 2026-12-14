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
