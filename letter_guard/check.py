"""Rule-based guard for LLM-written letters.

The model is asked to write a letter body. Sometimes it writes something else:
it talks to the operator ("Here is a draft..."), dumps its research notes,
leaves placeholders like [Owner Name], or formats the text as Markdown notes.
None of that may reach a real person's mailbox.

check_letter() returns "" for a clean body, or a short reason it failed.
check_batch() runs a whole batch, swaps failures for a safe fallback letter,
and raises an alarm when so many fail that the writer itself is probably broken.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional


@dataclass(frozen=True)
class Rule:
    reason: str
    pattern: re.Pattern


def _r(reason: str, pattern: str, flags: int = re.IGNORECASE) -> Rule:
    return Rule(reason, re.compile(pattern, flags))


# Order matters: the first rule that matches is the reason reported.
DEFAULT_RULES: list[Rule] = [
    # The model is talking to the operator instead of writing the letter.
    _r("model talking to the operator",
       r"\b(I can (draft|write|help you)|tell me which|if you tell me|would you like me|"
       r"let me know (if|which) you|here(?: is|'s) (?:a|the|your) (?:draft|letter|version|revised)|"
       r"I've (written|drafted)|things I can|as an AI|I don't have)"),
    # Internal research notes and system words the reader must never see.
    # Replace these with your own data sources, CRM and field names (see extra_terms).
    _r("research notes",
       r"\b(skip ?trac\w*|record kind|empty fields|the lead\b|this lead|lead sheet|"
       r"flagged|verify against|observations|cautions)\b"),
    # Unfilled template slots.
    _r("blank placeholder",
       r"\[(name|owner|address|phone|email|your|insert|agent)[^\]]*\]|\{\{|\}\}|"
       r"\bXXX\b|\bTBD\b|\bundefined\b|\bNaN\b|\bnull\b"),
    # Markdown / note formatting leaking into a printed letter.
    _r("notes formatting", r"\*\*|^#{1,4} |^\s*[-*] \*\*|^\s*\d+\. ", re.MULTILINE),
    # The template already adds the greeting and sign-off; the body must not repeat them.
    _r("second greeting", r"^\s*(dear|hi|hello)\b"),
    _r("second sign-off", r"(warm regards|sincerely|best regards),?\s*$"),
]


def check_letter(
    body: Optional[str],
    *,
    min_words: int = 35,
    max_words: int = 330,
    rules: Iterable[Rule] = DEFAULT_RULES,
    extra_terms: Iterable[str] = (),
) -> str:
    """Return "" if the letter body is safe to print, else a short reason."""
    s = (body or "").strip()
    if not s:
        return "empty"
    words = len(s.split())
    if words < min_words:
        return f"too short ({words} words)"
    if words > max_words:
        return f"too long ({words} words)"
    for rule in rules:
        if rule.pattern.search(s):
            return rule.reason
    for term in extra_terms:
        if re.search(r"\b" + re.escape(term) + r"\b", s, re.IGNORECASE):
            return f"internal term: {term}"
    return ""


@dataclass
class BatchResult:
    letters: list[str]                       # final bodies, failures replaced by the fallback
    failures: list[tuple[int, str]] = field(default_factory=list)  # (index, reason)
    writer_broken: bool = False              # True when at least half the batch failed

    @property
    def clean(self) -> int:
        return len(self.letters) - len(self.failures)

    def summary(self) -> str:
        line = f"Letter check: {self.clean}/{len(self.letters)} clean"
        if self.failures:
            line += f", {len(self.failures)} swapped for the standard letter"
        if self.writer_broken:
            line += ". WARNING: half or more failed, the letter writer looks broken; stop before printing."
        return line


def check_batch(
    bodies: list[Optional[str]],
    fallback: Callable[[int], str] | str,
    **kwargs,
) -> BatchResult:
    """Check every body. Failures are replaced with a known-good fallback letter.

    fallback: a fixed string, or a function(index) -> str to build one per recipient.
    kwargs are passed to check_letter().
    """
    out: list[str] = []
    failures: list[tuple[int, str]] = []
    for i, body in enumerate(bodies):
        why = check_letter(body, **kwargs)
        if why:
            failures.append((i, why))
            out.append(fallback(i) if callable(fallback) else fallback)
        else:
            out.append((body or "").strip())
    broken = bool(bodies) and len(failures) * 2 >= len(bodies)
    return BatchResult(out, failures, broken)
