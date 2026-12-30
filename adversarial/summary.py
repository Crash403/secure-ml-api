import json

r = json.load(open("docs/evidence/adversarial.json"))
print("Spam let through out of 128 (missed unaltered + caught spam that evaded)")
print(f"{'model':24}{'unaltered':>10}{'homoglyph':>10}{'typo':>6}{'spacing':>8}")
for m in ["sklearn_clean", "sklearn_adversarial", "distilbert_clean", "distilbert_adversarial"]:
    d = r[m]
    c, miss = d["spam_caught"], 128 - d["spam_caught"]
    a = [miss + round(d["asr_" + k] * c) for k in ("homoglyph", "typo", "spacing")]
    print(f"{m:24}{miss:>10}{a[0]:>10}{a[1]:>6}{a[2]:>8}")
