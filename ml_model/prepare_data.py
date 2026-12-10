import pandas as pd

df = pd.read_csv("malicious_phish.csv")
print("Original:", df.shape)

# type -> label (0 = genuine, 1 = scam)
df["label"] = df["type"].apply(lambda t: 0 if t == "benign" else 1)

# remove duplicates
df = df.drop_duplicates(subset="url")

# take equal samples
good = df[df["label"] == 0].sample(20000, random_state=42)
bad = df[df["label"] == 1].sample(20000, random_state=42)

data = pd.concat([good, bad]).sample(frac=1, random_state=42)
data = data[["url", "label"]]

data.to_csv("dataset.csv", index=False)
print(data["label"].value_counts())
print(data.head())