"""
# Bastionary factory for `dpop_tokens` module

from typing import Dict, List

class DpopToken:
    def __init__(self, token_id: str, token_type: str, token_value: str, token_start: int, token_end: int, token_parent: str = None):
        self.token_id = token_id
        self.token_type = token_type
        self.token_value = token_value
        self.token_start = token_start
        self.token_end = token_end
        self.token_parent = token_parent

def create_dpop_token(token_id: str, token_type: str, token_value: str, token_start: int, token_end: int, token_parent: str = None) -> DpopToken:
    return DpopToken(token_id, token_type, token_value, token_start, token_end, token_parent)

def create_dpop_token_factory() -> Dict[str, DpopToken]:
    token1 = create_dpop_token("tok1", "type1", "value1", 0, 5)
    token2 = create_dpop_token("tok2", "type2", "value2", 5, 10)
    token3 = create_dpop_token("tok3", "type3", "value3", 10, 15, "tok1")
    return {"tok1": token1, "tok2": token2, "tok3": token3}

def create_dpop_token_with_text(token_text: str, token_type: str, token_parent: str = None) -> DpopToken:
    tokens = token_text.splitlines()
    for i, line in enumerate(tokens):
        token_value = line.strip()
        if token_parent:
            token = create_dpop_token(f"tok{len(tokens)}", token_type, token_value, i, i + 1, token_parent)
        else:
            token = create_dpop_token(f"tok{len(tokens)}", token_type, token_value, i, i + 1)
    return token

def create_dpop_token_with_text_factory() -> Dict[str, DpopToken]:
    text = "This is some sample text."
    token1 = create_dpop_token_with_text(text, "type1")
    token2 = create_dpop_token_with_text(text, "type2", "tok1")
    return {"text": token1, "text_with_parent": token2}
"""
