# ML Module - ScamTrace AI

## Functions

### 1. URL check
from predict import check_url
check_url("http://free-gift-win-offer.top/login")
Returns: {"risk_score": 54, "risk_level": "Medium Risk", "reasons": [...]}

### 2. Seller risk
from seller_risk import seller_risk
seller_risk({"redirected_to_whatsapp": True, "advance_payment_demanded": True})
Returns: {"seller_score": 45, "level": "Medium Risk"}

### 3. Chat analysis
from chat_analyzer import analyze_chat
analyze_chat(["COD illa, first pay pannunga", "Thirumba pay panna thaan anupuvom"])
Returns: {"scam_chat_score": 70, "stages": [...]}

### 4. Final score
from seller_risk import final_risk
final_risk(url_score, seller_score, chat_score)
Returns: {"final_score": 82, "final_level": "High Risk"}

## Files needed
model.pkl, columns.pkl (keep in same folder as predict.py)