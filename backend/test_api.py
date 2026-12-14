import json
from urllib import request, error

BASE = "http://127.0.0.1:5000"


def call(method, path, payload=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


print("1. Register")
print(call("POST", "/api/register", {"name": "Test User", "email": "test@example.com", "password": "secret123"}))

print("\n2. Login")
status, body = call("POST", "/api/login", {"email": "test@example.com", "password": "secret123"})
print(status, body.get("name"))
token = body.get("token")

print("\n3. Wrong password")
print(call("POST", "/api/login", {"email": "test@example.com", "password": "wrong"}))

print("\n4. Full check (logged in, gets saved)")
status, res = call("POST", "/api/full-check", {
    "url": "http://free-gift-win-offer.top/login",
    "seller_answers": {"redirected_to_whatsapp": True, "advance_payment_demanded": True},
    "chat": ["COD illa, first pay pannunga", "Thirumba pay panna thaan anupuvom"],
}, token=token)
print(status, res["final"], "saved:", res["saved"])

print("\n5. History")
print(json.dumps(call("GET", "/api/history", token=token)[1], indent=2))

print("\n6. History without login")
print(call("GET", "/api/history"))

print("\n7. Create complaint")
status, c = call("POST", "/api/complaints", {
    "victim_name": "Test User", "website_url": "http://free-gift-win-offer.top/login",
    "seller_contact": "98xxxxxx10 / seller@upi", "amount": 5000, "payment_date": "2026-12-01",
    "payment_app": "GPay", "utr": "123456789012",
    "description": "Seller moved me from Instagram to WhatsApp, asked for advance payment twice and never delivered.",
}, token=token)
print(status, c.get("reference"), c.get("status"))

print("\n8. Update status")
print(call("PATCH", "/api/complaints/%d" % c["id"], {"status": "Filed on cybercrime.gov.in", "portal_ref": "TEST123"}, token=token)[1]["status"])

print("\n9. Download PDF")
req = request.Request(BASE + "/api/complaints/%d/pdf" % c["id"], headers={"Authorization": "Bearer " + token})
with request.urlopen(req) as r:
    data = r.read()
    print(r.status, r.headers.get("Content-Type"), len(data), "bytes, starts with", data[:5])
open("sample_complaint.pdf", "wb").write(data)

print("\n10. Full-check with a seller contact that has NOT been reported yet")
status, r = call("POST", "/api/full-check", {"url": "http://free-gift-win-offer.top/login", "seller_contact": "9000011111"}, token=token)
print(r["community"])

print("\n11. Full-check on the SAME domain/contact used in the complaint above (should now show reports)")
status, r = call("POST", "/api/full-check", {"url": "http://free-gift-win-offer.top/login", "seller_contact": "seller@upi"}, token=token)
print(r["community"])
