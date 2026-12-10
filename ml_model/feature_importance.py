import joblib
import pandas as pd
import matplotlib.pyplot as plt

model = joblib.load("model.pkl")
columns = joblib.load("columns.pkl")

imp = pd.Series(model.feature_importances_, index=columns).sort_values()

print(imp.sort_values(ascending=False).round(4))

plt.figure(figsize=(8, 6))
imp.plot(kind="barh", color="#4f46e5")
plt.title("Feature Importance - ScamTrace AI")
plt.xlabel("Importance")
plt.tight_layout()
plt.savefig("feature_importance.png", dpi=150)
plt.show()