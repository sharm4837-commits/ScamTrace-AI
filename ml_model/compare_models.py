import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from features import extract_features

df = pd.read_csv("dataset.csv")

rows, labels = [], []
for u, l in zip(df["url"], df["label"]):
    try:
        rows.append(extract_features(u))
        labels.append(l)
    except Exception:
        pass

X = pd.DataFrame(rows)
y = pd.Series(labels)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

models = {
    "Logistic Regression": LogisticRegression(max_iter=2000),
    "Random Forest": RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1),
    "Gradient Boosting": GradientBoostingClassifier(random_state=42),
}

results = []
for name, m in models.items():
    print("Training", name, "...")
    m.fit(X_train, y_train)
    p = m.predict(X_test)
    results.append({
        "Model": name,
        "Accuracy": round(accuracy_score(y_test, p), 4),
        "Precision": round(precision_score(y_test, p), 4),
        "Recall": round(recall_score(y_test, p), 4),
        "F1": round(f1_score(y_test, p), 4),
    })

table = pd.DataFrame(results)
print()
print(table.to_string(index=False))
table.to_csv("model_comparison.csv", index=False)