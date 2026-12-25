import json
import pathlib

from letter_guard import check_batch, check_letter

LETTERS = json.loads((pathlib.Path(__file__).parent.parent / "examples" / "letters.json").read_text())
GOOD = LETTERS[0]


def test_clean_letter_passes():
    assert check_letter(GOOD) == ""


def test_model_talking_to_operator():
    assert check_letter(LETTERS[1]) == "model talking to the operator"


def test_research_notes():
    assert check_letter(LETTERS[2]) == "research notes"


def test_placeholders():
    assert check_letter(LETTERS[3]) == "blank placeholder"


def test_markdown_notes():
    assert check_letter(LETTERS[4]) == "notes formatting"


def test_second_greeting_and_signoff():
    assert check_letter(LETTERS[5]) == "second greeting"


def test_empty_and_length():
    assert check_letter("") == "empty"
    assert check_letter(None) == "empty"
    assert check_letter("Short note.").startswith("too short")
    assert check_letter(GOOD * 5).startswith("too long")


def test_friendly_phrases_are_not_false_alarms():
    body = GOOD + " Here is a quick update on what I am seeing this month, and I hope it is useful."
    assert check_letter(body) == ""


def test_extra_terms():
    body = GOOD + " Pulled from the MegaCRM export."
    assert check_letter(body, extra_terms=["MegaCRM"]) == "internal term: MegaCRM"


def test_batch_swaps_failures_and_flags_broken_writer():
    res = check_batch(LETTERS, fallback="STANDARD LETTER")
    assert res.clean == 1
    assert [i for i, _ in res.failures] == [1, 2, 3, 4, 5]
    assert res.letters[0] == GOOD and res.letters[1] == "STANDARD LETTER"
    assert res.writer_broken
    assert "looks broken" in res.summary()


def test_batch_healthy():
    res = check_batch([GOOD, GOOD, LETTERS[1]], fallback=lambda i: f"standard letter {i}")
    assert not res.writer_broken
    assert res.letters[2] == "standard letter 2"
    assert res.summary() == "Letter check: 2/3 clean, 1 swapped for the standard letter"
