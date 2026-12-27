import json
from pathlib import Path

import skops.io as sio
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from app.model import sha256

DATA = Path("data/SMSSpamCollection")
OUT = Path("models")


def build_pipeline(min_df: int = 2) -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=min_df, sublinear_tf=True)),
        ("clf", LogisticRegression(class_weight="balanced", max_iter=1000)),
    ])


def main() -> None:
    rows = [line.split("\t", 1) for line in DATA.read_text("utf-8").split("\n") if line]
    # Deduplicate BEFORE splitting, or copies leak from train into test
    unique = {text.strip(): label for label, text in rows}
    texts, labels = list(unique), [int(v == "spam") for v in unique.values()]
    x_tr, x_te, y_tr, y_te = train_test_split(
        texts, labels, test_size=0.2, stratify=labels, random_state=42)
    model = build_pipeline().fit(x_tr, y_tr)
    pred = model.predict(x_te)
    p, r, f, _ = precision_recall_fscore_support(y_te, pred, average="binary")
    metrics = {
        "rows": len(rows), "unique": len(unique), "test_size": len(y_te),
        "spam_precision": round(float(p), 4), "spam_recall": round(float(r), 4),
        "spam_f1": round(float(f), 4),
        "confusion_tn_fp_fn_tp": confusion_matrix(y_te, pred).ravel().tolist(),
    }
    OUT.mkdir(exist_ok=True)
    blob = sio.dumps(model)
    (OUT / "model.skops").write_bytes(blob)
    (OUT / "model.sha256").write_text(sha256(blob) + "\n")
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
