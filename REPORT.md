# Discount and Percentage Chatbot — Report

**Topic.** A chatbot that answers questions about shop discounts and percentages. It handles 7 question types:
sale price after a discount, money saved, discount percent (from old and new price), original price before a
discount, two stacked discounts, discount plus sales tax, and a plain "X % of Y".

**How it works.** `bot.py` has two parts. (1) `read_question()` sends the user's message and my instructions to the
local model `qwen3.5:9b-q4_K_M` through Ollama (`/api/chat`, `format: json`, temperature 0, no thinking). The model
only returns JSON: the question type and the numbers it found (`price`, `sale_price`, `percent`, `second_percent`,
`tax_percent`), with `null` for missing values. It never calculates. (2) Plain Python does the rest:
`clean_data()` turns the values into numbers (`"$1,200"` → 1200), throws away numbers that are not in the message
(so the model cannot invent a price), and repairs the type when the extra numbers show it (a second percent means
stacked discounts). `reply()` then refuses if the type is `other`, asks for missing information if a needed number is
`null` or the numbers make no sense, and otherwise calls a calculator function such as `sale_price(price, percent)`
and returns `{"type", "value", "text"}`. Only the Python standard library is used.

**Result from `check.py`.** `[PLACEHOLDER: write the last line of check.py here, e.g. "27 of 29 correct"]`
on 29 questions (19 answer, 5 clarify, 5 refuse) = `[PLACEHOLDER %]`.

**Three wrong answers and my fixes.**
*(Fill these in from the `WRONG:` lines check.py prints. Run check.py before and after each fix.)*

1. Message: `[PLACEHOLDER]` → bot gave `[PLACEHOLDER]`, expected `[PLACEHOLDER]`.
   Reason: `[PLACEHOLDER — was it the model (wrong type / wrong number) or the Python code?]`
   Fix: `[PLACEHOLDER — e.g. added an example to INSTRUCTIONS / changed clean_data()]`
2. Message: `[PLACEHOLDER]` → bot gave `[PLACEHOLDER]`, expected `[PLACEHOLDER]`.
   Reason: `[PLACEHOLDER]` Fix: `[PLACEHOLDER]`
3. Message: `[PLACEHOLDER]` → bot gave `[PLACEHOLDER]`, expected `[PLACEHOLDER]`.
   Reason: `[PLACEHOLDER]` Fix: `[PLACEHOLDER]`

*(If check.py shows fewer than 3 mistakes, write new messages in other styles — spelling mistakes, numbers as words,
"half price", "VAT" — until you find 3, and describe those.)*

**Limits.** The bot answers one message at a time and does not remember earlier messages. Number words beyond the
simple ones ("twenty", "half") depend on the model. Money is rounded to 2 decimals.
