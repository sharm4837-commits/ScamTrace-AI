import pandas as pd

df = pd.read_csv("malicious_phish.csv")
print(df.head())
print(df.columns)
print(df.iloc[:, 1].value_counts())