# Demo Results — TOOLSCOPE (Demonstration, small scale)

Real output of real runs on 2026-12-15 (JST) on this machine. Nothing here is invented: the text below is the programs' own output.

## Saved OCR run: `toolscope.py --ocr-samples` (RapidOCR, in the OCR venv)

```
Engine: rapidocr-onnxruntime (RapidOCR), run 2026-12-14T20:47:41.845990+00:00
notice.png: 5 blocks
  [0.992] COMMUNITYMEETING
  [0.981] Saturday Community Hall
  [0.999] Meeting fee: 450 yen per person
  [0.970] Doors open 9:30
  [0.999] Bring a notebook
chart.png: 6 blocks
  [0.970] RAINFALL CHART
  [0.974] Monthly rainfall mm
  [0.931] Jan 60
  [0.967] Feb 45
  [0.942] Mar 80
  [0.937] Apr 120
```

## Demo / test run: `python3 run_demo.py` (standard library only, saved OCR output)

```
[PASS] Task 1: Read the notice image, find the meeting fee, and work out the total for 12 people
       tools: ocr_read -> calculator (expected ocr_read -> calculator)
       expected in answer: ['450', '5400'] — all found
       step log saved (JSON + text): yes
       answer: [step 1 ocr_read] Text read from notice.png: COMMUNITYMEETING / Saturday Community Hall / Meeting fee: 450 yen per person / Doors open 9:30 / Bring a notebook. [step 1 ocr_read] Amount found in the image text: 450 yen. [step 2 calculator] 450 * 12 = 5400 yen for 12 people.
[PASS] Task 2: What does the chart image show and what does the guide say about rainfall safety?
       tools: caption_lookup -> retrieve (expected caption_lookup -> retrieve)
       expected in answer: ['April', 'river paths'] — all found
       step log saved (JSON + text): yes
       answer: [step 1 caption_lookup] The chart.png shows: A bar chart of monthly rainfall in millimetres from January to April. The April bar is the tallest, February is the shortest, and rainfall rises from February through April. [step 2 retrieve] The guide says (safety-guide.md, 'Rainfall safety'): During heavy rainfall, avoid river paths and flooded roads. Carry an umbrella, wear shoes with grip, and check the weather warning before travelling. Move to higher ground if the water rises quickly.
[PASS] Task 3: Read the notice image and find what the guide says about the meeting fee
       tools: ocr_read -> retrieve (expected ocr_read -> retrieve)
       expected in answer: ['450', 'exact change'] — all found
       step log saved (JSON + text): yes
       answer: [step 1 ocr_read] Text read from notice.png: COMMUNITYMEETING / Saturday Community Hall / Meeting fee: 450 yen per person / Doors open 9:30 / Bring a notebook. [step 1 ocr_read] Amount found in the image text: 450 yen. [step 2 retrieve] The guide says (community-guide.md, 'Meeting fee and payment'): The meeting fee covers the hall and tea for the community meeting. Pay the meeting fee at the door in cash, and please bring exact change when you can. The fee is charged per person for each meeting.
[PASS] Task 4: What does the notice image show, read its text, and work out the total fee for 8 people?
       tools: caption_lookup -> ocr_read -> calculator (expected caption_lookup -> ocr_read -> calculator)
       expected in answer: ['450', '3600'] — all found
       step log saved (JSON + text): yes
       answer: [step 1 caption_lookup] The notice.png shows: A printed notice for a community meeting on Saturday at the community hall. It states a meeting fee per person, the doors-open time, and asks people to bring a notebook. [step 2 ocr_read] Text read from notice.png: COMMUNITYMEETING / Saturday Community Hall / Meeting fee: 450 yen per person / Doors open 9:30 / Bring a notebook. [step 2 ocr_read] Amount found in the image text: 450 yen. [step 3 calculator] 450 * 8 = 3600 yen for 8 people.
[PASS] Task 5: Search the library for what to keep in a go-bag and calculate 3 * 400 + 200
       tools: retrieve -> calculator (expected retrieve -> calculator)
       expected in answer: ['flashlight', '1400'] — all found
       step log saved (JSON + text): yes
       answer: [step 1 retrieve] The guide says (safety-guide.md, 'Go-bag checklist'): Keep a go-bag ready with water, a flashlight, spare batteries, copies of important documents, medicine, and a phone charger. Check the go-bag every six months and replace old food and water. [step 2 calculator] 3 * 400 + 200 = 1400.
[PASS] Task 6: Read the chart image text and tell me the highest rainfall number
       tools: ocr_read (expected ocr_read)
       expected in answer: ['120'] — all found
       step log saved (JSON + text): yes
       answer: [step 1 ocr_read] Text read from chart.png: RAINFALL CHART / Monthly rainfall mm / Jan 60 / Feb 45 / Mar 80 / Apr 120. [step 1 ocr_read] Highest number read from the image: 120.
[PASS] Task 7: What does the guide say about hall rental, and work out the cost for 3 hours?
       tools: retrieve -> calculator (expected retrieve -> calculator)
       expected in answer: ['3000', '9000'] — all found
       step log saved (JSON + text): yes
       answer: [step 1 retrieve] The guide says (community-guide.md, 'Hall rental booking'): Hall rental is 3000 yen per hour for the community hall. Book the hall one week ahead at the office. The rental includes chairs, tables, and the kitchen corner. [step 2 calculator] 3000 * 3 = 9000 yen for 3 hours.
[PASS] Task 8: Read the notice image and book a flight to Manila
       tools: ocr_read (expected ocr_read)
       expected in answer: ['450', 'not in the fixed toolbox'] — all found
       step log saved (JSON + text): yes
       answer: [step 1 ocr_read] Text read from notice.png: COMMUNITYMEETING / Saturday Community Hall / Meeting fee: 450 yen per person / Doors open 9:30 / Bring a notebook. [step 1 ocr_read] Amount found in the image text: 450 yen. Honest limit: 'book a flight' is not in the fixed toolbox (ocr_read, retrieve, caption_lookup, calculator), so this demo cannot do that part.

Calculator safety checks (each must be refused):
[PASS] calculator refused "__import__('os').system('echo hi')": not allowed in calculator: Call
[PASS] calculator refused '2 ** 100': exponent too large (limit 10)
[PASS] calculator refused '10 / 0': division by zero
[PASS] calculator refused "open('x')": not allowed in calculator: Call

Summary: 8/8 tasks passed; 4/4 calculator safety checks passed
```

