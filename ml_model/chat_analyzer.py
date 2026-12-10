import re

STAGES = {
    "advance_payment": ["advance", "first pay", "munnadi pay", "முதல்ல பே", "முன்பணம்", "no cod", "cod illa", "cod கிடையாது"],
    "second_payment": ["again pay", "மறுபடியும் பே", "thirumba pay", "extra amount", "release fee", "pay panna thaan anupuvom"],
    "urgency": ["urgent", "today only", "last offer", "immediately", "இன்னைக்கே"],
    "no_delivery_excuse": ["courier issue", "tracking later", "dispatch aagala", "wait pannunga"],
}

def analyze_chat(messages):
    found = []
    for i, msg in enumerate(messages):
        m = msg.lower()
        for stage, words in STAGES.items():
            if any(w in m for w in words):
                found.append((i, stage))

    stages_seen = [s for _, s in found]
    score = 0
    if "advance_payment" in stages_seen: score += 30
    if "urgency" in stages_seen: score += 15
    if "no_delivery_excuse" in stages_seen: score += 20
    # sequence matters: second payment AFTER advance payment = escalation
    if "advance_payment" in stages_seen and "second_payment" in stages_seen:
        score += 40
    return {"scam_chat_score": min(score, 100), "stages": found}

if __name__ == "__main__":
    chat = [
        "COD illa, first pay pannunga",
        "Payment panniten",
        "Courier issue, wait pannunga",
        "Thirumba pay panna thaan anupuvom",
    ]
    print(analyze_chat(chat))