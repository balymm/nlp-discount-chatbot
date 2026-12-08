"""Test the Python part of bot.py WITHOUT Ollama.

We replace read_question() with a fake that returns the JSON a good model would return.
This checks clean_data(), the calculator and reply(). Run: python test_offline.py
(Not part of the submission; check.py with the real model is the real test.)
"""
import bot


def j(kind, price=None, sale=None, pct=None, pct2=None, tax=None):
    return {"type": kind, "price": price, "sale_price": sale, "percent": pct,
            "second_percent": pct2, "tax_percent": tax}


CASES = [
    # message, fake model JSON, expected type, expected value
    ("A jacket costs $80 and is 25% off. What do I pay?", j("sale_price", 80, pct=25), "answer", 60),
    ("TV regular price $1,200, sale 30% off. Final price?", j("sale_price", "$1,200", pct="30%"), "answer", 840),
    ("I paid 40 for a bag that was 50. what percent?", j("percent_off", 50, 40), "answer", 20),
    ("I paid $60 after a 25% discount. Original?", j("sale_price", sale=60, pct=25), "answer", 80),   # type repaired
    ("$100 coat, 20% off then extra 10% off", j("sale_price", 100, pct=20, pct2=10), "answer", 72),  # type repaired
    ("$80 sneakers, 25% off, plus 8% tax", j("price_with_tax", 80, pct=25, tax=8), "answer", 64.8),
    ("What is 15% of 240?", j("percent_of", 240, pct=15), "answer", 36),
    ("half price on a 30 dollar pizza", j("sale_price", 30, pct=50), "answer", 15),
    ("What's the price after 20% off?", j("sale_price", pct=20), "clarify", None),
    ("What's the price after 20% off?", j("sale_price", 100, pct=20), "clarify", None),  # invented 100
    ("I paid 45 for shoes. What discount?", j("percent_off", sale=45), "clarify", None),
    ("was 40 now 50, discount?", j("percent_off", 40, 50), "clarify", None),
    ("Write me a poem", j("other"), "refuse", None),
    ("Write me a poem", "not a dict", "clarify", None),
]

failed = 0
for message, fake, want_type, want_value in CASES:
    bot.read_question = lambda m, fake=fake: fake
    out = bot.reply(message)
    ok = out["type"] == want_type and (want_value is None or abs(out["value"] - want_value) < 0.01)
    failed += not ok
    print("ok  " if ok else "FAIL", message, "->", out)
print("all passed" if not failed else f"{failed} failed")
