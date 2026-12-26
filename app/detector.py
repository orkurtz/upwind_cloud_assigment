import sys
import ipaddress
import re
import json
from pathlib import Path

from urllib.parse import urlparse
from email import message_from_string, policy
from email.utils import parseaddr


RULES = json.loads(Path(__file__).with_name("rules.json").read_text(encoding="utf-8"))
SUSPICIOUS_TLDS = tuple(RULES["suspicious_tlds"])
URL_SHORTENERS = set(RULES["url_shorteners"])
BRANDS = RULES["brands"]
WORDING = RULES["wording"]
DANGEROUS_EXTENSIONS = set(RULES["dangerous_extensions"])
WEIGHTS = RULES["weights"]

LOOKALIKES = str.maketrans("013", "ole")


def read_email(path):
    """Return the content of an email text file."""
    with open(path, encoding="utf-8") as f:
        return f.read()

def find_ip_links(text):
    """Return the URLs whose host is an IP address."""
    suspicious = []
    urls = re.findall(r"https?://[^\s\"'<>]+", text)

    for url in urls:
        host = urlparse(url).hostname
        try:
            ipaddress.ip_address(host)
            suspicious.append(url)
        except ValueError:
            continue

    return suspicious

def find_suspicious_domains(text):
    """Return URLs with an uncommon ending or a link shortener."""
    suspicious = []
    urls = re.findall(r"https?://[^\s\"'<>]+", text)

    for url in urls:
        host = urlparse(url).hostname or ""
        if(host.endswith(SUSPICIOUS_TLDS) or host in URL_SHORTENERS):
            suspicious.append(url)
    
    return suspicious

def parse_email(text):
    """Split raw email text into its main parts."""
    msg = message_from_string(text.lstrip("\ufeff\r\n"), policy=policy.default)
    sender_name, sender_address = parseaddr(msg.get("From", ""))
    body = ""
    for kind in ("plain", "html"):
        part = msg.get_body(preferencelist=(kind,))
        if part is not None:
            body += part.get_content() + "\n"

    return {
        "sender_name": sender_name,
        "sender_address": sender_address,
        "subject": msg.get("Subject", ""),
        "body": body,
        "auth_results": msg.get("Authentication-Results", ""),
        "attachments": [part.get_filename() or "" for part in msg.iter_attachments()],

    }

def check_authentication(auth_results):
    """Return the sender authentication checks that failed."""
    reasons = []
    for check in ("spf", "dkim", "dmarc"):
        if f"{check}=fail" in auth_results.lower():
            reasons.append(f"{check.upper()} failed")
    return reasons

def check_sender(name, address):
    """Return reasons why the sender may be spoofed."""
    reasons = []
    domain = address.split("@")[-1].lower()
    normalized = domain.translate(LOOKALIKES)

    for brand, official in BRANDS.items():
        if domain == official or domain.endswith("." + official):
            continue
        if brand in name.lower():
            reasons.append(f"Name says {brand}, but domain is {domain}")
        if brand in normalized:
            reasons.append(f"Domain {domain} imitates {official}")

    return reasons

def check_wording(text):
    """Return the categories of suspicious wording found."""
    categories = []
    clean_text = " ".join(text.lower().split())

    for category, phrases in WORDING.items():
        for phrase in phrases:
            if phrase in clean_text:
                categories.append(category)
                break
    return categories

def check_attachments(filenames):
    """Return reasons why attachments look dangerous."""
    reasons = []

    for name in filenames:
        suffixes = Path(name.lower()).suffixes
        if suffixes and suffixes[-1] in DANGEROUS_EXTENSIONS:
            reasons.append(f"Dangerous file type: {name}")
            if len(suffixes) > 1:
                reasons.append(f"Double extension: {name}")

    return reasons

def calculate_score(findings):
    """Add points for each type of finding, up to 100."""
    score = 0

    if findings["attachment"]:
        score += WEIGHTS["attachment"]
    if findings["sender"]:
        score += WEIGHTS["sender"]
    if findings["ip_link"]:
        score += WEIGHTS["ip_link"]
    if findings["authentication"]:
        score += WEIGHTS["authentication"]
    if findings["suspicious_domain"]:
        score += WEIGHTS["suspicious_domain"]

    # each wording category adds points
    score += WEIGHTS["wording"] * len(findings["wording"])

    if score > 100:
        score = 100
    return score

def get_verdict(score):
    """Translate a score into a verdict."""
    if score >= 60:
        return "Likely phishing"
    elif score >= 30:
        return "Suspicious"
    else:
        return "Low risk"

def analyze_email(text):
    """Run all checks and return the score, verdict and findings."""
    parsed = parse_email(text)
    subject = parsed["subject"]
    body = parsed["body"]

    findings = {}
    findings["ip_link"] = find_ip_links(body)
    findings["suspicious_domain"] = find_suspicious_domains(body)
    findings["authentication"] = check_authentication(parsed["auth_results"])
    findings["sender"] = check_sender(parsed["sender_name"], parsed["sender_address"])
    findings["wording"] = check_wording(subject + "\n" + body)
    findings["attachment"] = check_attachments(parsed["attachments"])

    score = calculate_score(findings)
    verdict = get_verdict(score)
    return {"score": score, "verdict": verdict, "findings": findings}

if __name__ == "__main__":
    path = sys.argv[1]
    text = read_email(path)
    result = analyze_email(text)

    print("Verdict:", result["verdict"])
    print("Score:", result["score"])
    print("Indicators:")
    for name in result["findings"]:
        for item in result["findings"][name]:
            print("-", name + ":", item)
