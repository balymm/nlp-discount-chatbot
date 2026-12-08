# Discount chatbot — NLP final project

## What to submit (no zip/archives!)
- `bot.py`
- `questions.csv`
- `REPORT.md` (after you fill in the placeholders)

The other files are for you: `check.py` (the teacher's test script), `test_offline.py` (tests the Python part
without Ollama), `EXAM_NOTES.md` (architecture and answers for the handwritten exam).

## Run it on your laptop
1. Install Ollama from https://ollama.com and start it.
2. `ollama pull qwen3.5:9b-q4_K_M` (about 6 GB, needs about 8 GB free RAM)
3. Test: `ollama run qwen3.5:9b-q4_K_M "Hello"`
4. Put all files in one folder, open a terminal there (Python 3.9+):
   - `python test_offline.py` → should print `all passed` (no Ollama needed)
   - `python bot.py` → prints calculator tests, then lets you chat. Empty line quits.
   - `python check.py` → prints every `WRONG:` line and `N of 29 correct`
5. Copy the score and 3 wrong answers (with reason and fix) into `REPORT.md`.

## If every answer is "Sorry, I did not understand"
Run `BOT_DEBUG=1 python3 bot.py`. It prints what the model really said (`[model said]`) and the
error (`[error]`, `[ollama]`). Common causes: Ollama not running, model name wrong, old Ollama version
(update it), or the first load took too long (just try again).

## If check.py shows wrong answers
- Model picked the wrong type or number → add a short example line to `INSTRUCTIONS` in `bot.py`
  for that kind of message, run `check.py` again.
- Number came out right but the answer is wrong → bug in a Python function, fix the formula.
- Model is slow the first time → that is the model loading; later questions are faster.
- `Sorry, I did not understand` on every message → Ollama is not running, or the model name is wrong.
