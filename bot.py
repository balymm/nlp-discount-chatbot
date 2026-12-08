"""Discount and percentage chatbot.

Pipeline: user message -> read_question() (local Ollama model, returns JSON only)
          -> clean_data() (Python checks and repairs the JSON)
          -> calculate() (plain Python maths) -> reply() returns a dict.

The AI model never calculates. It only says WHAT is asked and WHICH numbers were given.
Standard library only.
"""
import json
import os
import re
import time
import urllib.request

MODEL = os.environ.get("OLLAMA_MODEL", "qwen3.5:9b-q4_K_M")
HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

QUESTION_TYPES = ["sale_price", "amount_saved", "percent_off", "original_price",
                  "stacked_discount", "price_with_tax", "percent_of"]

# ---------------------------------------------------------------------------
# Step 1: the calculator (no AI). Percents are given as normal numbers: 20 means 20 %.
# ---------------------------------------------------------------------------

def sale_price(price, percent):
    """Price after a discount. 80 at 25 % off -> 60."""
    return price * (1 - percent / 100)


def amount_saved(price, percent):
    """Money saved by a discount. 80 at 25 % off -> 20."""
    return price * percent / 100


def percent_off(price, new_price):
    """Discount percent from old and new price. 50 -> 40 is 20 % off."""
    return (price - new_price) / price * 100


def original_price(new_price, percent):
    """Price before the discount. Paid 60 after 25 % off -> 80."""
    return new_price / (1 - percent / 100)


def stacked_discount(price, percent, second_percent):
    """Two discounts one after another (NOT added). 100, 20 % then 10 % -> 72."""
    return price * (1 - percent / 100) * (1 - second_percent / 100)


def price_with_tax(price, percent, tax_percent):
    """Discount first, then tax on the reduced price. 80, 25 % off, 8 % tax -> 64.8."""
    return price * (1 - percent / 100) * (1 + tax_percent / 100)


def percent_of(percent, number):
    """What is 15 % of 240 -> 36."""
    return number * percent / 100


# Which JSON fields each question type needs, and the function that uses them.
NEEDS = {
    "sale_price":       (["price", "percent"], sale_price),
    "amount_saved":     (["price", "percent"], amount_saved),
    "percent_off":      (["price", "sale_price"], percent_off),
    "original_price":   (["sale_price", "percent"], original_price),
    "stacked_discount": (["price", "percent", "second_percent"], stacked_discount),
    "price_with_tax":   (["price", "percent", "tax_percent"], price_with_tax),
    "percent_of":       (["percent", "price"], percent_of),
}

MISSING_TEXT = {
    "price": "the original price",
    "sale_price": "the price after the discount",
    "percent": "the discount percent",
    "second_percent": "the second discount percent",
    "tax_percent": "the tax percent",
}

# ---------------------------------------------------------------------------
# Step 2: the AI model reads the question and returns JSON. It never calculates.
# ---------------------------------------------------------------------------

