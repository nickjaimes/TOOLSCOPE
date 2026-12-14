#!/usr/bin/env python3
"""
TOOLSCOPE - Demonstration, small scale.
Our own small implementation, in the direction of the upstream ToolScope
idea (see README for upstream credit). No upstream code is used.

What it does:
- A small RULE-GUIDED planner (rules written by hand, NOT an LLM and NOT
  a vision model) reads a task in plain words, picks tools step by step
  from a fixed toolbox, runs them, prints a step log, saves the log as
  JSON + readable text, and composes a final answer citing tool outputs.
- Toolbox (fixed, four tools):
    ocr_read       read text from a sample image. By default it uses the
                   saved RapidOCR output in samples/ocr_outputs.json, so
                   the demo runs with the Python standard library only.
                   With --ocr it tries a live RapidOCR re-run (needs
                   rapidocr-onnxruntime installed); if that is not
                   available it says so plainly and falls back to the
                   saved output, labelled as a fallback.
    retrieve       TF-IDF word-matching search over the small text
                   library in library/*.md (pattern adapted from our own
                   Wave 1 RAG-ANYTHING rag.py).
    caption_lookup look up a HUMAN-WRITTEN image description in
                   library/images.json. These captions were written by a
                   person, not produced by a vision model.
    calculator     safe arithmetic by walking the Python AST. No eval().
                   Only numbers and + - * / // % ** (small exponents)
                   and parentheses are allowed.

Usage:
  python3 toolscope.py "Read the notice image, find the meeting fee, and work out the total for 12 people"
  python3 toolscope.py --ocr "Read the notice image"     # live OCR re-run if available
  python3 toolscope.py --list-tools
  python3 toolscope.py --make-samples   # regenerate sample PNGs (needs Pillow)
  python3 toolscope.py --ocr-samples    # OCR both samples, save ocr_outputs.json
                                        # (needs rapidocr-onnxruntime)
Logs are saved to ./logs/ by default (use --log-dir DIR to change).
"""
import ast
import json
import math
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(BASE, "samples")
LIBRARY = os.path.join(BASE, "library")
OCR_JSON = os.path.join(SAMPLES, "ocr_outputs.json")
IMAGES_JSON = os.path.join(LIBRARY, "images.json")

# ---------------------------------------------------------------- tools

def tool_ocr_read(image_name, live=False):
    """Return dict with text/blocks/source for a sample image."""
    if live:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError:
            saved = _saved_ocr(image_name)
            saved["source"] = ("saved OCR output (live re-run requested but "
                               "rapidocr-onnxruntime is not installed here; "
                               "honest fallback)")
            return saved
        engine = RapidOCR()
        result, _elapsed = engine(os.path.join(SAMPLES, image_name))
        blocks = []
        for box, text, conf in (result or []):
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            blocks.append({"text": text,
                           "bbox": [int(min(xs)), int(min(ys)),
                                    int(max(xs)), int(max(ys))],
                           "confidence": round(float(conf), 4)})
        blocks.sort(key=lambda b: (round(b["bbox"][1] / 20.0), b["bbox"][0]))
        return {"image": image_name, "blocks": blocks,
                "text": "\n".join(b["text"] for b in blocks),
                "source": "live RapidOCR re-run (rapidocr-onnxruntime)"}
    return _saved_ocr(image_name)


def _saved_ocr(image_name):
    data = json.load(open(OCR_JSON, encoding="utf-8"))
    entry = data["images"][image_name]
    return {"image": image_name, "blocks": entry["blocks"],
            "text": entry["text"],
            "source": "saved RapidOCR output (samples/ocr_outputs.json, "
                      f"engine {data['engine']}, run {data['generated']})"}


STOP = set("""a an the is are was were be been of to in on at for and or by
with from as it its this that these those what which who when where how why
can do does should would i you we they he she about into per me my tell
find search look guide say says image picture photo chart notice read""".split())


def _tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower())
            if (t not in STOP and len(t) > 1) or t.isdigit()]


