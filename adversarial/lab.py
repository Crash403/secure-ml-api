import argparse
import json
import random
import time
from pathlib import Path

from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

from adversarial.attacks import ATTACKS
from app.train import DATA, build_pipeline

MODEL = "distilbert/distilbert-base-uncased"
REVISION_FILE = Path("adversarial/model_revision.txt")
OUT = Path("docs/evidence/adversarial.json")


def load_split():
    # Same dedupe and split as app/train.py
    rows = [line.split("\t", 1) for line in DATA.read_text("utf-8").split("\n") if line]
    unique = {text.strip(): label for label, text in rows}
    texts, labels = list(unique), [int(v == "spam") for v in unique.values()]
    return train_test_split(texts, labels, test_size=0.2, stratify=labels, random_state=42)


def augment(texts, labels):
    """Add one perturbed copy of EVERY message, so odd characters alone don't mean spam."""
    rng = random.Random(1)
    extra = [rng.choice(list(ATTACKS.values()))(t, rng) for t in texts]
    return texts + extra, labels + labels


def evaluate(predict, texts, labels):
    pred = predict(texts)
    caught = [(i, t) for i, (t, y, p) in enumerate(zip(texts, labels, pred)) if y == 1 and p == 1]
    result = {"clean_f1": round(float(f1_score(labels, pred)), 4), "spam_caught": len(caught)}
    for name, attack in ATTACKS.items():
        bad = [attack(t, random.Random(f"test-{name}-{i}")) for i, t in caught]
        result[f"asr_{name}"] = round(sum(int(p == 0) for p in predict(bad)) / len(bad), 4)
    return result


def train_bert(texts, labels, device, epochs):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.manual_seed(42)
    pinned = {"revision": REVISION_FILE.read_text().strip()}
    tok = AutoTokenizer.from_pretrained(MODEL, **pinned)
    # safetensors only: no pickle-based weights
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL, num_labels=2, use_safetensors=True, **pinned).to(device)
    optim = torch.optim.AdamW(model.parameters(), lr=5e-5)

    def encode(batch):
        return tok(batch, truncation=True, max_length=128, padding=True,
                   return_tensors="pt").to(device)

    model.train()
    seconds = []
    for epoch in range(epochs):
        start = time.perf_counter()
        order = torch.randperm(len(texts)).tolist()
        for i in range(0, len(order), 32):
            idx = order[i:i + 32]
            y = torch.tensor([labels[j] for j in idx], device=device)
            loss = model(**encode([texts[j] for j in idx]), labels=y).loss
            loss.backward()
            optim.step()
            optim.zero_grad()
        if device == "cuda":
            torch.cuda.synchronize()
        seconds.append(round(time.perf_counter() - start, 1))
        print(f"  epoch {epoch + 1}: {seconds[-1]}s on {device}", flush=True)
    model.eval()

    def predict(batch):
        out = []
        with torch.no_grad():
            for i in range(0, len(batch), 64):
                out += model(**encode(batch[i:i + 64])).logits.argmax(-1).tolist()
        return out

    return predict, seconds


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--cpu-timing", action="store_true", help="time one epoch on CPU")
    args = args.parse_args()
    x_tr, x_te, y_tr, y_te = load_split()

    if args.cpu_timing:
        _, seconds = train_bert(x_tr, y_tr, "cpu", 1)
        print(f"CPU one epoch: {seconds[0]}s")
        return

    import torch
    if not torch.cuda.is_available():
        raise SystemExit("No GPU visible to PyTorch")
    results = {"test_size": len(y_te), "gpu": torch.cuda.get_device_name(0)}
    for kind, (x, y) in {"clean": (x_tr, y_tr), "adversarial": augment(x_tr, y_tr)}.items():
        print(f"sklearn, {kind} training", flush=True)
        results[f"sklearn_{kind}"] = evaluate(build_pipeline().fit(x, y).predict, x_te, y_te)
        print(f"distilbert, {kind} training", flush=True)
        predict, seconds = train_bert(x, y, "cuda", 2)
        results[f"distilbert_{kind}"] = evaluate(predict, x_te, y_te) | {"epoch_seconds": seconds}
    OUT.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
