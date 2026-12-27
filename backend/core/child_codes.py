"""Login codes for child accounts.

A child signs in with one code (shown to the parent once, as text and as a QR code). The code is the only
secret, so it has to survive online guessing: 10 characters from a 31-character alphabet is about 49.6 bits,
and the login endpoint is rate limited per client.

Nothing about the code is stored in clear:
  * `code_hash`  = HMAC-SHA256(pepper, "code:" + code) — how the backend finds the child from the code;
  * the child's Supabase Auth password = HMAC-SHA256(pepper, "pw:" + code) — so the backend can sign the
    child in server-side without keeping a password anywhere. A different pepper-derived string for each
    purpose means the hash in the table cannot be used as the password.
Rotating the pepper invalidates every code (an emergency switch, not routine).
"""
import hashlib
import hmac
import re
import secrets
import uuid

# No 0/O/1/I/L: the code is read off a screen or paper by a child.
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 10


def new_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def display_code(code: str) -> str:
    return f"{code[:5]}-{code[5:]}"


def normalize(raw: str) -> str:
    """Accept lower case, spaces and dashes; return the bare code, or '' if it cannot be a valid code."""
    code = re.sub(r"[\s\-_]", "", (raw or "")).upper()
    if len(code) != CODE_LENGTH or any(c not in ALPHABET for c in code):
        return ""
    return code


def _mac(pepper: str, purpose: str, code: str) -> str:
    return hmac.new(pepper.encode(), f"{purpose}:{code}".encode(), hashlib.sha256).hexdigest()


def code_hash(pepper: str, code: str) -> str:
    return _mac(pepper, "code", code)


def auth_password(pepper: str, code: str) -> str:
    return _mac(pepper, "pw", code)


def synthetic_email(domain: str) -> str:
    """The address a child's Auth user is created with. Nobody reads mail sent to it: the child never sees
    it, and the sign-in endpoint is the only way in."""
    return f"child-{uuid.uuid4()}@{domain}"
