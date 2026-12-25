"""letter-guard: a last check on LLM-written letters before they are printed or sent."""
from .check import Rule, DEFAULT_RULES, check_letter, check_batch, BatchResult

__all__ = ["Rule", "DEFAULT_RULES", "check_letter", "check_batch", "BatchResult"]
__version__ = "0.1.0"