## One full step log (Task 1)

```
Task: Read the notice image, find the meeting fee, and work out the total for 12 people
Planner: rule-guided (hand-written rules, NOT an LLM)
Tool sequence: ocr_read -> calculator
Step 1 [ocr_read]
  why:    task asks to read text/numbers from the image
  input:  notice.png
  output: read: COMMUNITYMEETING / Saturday Community Hall / Meeting fee: 450 yen per person / Doors open 9:30 / Bring a notebook (saved RapidOCR output (samples/ocr_outputs.json, engine rapidocr-onnxruntime (RapidOCR), run 2026-12-14T20:47:41.845990+00:00))
Step 2 [calculator]
  why:    task asks for a total/cost; 450 yen came from the ocr_read step and 12 people from the task
  input:  450 * 12
  output: 450 * 12 = 5400

Answer: [step 1 ocr_read] Text read from notice.png: COMMUNITYMEETING / Saturday Community Hall / Meeting fee: 450 yen per person / Doors open 9:30 / Bring a notebook. [step 1 ocr_read] Amount found in the image text: 450 yen. [step 2 calculator] 450 * 12 = 5400 yen for 12 people.
```

## How to read this

- 8 prepared tasks. A task passes only if the exact expected tool sequence ran, every expected word/number is in the final answer, and the step log was saved as both JSON and readable text.
- Result of this run: **8/8 tasks passed; 4/4 calculator safety checks passed.**
- Calculator values checked: 450 x 12 = 5400, 450 x 8 = 3600, 3 x 400 + 200 = 1400, 3000 x 3 = 9000.
- The planner is rule-guided (hand-written rules, not an LLM). Captions are human-written. OCR ran on clean rendered samples. Retrieval is TF-IDF word matching.