def _load_library():
    docs = []
    for name in sorted(os.listdir(LIBRARY)):
        if not name.endswith(".md"):
            continue
        heading, buf = "", []

        def flush():
            body = " ".join(x.strip() for x in buf if x.strip())
            if body:
                docs.append({"source": name, "title": heading, "text": body})

        for line in open(os.path.join(LIBRARY, name), encoding="utf-8"):
            if line.startswith("## "):
                flush()
                buf = []
                heading = line[3:].strip()
            elif line.startswith("# "):
                continue
            else:
                buf.append(line)
        flush()
    return docs


def tool_retrieve(query, top_k=3):
    """TF-IDF cosine search over library/*.md (our Wave 1 pattern)."""
    docs = _load_library()
    n = len(docs)
    df, tfs = Counter(), []
    for d in docs:
        c = Counter(_tokens(d["title"] + " " + d["text"]))
        tfs.append(c)
        for t in c:
            df[t] += 1
    idf = {t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()}
    vecs, norms = [], []
    for c in tfs:
        v = {t: (1 + math.log(k)) * idf[t] for t, k in c.items()}
        vecs.append(v)
        norms.append(math.sqrt(sum(x * x for x in v.values())) or 1.0)
    q = Counter(_tokens(query))
    qv = {t: (1 + math.log(k)) * idf.get(t, math.log(n + 1) + 1.0)
          for t, k in q.items()}
    qn = math.sqrt(sum(x * x for x in qv.values())) or 1.0
    scored = []
    for i, v in enumerate(vecs):
        s = sum(qv[t] * v.get(t, 0.0) for t in qv) / (qn * norms[i])
        if s > 0:
            scored.append((round(s, 4), docs[i]))
    scored.sort(key=lambda x: -x[0])
    return [{"score": s, "source": d["source"], "title": d["title"],
             "text": d["text"]} for s, d in scored[:top_k]]


def tool_caption_lookup(image_name):
    entries = json.load(open(IMAGES_JSON, encoding="utf-8"))
    for e in entries:
        if e["file"] == image_name:
            return {"image": image_name, "caption": e["caption"],
                    "description": e["description"],
                    "source": "human-written caption in library/images.json "
                              "(written by a person, not a vision model)"}
    raise KeyError(f"no caption entry for {image_name}")


_ALLOWED_BINOPS = {ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv,
                   ast.Mod, ast.Pow}
_ALLOWED_UNARY = {ast.UAdd, ast.USub}


def tool_calculator(expression):
    """Safe arithmetic: walk the AST, never eval(). Numbers only."""
    tree = ast.parse(expression, mode="eval")

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)) and \
                    not isinstance(node.value, bool):
                return node.value
            raise ValueError("only numbers are allowed")
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("exponent too large (limit 10)")
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) \
                    and right == 0:
                raise ValueError("division by zero")
            return {ast.Add: lambda: left + right,
                    ast.Sub: lambda: left - right,
                    ast.Mult: lambda: left * right,
                    ast.Div: lambda: left / right,
                    ast.FloorDiv: lambda: left // right,
                    ast.Mod: lambda: left % right,
                    ast.Pow: lambda: left ** right}[type(node.op)]()
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
            val = ev(node.operand)
            return val if isinstance(node.op, ast.UAdd) else -val
        raise ValueError(f"not allowed in calculator: {type(node).__name__}")

    result = ev(tree)
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return {"expression": expression, "result": result}


# ------------------------------------------------------------- planner
# Rules, written by hand. Each rule looks for plain-word cues in the task
# and, when a cue is present, adds one step. Later steps can use numbers
# and words that earlier tools actually returned (that is the chain).

IMAGE_CUES = [("notice.png", ("notice", "sign", "poster")),
              ("chart.png", ("chart", "graph", "rainfall image"))]
UNSUPPORTED = ("book a flight", "book a hotel", "send an email",
               "send a message", "buy ", "order ", "translate",
               "phone", "call ")


def _find_image(task_l):
    for name, cues in IMAGE_CUES:
        if any(c in task_l for c in cues):
            return name
    if any(w in task_l for w in ("image", "picture", "photo")):
        return "notice.png"
    return None


