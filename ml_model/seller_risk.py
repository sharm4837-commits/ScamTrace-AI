def seller_risk(answers):
    weights = {
        "redirected_to_whatsapp": 20,
        "no_cash_on_delivery": 20,
        "advance_payment_demanded": 25,
        "payment_to_personal_upi": 15,
        "second_payment_demanded": 30,
        "no_address_or_gst_details": 10,
        "ad_only_on_instagram_no_reviews": 10,
    }
    score = sum(w for k, w in weights.items() if answers.get(k))
    score = min(score, 100)

    if score < 35:
        level = "Low Risk"
    elif score < 70:
        level = "Medium Risk"
    else:
        level = "High Risk"

    return {"seller_score": score, "level": level}


def final_risk(url_score, seller_score, chat_score=None):
    if chat_score is None:
        final = round(0.5 * url_score + 0.5 * seller_score)
    else:
        final = round(0.3 * url_score + 0.3 * seller_score + 0.4 * chat_score)

    if final < 35:
        level = "Low Risk"
    elif final < 70:
        level = "Medium Risk"
    else:
        level = "High Risk"

    return {"final_score": final, "final_level": level}


if __name__ == "__main__":
    # Unga akka incident
    akka_case = {
        "redirected_to_whatsapp": True,
        "no_cash_on_delivery": True,
        "advance_payment_demanded": True,
        "payment_to_personal_upi": True,
        "second_payment_demanded": True,
        "no_address_or_gst_details": True,
        "ad_only_on_instagram_no_reviews": True,
    }
    s = seller_risk(akka_case)
    print(s)
    print(final_risk(54, s["seller_score"]))
    print(final_risk(54, s["seller_score"], 90))