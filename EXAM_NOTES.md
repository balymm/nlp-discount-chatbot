# Exam notes — Discount chatbot (learn this, the exam is handwritten, no calculator)

## 1. Architecture (Section D2: "draw the steps, with file and function names")

```
 user message (text)
        |
        v
 bot.py: reply(message)                    <- the grader / check.py calls this
        |
        v
 bot.py: read_question(message)            <- AI part
   sends INSTRUCTIONS + message to Ollama (localhost:11434/api/chat)
   model qwen3.5:9b-q4_K_M, format=json, temperature 0, think=False
   returns JSON: {"type": ..., "price": ..., "sale_price": ...,
                  "percent": ..., "second_percent": ..., "tax_percent": ...}
        |   (error / not JSON -> clarify "please rephrase")
        v
 bot.py: clean_data(data, message)         <- Python checks the model
   to_number(): "$1,200" -> 1200, "25%" -> 25
   appears_in(): number not in the message -> set to None (model invented it)
   repair type: second_percent -> stacked_discount, tax -> price_with_tax
        |
        v
 bot.py: reply() decides
   type "other"            -> REFUSE
   needed number is None   -> CLARIFY ("Please tell me the original price")
   check_values() fails    -> CLARIFY (e.g. discount > 100 %)
   else                    -> calculator function from NEEDS table
        |
        v
 bot.py: sale_price / amount_saved / percent_off / original_price /
         stacked_discount / price_with_tax / percent_of     <- plain maths
        |
        v
 {"type": "answer", "value": 60.0, "text": "After 25% off, 80 becomes 60.00."}

 Testing: check.py reads questions.csv, calls reply() on each row, compares
 type and value (1 % tolerance), prints WRONG lines and "N of M correct".
```

**Key idea:** the model *understands language* (what is asked, which numbers), Python *does maths*.
Models make arithmetic mistakes; Python does not. And if the answer is wrong, you can see who was wrong by
looking at the JSON.

## 2. The formulas (know them by heart, p = percent)
| Type | Needs | Formula | Example |
|---|---|---|---|
| sale_price | price, p | price × (1 − p/100) | 80, 25 % → 60 |
| amount_saved | price, p | price × p/100 | 80, 25 % → 20 |
| percent_off | price, sale_price | (price − sale)/price × 100 | 50 → 40 is 20 % |
| original_price | sale_price, p | sale / (1 − p/100) | 60 after 25 % → 80 |
| stacked_discount | price, p1, p2 | price × (1 − p1/100)(1 − p2/100) | 100, 20 % + 10 % → 72 (NOT 70!) |
| price_with_tax | price, p, tax | price × (1 − p/100)(1 + tax/100) | 80, 25 %, 8 % → 64.80 |
| percent_of | p, number | number × p/100 | 15 % of 240 → 36 |

Typical bugs to spot in Section B: adding stacked discounts (20 % + 10 % = 30 % → 70, wrong), original price as
sale × (1 + p) (60 × 1.25 = 75, wrong, correct 80), dividing by the new price instead of the old in percent_off.

## 3. Section A — short answers
- **A1 What does it do?** Calculates prices with discounts and percentages. E.g. "A $80 jacket is 25 % off, what
  do I pay?" (60) and "I paid 40 for a bag that was 50, what % discount?" (20 %).
- **A2 Off-topic:** "Write me a poem" → type refuse, "Sorry, I only help with discounts, sale prices and percentages."
- **A3 Why local?** Works offline; user data does not leave the computer (privacy); free, no API key.
- **A4 Why small model?** Runs on a normal laptop (≈6 GB, 8 GB RAM) and answers in a few seconds; it only has to
  read the question, not calculate, so a small model is enough.
- **A5 No numbers given:** clarify — ask for the missing information (e.g. "Please tell me the original price").
- **Why JSON?** Python can read it reliably; fixed fields; `format: json` forces valid JSON.
- **Why temperature 0?** Same question → same answer; less random, easier to test.
- **Why null for missing?** So the bot can clarify instead of the model guessing a number.

## 4. Section B — practice
- Percent from a table: (correct ÷ total) × 100. E.g. 15 of 20 = 75 %. My CSV: 29 rows (19 answer, 5 clarify,
  5 refuse) — know your own score from check.py.
- "Who made the mistake?" Look at what the model extracted. If the numbers/type were right, the Python was wrong.
  If the numbers were wrong (or invented), the model was wrong.
- "five" instead of "5": tell the model in INSTRUCTIONS to write numbers as digits ("twenty" → 20), or convert
  number words in Python (my `to_number()` and `NUMBER_WORDS`).
- Writing test messages for a topic: clarify = topic question with a number missing; refuse = different topic.

## 5. Section C — comparisons
- **Keywords with if/else instead of AI:** + fast, no 6 GB model, fully predictable. − breaks with new wording,
  spelling mistakes ("wat is the pric"), numbers in words, and cannot tell "what do I save" from "what do I pay"
  in all phrasings.
- **Let the model calculate vs Python:** Python is always correct and testable; models make arithmetic mistakes
  (especially stacked discounts).
- **95 % on own tests, 70 % on teacher's:** my questions were in my own style; teacher used other words/spelling.
  Fix: more varied examples in INSTRUCTIONS, ask friends to write test questions.
- **Clarify vs guess:** guessing a missing price gives a confident wrong number; asking is safer.

## 6. Section D — your own bot
Be ready to explain a failed message: (1) what did the model return (wrong type? missing number? invented
number?), (2) what did Python do with it, (3) fix: add an example to INSTRUCTIONS, or fix clean_data()/formula.
Example: "wat is the pric of a 40$ book wiht 35% of" → if the bot clarified, the model probably did not find the
price "40$" (dollar sign after the number). Fix: add a misspelled example with "40$" to INSTRUCTIONS.
