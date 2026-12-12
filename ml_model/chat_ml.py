import joblib

model = joblib.load("chat_model.pkl")

def analyze_chat_ml(messages):
    labels = model.predict(messages)
    found = [(i, l) for i, l in enumerate(labels) if l != "normal"]
    seen = [l for _, l in found]
    score = 0
    if "advance_payment" in seen: score += 30
    if "urgency" in seen: score += 15
    if "no_delivery_excuse" in seen: score += 20
    # payment escalation: second payment demand AFTER an advance payment demand
    first_adv = next((i for i, l in found if l == "advance_payment"), None)
    if first_adv is not None and any(l == "second_payment" and i > first_adv for i, l in found):
        score += 40
    return {"scam_chat_score": min(score, 100), "stages": found}

if __name__ == "__main__":
    chat = [
        "COD illa, first pay pannunga",
        "Payment panniten",
        "Courier issue, wait pannunga",
        "Thirumba pay panna thaan anupuvom",
    ]
    print(analyze_chat_ml(chat))
    print(analyze_chat_ml(["Hi, M size irukka?", "COD available, delivery la pay pannalam"]))
