import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from features import extract_features

# 1. Load data
df = pd.read_csv("dataset.csv")
print("Rows:", len(df))

# 2. URL -> numbers (bad URLs skip aagum)
print("Extracting features... (1-2 minutes aagum)")
rows, labels = [], []
skipped = 0
for u, l in zip(df["url"], df["label"]):
    try:
        rows.append(extract_features(u))
        labels.append(l)
    except Exception:
        skipped += 1

X = pd.DataFrame(rows)
y = pd.Series(labels)
print("Skipped bad URLs:", skipped)

# 3. Train / test split (80% train, 20% test)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# 4. Train model
print("Training model...")
model = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
model.fit(X_train, y_train)

# 5. Evaluate
pred = model.predict(X_test)
print("Accuracy:", round(accuracy_score(y_test, pred), 4))
print(classification_report(y_test, pred))
print("Confusion matrix:")
print(confusion_matrix(y_test, pred))

# 6. Save model
joblib.dump(model, "model.pkl")
joblib.dump(list(X.columns), "columns.pkl")
print("Model saved: model.pkl, columns.pkl")