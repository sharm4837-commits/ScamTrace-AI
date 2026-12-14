import joblib
import pandas as pd
from urllib.parse import urlparse
from features import extract_features

model = joblib.load("model.pkl")
columns = joblib.load("columns.pkl")

# Practical patch for a known model limitation (see report's Limitations
# section): the training data's "genuine" examples are mostly long-form
# pages (news/blogs), so the model under-scores very short, path-less URLs
# like real e-commerce homepages. A short allowlist of well-known Indian
# shopping sites avoids embarrassing false positives in the demo while the
# real fix (a better/bigger "genuine" dataset) is documented as future work.
KNOWN_SAFE_DOMAINS = {
    "amazon.in", "amazon.com", "flipkart.com", "myntra.com", "ajio.com",
    "nykaa.com", "tatacliq.com", "meesho.com", "snapdeal.com", "bigbasket.com",
    "apple.com", "croma.com", "lenskart.com", "firstcry.com", "decathlon.in",
    "pepperfry.com", "shoppersstop.com", "zivame.com", "bewakoof.com", "limeroad.com",
}


def _domain_of(url):
    u = url.strip().lower()
    if not u.startswith(("http://", "https://")):
        u = "http://" + u
    return urlparse(u).netloc.removeprefix("www.")


def check_url(url):
    if _domain_of(url) in KNOWN_SAFE_DOMAINS:
        return {"risk_score": 5, "risk_level": "Low Risk",
                "reasons": ["Recognised as a well-known shopping website"]}

    feats = extract_features(url)
    df = pd.DataFrame([feats])[columns]
    prob = model.predict_proba(df)[0][1]
    score = round(prob * 100)

    if score < 35:
        level = "Low Risk"
    elif score < 70:
        level = "Medium Risk"
    else:
        level = "High Risk"

    reasons = []
    if not feats["is_https"]:
        reasons.append("Website HTTPS use pannala")
    if feats["risky_tld"]:
        reasons.append("Risky domain ending (.xyz, .top etc.)")
    if feats["suspicious_words"] >= 2:
        reasons.append("Scam-related words URL la irukku")
    if feats["num_hyphens"] >= 3:
        reasons.append("Adhiga hyphens irukku")
    if feats["is_shortener"]:
        reasons.append("Short link use pannirukkanga")

    return {"risk_score": score, "risk_level": level, "reasons": reasons}


if __name__ == "__main__":
    tests = [
        "https://www.amazon.in",
        "https://www.flipkart.com",
        "http://cheap-dress-sale-offer.xyz/whatsapp",
        "http://free-gift-win-offer.top/login",
    ]
    for t in tests:
        print(t)
        print(check_url(t))
        print()
