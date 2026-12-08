import csv
from bot import reply

rows = list(csv.DictReader(open("questions.csv", encoding="utf-8")))
correct = 0
for row in rows:
    out = reply(row["message"])
    good = out["type"] == row["type"]
    if good and row["type"] == "answer":
        expected = float(row["value"])
        good = abs(float(out["value"]) - expected) <= 0.01 * abs(expected)
    if good:
        correct += 1
    else:
        print("WRONG:", row["message"], "->", out)
print(f"{correct} of {len(rows)} correct")
