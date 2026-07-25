import email
from email.parser import BytesParser
from email.policy import default
from bs4 import BeautifulSoup

def parse_eml(eml_bytes: bytes) -> dict:
    msg = BytesParser(policy=default).parsebytes(eml_bytes)
    
    headers = {
        "from_addr": msg.get("From", ""),
        "reply_to": msg.get("Reply-To", ""),
        "return_path": msg.get("Return-Path", ""),
        "subject": msg.get("Subject", ""),
        "spf": "NONE",
        "dkim": "NONE",
        "dmarc": "NONE",
        "domain_mismatch": False
    }

    # Extract SPF/DKIM/DMARC from Authentication-Results
    auth_results = msg.get("Authentication-Results", "")
    if auth_results:
        auth_results_lower = str(auth_results).lower()
        if "spf=pass" in auth_results_lower:
            headers["spf"] = "PASS"
        elif "spf=fail" in auth_results_lower or "spf=softfail" in auth_results_lower:
            headers["spf"] = "FAIL"
            
        if "dkim=pass" in auth_results_lower:
            headers["dkim"] = "PASS"
        elif "dkim=fail" in auth_results_lower:
            headers["dkim"] = "FAIL"
            
        if "dmarc=pass" in auth_results_lower:
            headers["dmarc"] = "PASS"
        elif "dmarc=fail" in auth_results_lower:
            headers["dmarc"] = "FAIL"

    # Domain mismatch logic
    def extract_domain(email_str):
        if not email_str: return ""
        # Handle "Name <user@domain.com>"
        if "<" in email_str and ">" in email_str:
            email_part = email_str.split("<")[1].split(">")[0]
        else:
            email_part = email_str
        if "@" in email_part:
            return email_part.split("@")[1].strip().lower()
        return email_part.strip().lower()

    from_domain = extract_domain(headers["from_addr"])
    return_domain = extract_domain(headers["return_path"])
    
    if from_domain and return_domain and from_domain != return_domain:
        headers["domain_mismatch"] = True

    # Extract body
    body_text = ""
    html_text = ""
    
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                # Only grab the first text/plain part
                if not body_text:
                    try:
                        body_text = part.get_content()
                    except:
                        pass
            elif content_type == "text/html":
                if not html_text:
                    try:
                        html_text = part.get_content()
                    except:
                        pass
    else:
        content_type = msg.get_content_type()
        if content_type == "text/plain":
            try:
                body_text = msg.get_content()
            except:
                pass
        elif content_type == "text/html":
            try:
                html_text = msg.get_content()
            except:
                pass
            
    # Fallback to HTML parsing if no plaintext is found
    if not body_text and html_text:
        soup = BeautifulSoup(html_text, "html.parser")
        body_text = soup.get_text(separator="\n", strip=True)

    if not body_text:
        body_text = "No text content found in email."

    return {
        "body_text": body_text.strip(),
        "headers": headers
    }