def _yen_amount(text):
    m = re.search(r"(\d[\d,]*)\s*yen", text.lower())
    return int(m.group(1).replace(",", "")) if m else None


def _count_in_task(task_l):
    m = re.search(r"(\d+)\s*(people|persons|person|hours|hour|guests|"
                  r"members|tickets)", task_l)
    if m:
        return int(m.group(1)), m.group(2)
    m = re.search(r"for\s+(\d+)\b", task_l)
    return (int(m.group(1)), "units") if m else (None, None)


def _explicit_arithmetic(task):
    m = re.search(r"\d+(?:\.\d+)?\s*(?:[-+*/%]\s*\(?\s*\d+(?:\.\d+)?\s*\)?\s*)+",
                  task)
    return m.group(0).strip() if m else None


def run_task(task, live_ocr=False, log_dir=None):
    """Plan with rules, run the tools, return (log_dict, readable_text)."""
    task_l = task.lower()
    image = _find_image(task_l)
    steps = []
    ctx = {}          # what earlier tools actually returned
    findings = []     # answer lines, each citing its step

    def add_step(tool, why, inp, output, summary):
        steps.append({"step": len(steps) + 1, "tool": tool, "why": why,
                      "input": inp, "output": output,
                      "output_summary": summary})
        return steps[-1]["step"]

    wants_caption = bool(image) and any(
        w in task_l for w in ("what does", "show", "describe", "look like"))
    wants_ocr = bool(image) and any(
        w in task_l for w in ("read", "text", "fee", "sign says",
                              "written", "highest", "largest"))
    wants_retrieve = any(
        w in task_l for w in ("guide", "library", "search", "find what",
                              "what should", "keep in", "rental",
                              "safety", "go-bag", "evacuat"))
    wants_calc = any(
        w in task_l for w in ("total", "work out", "calculate", "cost",
                              "how much")) or bool(_explicit_arithmetic(task))

    # Step order rule: look first (caption), read next (OCR), then search
    # the library, then calculate with numbers the earlier tools found.
    if wants_caption:
        out = tool_caption_lookup(image)
        ctx["caption"] = out
        n = add_step("caption_lookup",
                     "task asks what the image shows; captions are "
                     "human-written, so look one up (no vision model)",
                     image, out,
                     f"{out['caption']} — {out['description']}")
        findings.append(f"[step {n} caption_lookup] The {image} shows: "
                        f"{out['description']}")

    if wants_ocr:
        out = tool_ocr_read(image, live=live_ocr)
        ctx["ocr"] = out
        flat = " / ".join(b["text"] for b in out["blocks"])
        n = add_step("ocr_read",
                     "task asks to read text/numbers from the image",
                     image, out, f"read: {flat} ({out['source']})")
        findings.append(f"[step {n} ocr_read] Text read from {image}: "
                        f"{flat}.")
        fee = _yen_amount(out["text"])
        if fee is not None:
            ctx["yen_from_ocr"] = fee
            findings.append(f"[step {n} ocr_read] Amount found in the "
                            f"image text: {fee} yen.")
        if any(w in task_l for w in ("highest", "largest", "biggest")):
            nums = [int(x) for x in re.findall(r"\b(\d+)\b", out["text"])]
            if nums:
                ctx["highest"] = max(nums)
                findings.append(f"[step {n} ocr_read] Highest number "
                                f"read from the image: {max(nums)}.")

    if wants_retrieve:
        # Chain: search words come from the task plus what earlier tools
        # returned (caption / OCR text), not from the task alone.
        extra = ""
        topic = re.search(r"\babout\s+(.+?)\??$", task_l)
        if topic:
            # The task names its search topic ("about rainfall safety"):
            # emphasise that topic instead of the caption words, which
            # would pull the search back to describing the image.
            extra += " " + topic.group(1) + " " + topic.group(1)
        elif "caption" in ctx:
            extra += " " + ctx["caption"]["caption"]
        if "ocr" in ctx and "fee" in task_l:
            extra += " meeting fee payment"
        query = task + extra
        results = tool_retrieve(query)
        ctx["retrieve"] = results
        if results:
            top = results[0]
            summary = "; ".join(
                f"{r['source']} '{r['title']}' (score {r['score']})"
                for r in results)
            n = add_step("retrieve",
                         "task asks what the guide/library says; query "
                         "built from the task plus earlier tool output",
                         query, results, summary)
            findings.append(f"[step {n} retrieve] The guide says "
                            f"({top['source']}, '{top['title']}'): "
                            f"{top['text']}")
            yen = _yen_amount(top["text"])
            if yen is not None:
                ctx["yen_from_library"] = yen
        else:
            add_step("retrieve", "task asks what the guide/library says",
                     query, [], "no matching passage found")
            findings.append("No matching passage was found in the library.")

    if wants_calc:
        expr, why = None, ""
        explicit = _explicit_arithmetic(task)
        count, unit = _count_in_task(task_l)
        yen = ctx.get("yen_from_ocr", ctx.get("yen_from_library"))
        if yen is not None and count is not None:
            src = "ocr_read" if "yen_from_ocr" in ctx else "retrieve"
            expr = f"{yen} * {count}"
            why = (f"task asks for a total/cost; {yen} yen came from the "
                   f"{src} step and {count} {unit} from the task")
        elif explicit:
            expr = explicit
            why = "task gives an arithmetic expression to calculate"
        if expr:
            try:
                out = tool_calculator(expr)
                ctx["calculator"] = out
                n = add_step("calculator", why, expr, out,
                             f"{expr} = {out['result']}")
                label = f" yen for {count} {unit}" if yen is not None \
                    and count is not None else ""
                findings.append(f"[step {n} calculator] {expr} = "
                                f"{out['result']}{label}.")
            except (ValueError, SyntaxError) as e:
                n = add_step("calculator", why, expr,
                             {"error": str(e)}, f"error: {e}")
                findings.append(f"[step {n} calculator] Could not "
                                f"calculate {expr}: {e}.")
        else:
            findings.append("A calculation was asked for, but no usable "
                            "numbers were found by the earlier tools, "
                            "so no calculation was invented.")

    unsupported = [w.strip() for w in UNSUPPORTED if w in task_l]
    if unsupported:
        findings.append(
            f"Honest limit: '{unsupported[0]}' is not in the fixed "
            f"toolbox (ocr_read, retrieve, caption_lookup, calculator), "
            f"so this demo cannot do that part.")
    if not steps:
        findings.append("No tool cue was recognised in this task. The "
                        "fixed toolbox is: ocr_read, retrieve, "
                        "caption_lookup, calculator.")

    answer = " ".join(findings)
    log = {"task": task,
           "planner": "rule-guided planner (hand-written rules, not an LLM)",
           "tool_sequence": [s["tool"] for s in steps],
           "steps": steps, "answer": answer,
           "created": datetime.now(timezone.utc).isoformat()}

    lines = [f"Task: {task}",
             "Planner: rule-guided (hand-written rules, NOT an LLM)",
             f"Tool sequence: {' -> '.join(log['tool_sequence']) or '(none)'}"]
    for s in steps:
        lines += [f"Step {s['step']} [{s['tool']}]",
                  f"  why:    {s['why']}",
                  f"  input:  {s['input']}",
                  f"  output: {s['output_summary']}"]
    lines += ["", f"Answer: {answer}"]
    readable = "\n".join(lines)

    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        slug = re.sub(r"[^a-z0-9]+", "-", task_l)[:40].strip("-")
        json_path = os.path.join(log_dir, f"{stamp}-{slug}.json")
        txt_path = os.path.join(log_dir, f"{stamp}-{slug}.txt")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=2, ensure_ascii=False)
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(readable + "\n")
        log["saved_log_json"] = json_path
        log["saved_log_text"] = txt_path
        readable += f"\nSaved log: {json_path}\nSaved log: {txt_path}"
    return log, readable


