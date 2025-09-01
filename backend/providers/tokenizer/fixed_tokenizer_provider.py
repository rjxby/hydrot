from backend.providers.tokenizer.base_tokenizer_provider import BaseTokenizerProvider


class FixedTokenizerProvider(BaseTokenizerProvider):
    def __init__(self):
        super().__init__(self.__class__.__name__)

    """
    Lightweight tokenizer approximation:
      - splits on word-like tokens and punctuation
      - token count ~ number of word-like tokens
    """
    def count(self, text: str) -> int:
        if not text:
            return 0
        import re
        toks = re.findall(r"\w+|[^\s\w]", text, flags=re.UNICODE)
        return max(1, len(toks))