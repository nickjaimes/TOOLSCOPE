#!/usr/bin/env python3
"""
TOOLSCOPE demo / test harness (standard library only).

Runs 8 prepared tasks through the rule-guided planner. A task passes only
if the exact expected tool sequence ran AND every expected word/number
appears in the final answer. Calculator results are checked against the
arithmetically correct value. Step logs (JSON + text) are saved to a
temporary folder and their existence is checked, so the repository stays
clean; run toolscope.py yourself to keep a log in ./logs/.

  python3 run_demo.py                  # run and print PASS/FAIL
  python3 run_demo.py --write-results  # also write docs/DEMO-RESULTS.md
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toolscope

TASKS = [
    ("Read the notice image, find the meeting fee, and work out the "
     "total for 12 people",
     ["ocr_read", "calculator"], ["450", "5400"]),
    ("What does the chart image show and what does the guide say about "
     "rainfall safety?",
     ["caption_lookup", "retrieve"], ["April", "river paths"]),
    ("Read the notice image and find what the guide says about the "
     "meeting fee",
     ["ocr_read", "retrieve"], ["450", "exact change"]),
    ("What does the notice image show, read its text, and work out the "
     "total fee for 8 people?",
     ["caption_lookup", "ocr_read", "calculator"], ["450", "3600"]),
    ("Search the library for what to keep in a go-bag and calculate "
     "3 * 400 + 200",
     ["retrieve", "calculator"], ["flashlight", "1400"]),
    ("Read the chart image text and tell me the highest rainfall number",
     ["ocr_read"], ["120"]),
    ("What does the guide say about hall rental, and work out the cost "
     "for 3 hours?",
     ["retrieve", "calculator"], ["3000", "9000"]),
    ("Read the notice image and book a flight to Manila",
     ["ocr_read"], ["450", "not in the fixed toolbox"]),
]


def run_all():
    lines, passed = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, (task, expected_tools, expected_words) in enumerate(TASKS, 1):
            log, readable = toolscope.run_task(task, log_dir=tmp)
            tools_ok = log["tool_sequence"] == expected_tools
            missing = [w for w in expected_words
                       if w.lower() not in log["answer"].lower()]
            logs_ok = (os.path.exists(log["saved_log_json"]) and
                       os.path.exists(log["saved_log_text"]) and
                       json.load(open(log["saved_log_json"]))["task"] == task)
            ok = tools_ok and not missing and logs_ok
            passed += ok
            lines.append(f"[{'PASS' if ok else 'FAIL'}] Task {i}: {task}")
            lines.append(f"       tools: {' -> '.join(log['tool_sequence'])}"
                         f" (expected {' -> '.join(expected_tools)})")
            lines.append(f"       expected in answer: {expected_words}"
                         + (f" MISSING: {missing}" if missing else " — all found"))
            lines.append(f"       step log saved (JSON + text): "
                         f"{'yes' if logs_ok else 'NO'}")
            lines.append(f"       answer: {log['answer']}")
    # Calculator safety checks (must refuse, never eval).
    lines.append("")
    lines.append("Calculator safety checks (each must be refused):")
    safety_passed = 0
    for expr in ("__import__('os').system('echo hi')", "2 ** 100", "10 / 0",
                 "open('x')"):
        try:
            toolscope.tool_calculator(expr)
            lines.append(f"[FAIL] calculator accepted: {expr}")
        except Exception as e:  # ValueError / SyntaxError expected
            safety_passed += 1
            lines.append(f"[PASS] calculator refused {expr!r}: {e}")
    lines.append("")
    lines.append(f"Summary: {passed}/{len(TASKS)} tasks passed; "
                 f"{safety_passed}/4 calculator safety checks passed")
    return lines, passed, safety_passed


def main(argv):
    lines, passed, safety = run_all()
    print("\n".join(lines))
    if "--write-results" in argv:
        # One full step log, shown in full, from a fresh real run.
        with tempfile.TemporaryDirectory() as tmp:
            _log, sample_log = toolscope.run_task(TASKS[0][0], log_dir=tmp)
        sample_log = "\n".join(
            l for l in sample_log.splitlines()
            if not l.startswith("Saved log:"))
        ocr = json.load(open(toolscope.OCR_JSON, encoding="utf-8"))
        ocr_lines = [f"Engine: {ocr['engine']}, run {ocr['generated']}"]
        for name, entry in ocr["images"].items():
            ocr_lines.append(f"{name}: {len(entry['blocks'])} blocks")
            for b in entry["blocks"]:
                ocr_lines.append(f"  [{b['confidence']:.3f}] {b['text']}")
        doc = "\n".join([
            "# Demo Results — TOOLSCOPE (Demonstration, small scale)",
            "",
            "Real output of real runs on 2026-12-15 (JST) on this machine. "
            "Nothing here is invented: the text below is the programs' own "
            "output.",
            "",
            "## Saved OCR run: `toolscope.py --ocr-samples` "
            "(RapidOCR, in the OCR venv)",
            "",
            "```", *ocr_lines, "```",
            "",
            "## Demo / test run: `python3 run_demo.py` "
            "(standard library only, saved OCR output)",
            "",
            "```", *lines, "```",
            "",
            "## One full step log (Task 1)",
            "",
            "```", sample_log, "```",
            "",
            "## How to read this",
            "",
            f"- {len(TASKS)} prepared tasks. A task passes only if the "
            "exact expected tool sequence ran, every expected word/number "
            "is in the final answer, and the step log was saved as both "
            "JSON and readable text.",
            f"- Result of this run: **{passed}/{len(TASKS)} tasks passed; "
            f"{safety}/4 calculator safety checks passed.**",
            "- Calculator values checked: 450 x 12 = 5400, 450 x 8 = 3600, "
            "3 x 400 + 200 = 1400, 3000 x 3 = 9000.",
            "- The planner is rule-guided (hand-written rules, not an LLM). "
            "Captions are human-written. OCR ran on clean rendered "
            "samples. Retrieval is TF-IDF word matching.",
            "",
        ])
        path = os.path.join(toolscope.BASE, "docs", "DEMO-RESULTS.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(doc)
        print(f"\nWrote {path}")
    return 0 if passed == len(TASKS) and safety == 4 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
