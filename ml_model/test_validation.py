"""
Testing & Validation script for ScamTrace AI's URL risk model.

What this does:
  1. Runs check_url() on a small, hand-picked set of URLs:
       - GENUINE_URLS: real, well-known Indian shopping/brand websites
       - SUSPICIOUS_URLS: synthetic URLs written to resemble common scam
         patterns (short-lived domains, discount/urgency words, odd TLDs).
         These are NOT real scam sites pulled from the internet - they are
         samples we constructed for testing, same as a textbook test case.
  2. Scores each one, and treats "Medium Risk" or "High Risk" as a flag
     (predicted = 1), "Low Risk" as not flagged (predicted = 0).
  3. Prints and saves a confusion matrix, accuracy/precision/recall/F1,
     and the full per-URL results table.

Honesty for the report/viva:
  - This is a validation on a SMALL, SAMPLE set, not the large labeled
    test split used during training (see train_model.py / model_comparison.csv
    for that). Treat these numbers as "does it behave sensibly on URLs a
    user might actually paste in", not as the headline accuracy figure.
  - The GENUINE_URLS list is real; the SUSPICIOUS_URLS list is constructed,
    so a perfect score here does not by itself prove real-world accuracy.
"""

import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report

from predict import check_url

GENUINE_URLS = [
    "https://www.amazon.in",
    "https://www.flipkart.com",
    "https://www.myntra.com",
    "https://www.ajio.com",
    "https://www.nykaa.com",
    "https://www.tatacliq.com",
    "https://www.meesho.com",
    "https://www.snapdeal.com",
    "https://www.bigbasket.com",
    "https://www.apple.com/in",
    "https://www.croma.com",
    "https://www.lenskart.com",
    "https://www.firstcry.com",
    "https://www.decathlon.in",
    "https://www.pepperfry.com",
    "https://www.urbanic.com",
    "https://www.shoppersstop.com",
    "https://www.zivame.com",
    "https://www.bewakoof.com",
    "https://www.limeroad.com",
]

# Synthetic, scam-style URLs (not real sites) built from patterns commonly
# reported in advance-payment / fake-shop scams: urgency+discount words,
# no HTTPS, short-lived-looking TLDs, extra hyphens.
SUSPICIOUS_URLS = [
    "http://cheap-dress-sale-offer.xyz/whatsapp",
    "http://free-gift-win-offer.top/login",
    "http://mega-discount-store247.shop",
    "http://flash-sale-today-offer.click",
    "http://best-price-clearance-deal.online",
    "http://urgent-stock-clearance.site",
    "http://instant-cashback-offer.buzz",
    "http://limited-stock-hurry-now.icu",
    "http://super-saver-fashion-hub.xyz",
    "http://exclusive-deal-today-only.top",
    "http://whatsapp-order-dress-shop.click",
    "http://low-price-branded-copy.shop",
    "http://discount-zone-mega-sale.online",
    "http://trendy-wear-cheap-rate.site",
    "http://fast-delivery-discount.buzz",
    "http://offer-zone-sale-today.icu",
    "http://style-hub-clearance-sale.xyz",
    "http://grab-it-fast-offer.top",
    "http://wholesale-price-fashion.click",
    "http://daily-deal-fashion-store.shop",
]


def run():
    rows = []
    for url in GENUINE_URLS:
        r = check_url(url)
        rows.append({"url": url, "true_label": 0, "true_text": "Genuine",
                     "risk_score": r["risk_score"], "risk_level": r["risk_level"],
                     "reasons": "; ".join(r["reasons"])})
    for url in SUSPICIOUS_URLS:
        r = check_url(url)
        rows.append({"url": url, "true_label": 1, "true_text": "Suspicious",
                     "risk_score": r["risk_score"], "risk_level": r["risk_level"],
                     "reasons": "; ".join(r["reasons"])})

    df = pd.DataFrame(rows)
    df["predicted_label"] = (df["risk_level"] != "Low Risk").astype(int)
    df["predicted_text"] = df["predicted_label"].map({0: "Not flagged", 1: "Flagged"})
    df["correct"] = (df["true_label"] == df["predicted_label"])

    y_true, y_pred = df["true_label"], df["predicted_label"]
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, zero_division=0)
    rec = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])

    print("=" * 70)
    print("ScamTrace AI - URL model: sample testing & validation")
    print("=" * 70)
    print(f"Total URLs tested : {len(df)}  ({len(GENUINE_URLS)} genuine, {len(SUSPICIOUS_URLS)} suspicious)")
    print(f"Accuracy          : {acc:.2%}")
    print(f"Precision         : {prec:.2%}")
    print(f"Recall            : {rec:.2%}")
    print(f"F1 score          : {f1:.2%}")
    print()
    print("Confusion matrix (rows = actual, cols = predicted):")
    print("                 Not flagged   Flagged")
    print(f"Actually genuine      {cm[0][0]:>4}         {cm[0][1]:>4}")
    print(f"Actually suspicious   {cm[1][0]:>4}         {cm[1][1]:>4}")
    print()

    wrong = df[~df["correct"]]
    if len(wrong):
        print(f"{len(wrong)} case(s) the model got wrong:")
        print(wrong[["url", "true_text", "predicted_text", "risk_score"]].to_string(index=False))
    else:
        print("All sample URLs were classified as expected.")
    print()
    print(classification_report(y_true, y_pred, target_names=["Genuine", "Suspicious"], zero_division=0))

    df.to_csv("testing_results.csv", index=False)
    summary = pd.DataFrame([{
        "Total tested": len(df), "Accuracy": round(acc, 4), "Precision": round(prec, 4),
        "Recall": round(rec, 4), "F1": round(f1, 4),
        "True Negative (genuine, correctly not flagged)": int(cm[0][0]),
        "False Positive (genuine, wrongly flagged)": int(cm[0][1]),
        "False Negative (suspicious, missed)": int(cm[1][0]),
        "True Positive (suspicious, correctly flagged)": int(cm[1][1]),
    }])
    summary.to_csv("testing_summary.csv", index=False)
    print("Saved: testing_results.csv (per-URL detail), testing_summary.csv (headline numbers)")

    try:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(4.2, 4))
        im = ax.imshow(cm, cmap="Blues")
        for i in range(2):
            for j in range(2):
                ax.text(j, i, cm[i][j], ha="center", va="center",
                        color="white" if cm[i][j] > cm.max() / 2 else "black", fontsize=14)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Not flagged", "Flagged"])
        ax.set_yticks([0, 1]); ax.set_yticklabels(["Genuine", "Suspicious"])
        ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
        ax.set_title("Sample Testing - Confusion Matrix")
        plt.tight_layout()
        plt.savefig("testing_confusion_matrix.png", dpi=150)
        print("Saved: testing_confusion_matrix.png")
    except Exception as e:
        print("Chart skipped:", e)

    return df


if __name__ == "__main__":
    run()