INSTRUCTIONS = """You read questions about discounts, sale prices and percentages.
You do NOT calculate anything. You only find the question type and copy the numbers.
Reply only with JSON like this:
{"type": "sale_price" | "amount_saved" | "percent_off" | "original_price" |
         "stacked_discount" | "price_with_tax" | "percent_of" | "other",
 "price": number or null,
 "sale_price": number or null,
 "percent": number or null,
 "second_percent": number or null,
 "tax_percent": number or null}

Types:
- sale_price: price after a discount ("what do I pay", "new price", "how much is it now").
- amount_saved: how much money is saved by a discount.
- percent_off: original price and new price are given, the user wants the discount percent.
- original_price: the price after a discount and the percent are given, the user wants the price before.
- stacked_discount: two discounts one after another, e.g. "20% off and then extra 10% off".
- price_with_tax: a discount and a sales tax / VAT in the same question.
- percent_of: a plain percentage of a number, e.g. "what is 15% of 240".
- other: anything not about discounts or percentages (weather, jokes, other maths, other topics).

Fields:
- price: the original / full / regular price (for percent_of: the number you take the percent of).
- sale_price: the price after the discount (what the user paid / the new price).
- percent: the (first) discount percent, as a plain number: "20%" -> 20, "half price" -> 50.
- second_percent: the second discount percent (only for stacked_discount).
- tax_percent: the tax percent (only for price_with_tax).
Write numbers as plain numbers without currency signs: "$1,200" -> 1200, "twenty" -> 20.
Use null if the user did not give the value. Never guess a missing number.

Examples:
"jacket costs $80, 25% off, what do I pay?" -> {"type": "sale_price", "price": 80, "sale_price": null, "percent": 25, "second_percent": null, "tax_percent": null}
"was 50 now 40, what's the discount?" -> {"type": "percent_off", "price": 50, "sale_price": 40, "percent": null, "second_percent": null, "tax_percent": null}
"how much do I save with 30% off?" -> {"type": "amount_saved", "price": null, "sale_price": null, "percent": 30, "second_percent": null, "tax_percent": null}
"write me a poem" -> {"type": "other", "price": null, "sale_price": null, "percent": null, "second_percent": null, "tax_percent": null}"""


TIMEOUT = float(os.environ.get("BOT_TIMEOUT", "600"))   # seconds to wait for the model
DEBUG = os.environ.get("BOT_DEBUG") == "1"   # BOT_DEBUG=1 python3 bot.py shows the raw model reply


def parse_json(text):
    """Get the JSON object out of the model's text, even if it added extra text around it."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)   # remove "thinking" if any
    text = text.replace("```json", "").replace("```", "").strip()      # remove code fences
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON in the model reply: " + repr(text[:200]))
    return json.loads(text[start:end + 1])


def read_question(message):
    body = {
        "model": MODEL,
        "stream": False,
        "format": "json",
        "think": False,                  # no long "thinking": much faster
        "keep_alive": "30m",             # keep the model in memory between questions
        "options": {"temperature": 0,
                    "num_ctx": 2048,     # small context = less RAM, faster on a laptop
                    "num_predict": 300}, # the JSON answer is short, stop early
        "messages": [{"role": "system", "content": INSTRUCTIONS},
                     {"role": "user", "content": message}],
    }
    request = urllib.request.Request(HOST + "/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    started = time.time()
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        text = json.loads(response.read())["message"]["content"]
    if DEBUG:
        print(f"[model said after {time.time() - started:.0f} s]", text)
    return parse_json(text)

# ---------------------------------------------------------------------------
# Step 3: Python checks the model's JSON before using it.
# ---------------------------------------------------------------------------

NUMBER_WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
                "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
                "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
                "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
                "half": 50, "quarter": 25}


def to_number(value):
    """Turn what the model gave into a float, or None. Accepts 20, "20", "20%", "$1,200"."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().lower().replace(",", "")
    if text in NUMBER_WORDS:
        return float(NUMBER_WORDS[text])
    match = re.search(r"-?\d+(\.\d+)?", text)
    return float(match.group()) if match else None


def numbers_in(message):
    """All numbers written with digits in the message, e.g. "$1,200 at 15%" -> {1200, 15}."""
    found = re.findall(r"\d+(?:\.\d+)?", message.replace(",", ""))
    return {float(x) for x in found}


def appears_in(number, message):
    """True if this number is really in the message (guards against the model inventing one)."""
    words = re.findall(r"[a-z]+", message.lower())
    if any(w in NUMBER_WORDS for w in words):
        return True          # numbers written as words: we cannot check them with digits
    return number in numbers_in(message)


def clean_data(data, message):
    """Convert fields to numbers, drop invented numbers, and repair an obviously wrong type."""
    kind = str(data.get("type") or "other").strip().lower()
    fields = {}
    for name in MISSING_TEXT:
        number = to_number(data.get(name))
        if number is not None and not appears_in(number, message):
            number = None
        fields[name] = number

    # Repairs: the extra numbers tell us more than the type word.
    if kind in ("sale_price", "amount_saved"):
        if fields["second_percent"] is not None:
            kind = "stacked_discount"
        elif fields["tax_percent"] is not None:
            kind = "price_with_tax"
        elif (kind == "sale_price" and fields["price"] is None
              and fields["sale_price"] is not None and fields["percent"] is not None):
            kind = "original_price"
    return kind, fields

