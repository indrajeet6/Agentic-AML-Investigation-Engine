import re
from typing import Dict

class PIISanitizer:
    """
    Tokenizes and sanitizes sensitive customer PII before logging 
    or exposing details in the UI[cite: 1, 2].
    """
    
    # Basic regex patterns for common PII in financial texts
    SSN_PATTERN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b')
    PHONE_PATTERN = re.compile(r'\b(?:\+?1[-.●]?)?\(?([0-9]{3})\)?[-.●]?([0-9]{3})[-.●]?([0-9]{4})\b')
    
    # Cache to maintain consistent tokenization across a session (e.g., john@example.com -> EMAIL_1)
    _token_map: Dict[str, str] = {}
    _counters: Dict[str, int] = {"EMAIL": 1, "PHONE": 1, "SSN": 1, "ACCOUNT": 1}

    @classmethod
    def _tokenize(cls, match: re.Match, pii_type: str) -> str:
        """Replaces matched PII with a consistent token."""
        value = match.group(0)
        if value not in cls._token_map:
            token = f"[{pii_type}_{cls._counters[pii_type]}]"
            cls._token_map[value] = token
            cls._counters[pii_type] += 1
        return cls._token_map[value]

    @classmethod
    def sanitize_text(cls, text: str) -> str:
        """Scans unstructured text and replaces PII with sanitized tokens."""
        if not text:
            return text
            
        text = cls.SSN_PATTERN.sub(lambda m: cls._tokenize(m, "SSN"), text)
        text = cls.EMAIL_PATTERN.sub(lambda m: cls._tokenize(m, "EMAIL"), text)
        text = cls.PHONE_PATTERN.sub(lambda m: cls._tokenize(m, "PHONE"), text)
        return text

    @classmethod
    def mask_account_number(cls, account_id: str) -> str:
        """Masks all but the last 4 digits of an account number."""
        if not account_id or len(account_id) < 5:
            return account_id
        return f"***{account_id[-4:]}"

    @classmethod
    def clear_cache(cls):
        """Clears the token map (useful between different investigation sessions)."""
        cls._token_map.clear()
        cls._counters = {"EMAIL": 1, "PHONE": 1, "SSN": 1, "ACCOUNT": 1}