# ------------------------------------------------------- sample making

def make_samples():
    """Draw the two original sample images with Pillow (big, clean text)."""
    from PIL import Image, ImageDraw, ImageFont
    # Liberation Sans first: RapidOCR read its "500" correctly where
    # a "500 yen" fee was misread as "5o0" in the Dec 15, 2026 trials,
    # so the sample fee is 450 yen, which OCR read correctly.
    def pick(*paths):
        return next((p for p in paths if os.path.exists(p)), paths[-1])
    bold = pick("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    plain = pick("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    os.makedirs(SAMPLES, exist_ok=True)

    img = Image.new("RGB", (1400, 880), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([12, 12, 1388, 868], outline="navy", width=8)
    lines = [("COMMUNITY MEETING", bold, 78, "navy"),
             ("Saturday Community Hall", plain, 62, "black"),
             ("Meeting fee: 450 yen per person", plain, 64, "black"),
             ("Doors open 9:30", plain, 62, "black"),
             ("Bring a notebook", plain, 62, "black")]
    y = 80
    for text, font_path, size, colour in lines:
        d.text((80, y), text, font=ImageFont.truetype(font_path, size),
               fill=colour)
        y += 150
    img.save(os.path.join(SAMPLES, "notice.png"))

    img = Image.new("RGB", (900, 620), "white")
    d = ImageDraw.Draw(img)
    d.text((60, 40), "RAINFALL CHART",
           font=ImageFont.truetype(bold, 52), fill="navy")
    d.text((60, 115), "Monthly rainfall mm",
           font=ImageFont.truetype(plain, 38), fill="black")
    data = [("Jan", 60), ("Feb", 45), ("Mar", 80), ("Apr", 120)]
    y = 200
    for month, value in data:
        d.text((60, y), f"{month} {value}",
               font=ImageFont.truetype(bold, 44), fill="black")
        d.rectangle([280, y + 6, 280 + value * 4, y + 44], fill="steelblue")
        y += 100
    img.save(os.path.join(SAMPLES, "chart.png"))
    print("Wrote samples/notice.png and samples/chart.png")


def ocr_samples():
    """Run RapidOCR for real on both samples; save samples/ocr_outputs.json."""
    from rapidocr_onnxruntime import RapidOCR
    engine = RapidOCR()
    images = {}
    for name in ("notice.png", "chart.png"):
        result, _elapsed = engine(os.path.join(SAMPLES, name))
        blocks = []
        for box, text, conf in (result or []):
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            blocks.append({"text": text,
                           "bbox": [int(min(xs)), int(min(ys)),
                                    int(max(xs)), int(max(ys))],
                           "confidence": round(float(conf), 4)})
        blocks.sort(key=lambda b: (round(b["bbox"][1] / 20.0), b["bbox"][0]))
        images[name] = {"blocks": blocks,
                        "text": "\n".join(b["text"] for b in blocks)}
        print(f"{name}: {len(blocks)} blocks")
        for b in blocks:
            print(f"  [{b['confidence']:.3f}] {b['text']}")
    data = {"engine": "rapidocr-onnxruntime (RapidOCR)",
            "generated": datetime.now(timezone.utc).isoformat(),
            "note": "Real OCR output from the sample images in this folder. "
                    "The demo reads this saved output by default so it runs "
                    "with the standard library only; --ocr re-runs live.",
            "images": images}
    with open(OCR_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Saved {OCR_JSON}")


def main(argv):
    if "--make-samples" in argv:
        make_samples()
        return 0
    if "--ocr-samples" in argv:
        ocr_samples()
        return 0
    if "--list-tools" in argv:
        print("Fixed toolbox (4 tools): ocr_read, retrieve, "
              "caption_lookup, calculator")
        print("Planner: rule-guided (hand-written rules, NOT an LLM)")
        return 0
    live = "--ocr" in argv
    log_dir = "logs"
    if "--log-dir" in argv:
        i = argv.index("--log-dir")
        log_dir = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    task = " ".join(a for a in argv if a != "--ocr").strip()
    if not task:
        print(__doc__)
        return 1
    _log, readable = run_task(task, live_ocr=live, log_dir=log_dir)
    print(readable)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
