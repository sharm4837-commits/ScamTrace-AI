import pandas as pd, joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import accuracy_score, classification_report, f1_score
from chat_analyzer import STAGES

df = pd.read_csv("chat_dataset.csv", encoding="utf-8")
print("Messages:", len(df))
print(df["label"].value_counts())

# Split by 'group' so spelling variants of the same message never appear in both train and test
gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
tr, te = next(gss.split(df, df["label"], df["group"]))
train, test = df.iloc[tr], df.iloc[te]

# ML model: character n-grams handle spelling variations (pay/pe, pannunga/panunga)
model = make_pipeline(
    TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), lowercase=True),
    LogisticRegression(max_iter=2000),
)
model.fit(train["message"], train["label"])
ml_pred = model.predict(test["message"])

# Rule-based baseline (your existing keyword analyzer)
def rule_label(msg):
    m = msg.lower()
    for stage, words in STAGES.items():
        if any(w in m for w in words):
            return stage
    return "normal"
rb_pred = [rule_label(m) for m in test["message"]]

print("\n=== ML (TF-IDF + Logistic Regression) ===")
print(classification_report(test["label"], ml_pred, zero_division=0))
print("=== Rule-based (keywords) ===")
print(classification_report(test["label"], rb_pred, zero_division=0))

res = pd.DataFrame([
    {"Method": "Rule-based keywords", "Accuracy": round(accuracy_score(test["label"], rb_pred), 4),
     "Macro F1": round(f1_score(test["label"], rb_pred, average="macro", zero_division=0), 4)},
    {"Method": "TF-IDF + Logistic Regression", "Accuracy": round(accuracy_score(test["label"], ml_pred), 4),
     "Macro F1": round(f1_score(test["label"], ml_pred, average="macro", zero_division=0), 4)},
])
print(res.to_string(index=False))
res.to_csv("chat_comparison.csv", index=False)

# Retrain on all data and save
model.fit(df["message"], df["label"])
joblib.dump(model, "chat_model.pkl")
print("Saved chat_model.pkl")
