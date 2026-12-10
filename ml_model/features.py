import re
from urllib.parse import urlparse

SUSPICIOUS_WORDS = ["sale","offer","free","discount","cod","gift","win",
                    "login","verify","update","secure","bank","wa.me","whatsapp"]
SHORTENERS = ["bit.ly","tinyurl.com","goo.gl","t.co","cutt.ly","rebrand.ly"]
RISKY_TLDS = [".xyz",".top",".click",".shop",".online",".site",".buzz",".icu"]

def extract_features(url):
    url = url.strip().lower()
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    try:
        p = urlparse(url)
    except ValueError:
        # bad URL (like broken [ ] brackets): clean and retry
        url = url.replace("[", "").replace("]", "")
        p = urlparse(url)
    host = p.netloc
    return {
        "url_length": len(url),
        "host_length": len(host),
        "num_dots": url.count("."),
        "num_hyphens": url.count("-"),
        "num_digits": sum(c.isdigit() for c in url),
        "num_special": len(re.findall(r"[@?=&%_~]", url)),
        "has_at": int("@" in url),
        "has_ip": int(bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host.split(":")[0]))),
        "is_https": int(p.scheme == "https"),
        "num_subdomains": max(host.count(".") - 1, 0),
        "path_length": len(p.path),
        "suspicious_words": sum(w in url for w in SUSPICIOUS_WORDS),
        "is_shortener": int(any(s in host for s in SHORTENERS)),
        "risky_tld": int(any(host.endswith(t) for t in RISKY_TLDS)),
    }

if __name__ == "__main__":
    print(extract_features("http://cheap-dress-sale-offer.xyz/whatsapp"))
    print(extract_features("https://www.amazon.in"))