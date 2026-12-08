"""Validators of identifier numbers by their check digit: PESEL, NIP, REGON, NRB, identity card,
land register, IBAN and payment card."""

import re
from datetime import date

_PESEL_WEIGHTS = (1, 3, 7, 9, 1, 3, 7, 9, 1, 3)
_NIP_WEIGHTS = (6, 5, 7, 2, 3, 4, 5, 6, 7)
_REGON9_WEIGHTS = (8, 9, 2, 3, 4, 5, 6, 7)
_REGON14_WEIGHTS = (2, 4, 8, 5, 0, 9, 7, 3, 6, 1, 2, 4, 8)
_ID_CARD_WEIGHTS = (7, 3, 1, 9, 7, 3, 1, 7, 3)
_LAND_REGISTER_WEIGHTS = (1, 3, 7) * 4
_PESEL_CENTURIES = (1900, 2000, 2100, 2200, 1800)
_LAND_REGISTER = {char: value for value, char in enumerate("0123456789XABCDEFGHIJKLMNOPRSTUWYZ")}
_DIGITS = frozenset("0123456789")
_IBAN = re.compile(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}")


def pesel(value: str) -> bool:
    """The checksum and a real date of birth (the century is in the month: +20 for each after 1900,
    +80 for 1800), so a tool that checks the date is not penalised."""
    digits = _digits(value)
    if len(digits) != 11 or (10 - _weighted(_PESEL_WEIGHTS, digits) % 10) % 10 != digits[10]:
        return False
    year, month, day = (10 * digits[i] + digits[i + 1] for i in (0, 2, 4))
    try:
        date(_PESEL_CENTURIES[month // 20] + year, month % 20, day)
    except ValueError:
        return False
    return True


def nip(value: str) -> bool:
    digits = _digits(value)
    return len(digits) == 10 and any(digits) and _weighted(_NIP_WEIGHTS, digits) % 11 == digits[9]


def regon(value: str) -> bool:
    """9 digits (a firm) or 14 (its local unit), each with its check digit (mod 11, 10 → 0)."""
    digits = _digits(value)
    weights = {9: _REGON9_WEIGHTS, 14: _REGON14_WEIGHTS}.get(len(digits))
    return bool(weights) and any(digits) and _weighted(weights, digits) % 11 % 10 == digits[-1]


def nrb(value: str) -> bool:
    """A Polish account number: an IBAN without its country letters."""
    return iban("PL" + re.sub(r"\s", "", value).upper().removeprefix("PL"))


def id_card(value: str) -> bool:
    """A Polish identity card (ABA300000): the weighted sum, A = 10 … Z = 35, is divisible by 10."""
    compact = re.sub(r"[\s-]", "", value).upper()
    if not re.fullmatch(r"[A-Z]{3}[0-9]{6}", compact):
        return False
    return _weighted(_ID_CARD_WEIGHTS, [int(char, 36) for char in compact]) % 10 == 0


def land_register(value: str) -> bool:
    """A land register number (WA1M/00071542/3): the check digit is the weighted sum mod 10; its
    characters are valued as digits, then X, then the letters without Q and V."""
    compact = re.sub(r"[\s/-]", "", value).upper()
    if not re.fullmatch(r"[0-9A-PR-UW-Z]{4}[0-9]{9}", compact):
        return False
    values = [_LAND_REGISTER[char] for char in compact[:12]]
    return _weighted(_LAND_REGISTER_WEIGHTS, values) % 10 == int(compact[12])


def iban(value: str) -> bool:
    compact = re.sub(r"\s", "", value).upper()
    if not _IBAN.fullmatch(compact):
        return False
    return int("".join(str(int(char, 36)) for char in compact[4:] + compact[:4])) % 97 == 1


def card(value: str) -> bool:
    digits = _digits(value)
    if len(digits) < 12:
        return True
    doubled = (
        d if i % 2 == 0 else (2 * d - 9 if d > 4 else 2 * d) for i, d in enumerate(digits[::-1])
    )
    return len(digits) <= 19 and sum(doubled) % 10 == 0


def _digits(value: str) -> list[int]:
    """The ASCII digits of a value (str.isdigit takes "²", the regex \\d Arabic-Indic digits)."""
    return [int(char) for char in value if char in _DIGITS]


def _weighted(weights: tuple[int, ...], digits: list[int]) -> int:
    return sum(weight * digit for weight, digit in zip(weights, digits, strict=False))
