from predict import check_url
from seller_risk import seller_risk, final_risk
from chat_ml import analyze_chat_ml

url = "http://free-gift-win-offer.top/login"

seller_answers = {
    "redirected_to_whatsapp": True,
    "no_cash_on_delivery": True,
    "advance_payment_demanded": True,
    "payment_to_personal_upi": True,
    "second_payment_demanded": True,
}

chat = [
    "COD illa, first pay pannunga",
    "Courier issue, wait pannunga",
    "Thirumba pay panna thaan anupuvom",
]

u = check_url(url)
s = seller_risk(seller_answers)
c = analyze_chat_ml(chat)
f = final_risk(u["risk_score"], s["seller_score"], c["scam_chat_score"])

print("URL    :", u["risk_score"], u["risk_level"])
print("Seller :", s["seller_score"], s["level"])
print("Chat   :", c["scam_chat_score"], c["stages"])
print("FINAL  :", f)
print("Reasons:", u["reasons"])