# ---------------------------------------------------------------------------
# Step 4: put it together. The grader calls reply(message).
# ---------------------------------------------------------------------------

def format_answer(kind, value, f):
    if kind == "sale_price":
        return f"After {f['percent']:g}% off, {f['price']:g} becomes {value:.2f}."
    if kind == "amount_saved":
        return f"You save {value:.2f} ({f['percent']:g}% of {f['price']:g})."
    if kind == "percent_off":
        return f"From {f['price']:g} to {f['sale_price']:g} is a discount of {value:.2f}%."
    if kind == "original_price":
        return f"The price before {f['percent']:g}% off was {value:.2f}."
    if kind == "stacked_discount":
        return (f"{f['percent']:g}% off and then {f['second_percent']:g}% off: "
                f"{f['price']:g} becomes {value:.2f}.")
    if kind == "price_with_tax":
        return (f"After {f['percent']:g}% off and {f['tax_percent']:g}% tax, "
                f"you pay {value:.2f}.")
    return f"{f['percent']:g}% of {f['price']:g} is {value:.2f}."


def check_values(kind, f):
    """Return an error text if the numbers make no sense, else None."""
    if f.get("price") is not None and f["price"] <= 0 and kind != "percent_of":
        return "The price must be more than 0."
    for name in ("percent", "second_percent"):
        if f.get(name) is not None and not 0 <= f[name] <= 100 and kind != "percent_of":
            return "A discount must be between 0% and 100%."
    if kind == "percent_off" and f["sale_price"] > f["price"]:
        return "The new price is higher than the old price, so there is no discount."
    if kind == "original_price" and f["percent"] >= 100:
        return "With 100% off the price is 0, so I cannot find the original price."
    return None


def reply(message):
    try:
        data = read_question(message)
    except Exception as error:
        if DEBUG:
            print("[error]", type(error).__name__, error)
            if hasattr(error, "read"):          # Ollama's own error message
                print("[ollama]", error.read().decode(errors="replace"))
        return {"type": "clarify", "value": None,
                "text": "Sorry, I did not understand. Please rephrase."}

    if not isinstance(data, dict):
        return {"type": "clarify", "value": None,
                "text": "Sorry, I did not understand. Please rephrase."}

    kind, fields = clean_data(data, message)
    if kind not in NEEDS:
        return {"type": "refuse", "value": None,
                "text": "Sorry, I only help with discounts, sale prices and percentages."}

    needed, function = NEEDS[kind]
    missing = [name for name in needed if fields[name] is None]
    if missing:
        wanted = " and ".join(MISSING_TEXT[name] for name in missing)
        return {"type": "clarify", "value": None, "text": f"Please tell me {wanted}."}

    problem = check_values(kind, fields)
    if problem:
        return {"type": "clarify", "value": None, "text": problem}

    value = round(function(*[fields[name] for name in needed]), 2)
    return {"type": "answer", "value": value, "text": format_answer(kind, value, fields)}


if __name__ == "__main__":
    # Quick test of the calculator, no AI needed:
    print(sale_price(80, 25))             # 60.0
    print(amount_saved(80, 25))           # 20.0
    print(percent_off(50, 40))            # 20.0
    print(original_price(60, 25))         # 80.0
    print(stacked_discount(100, 20, 10))  # 72.0
    print(price_with_tax(80, 25, 8))      # 64.8
    print(percent_of(15, 240))            # 36.0
    # Chat with the bot (needs Ollama running):
    print("Loading the model (the first answer can take a minute)...")
    print("Bot:", reply("A jacket costs $80 and is 25% off. What do I pay?"))
    while True:
        try:
            text = input("You: ")
        except EOFError:
            break
        if not text.strip():
            break
        print("Bot:", reply(text))
