from decimal import Decimal

ONES = ("ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE THIRTEEN "
        "FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN").split()
TENS = "_ _ TWENTY THIRTY FORTY FIFTY SIXTY SEVENTY EIGHTY NINETY".split()
SCALES = [(10**9, "BILLION"), (10**6, "MILLION"), (10**3, "THOUSAND")]


def _under_1000(n):
    parts = []
    if n >= 100:
        parts.append(f"{ONES[n // 100]} HUNDRED")
        n %= 100
        if n:
            parts.append("AND")
    if n >= 20:
        parts.append(TENS[n // 10] + (f"-{ONES[n % 10]}" if n % 10 else ""))
    elif n or not parts:
        parts.append(ONES[n])
    return " ".join(parts)


def _int_words(n):
    if n == 0:
        return "ZERO"
    parts = []
    for size, name in SCALES:
        if n >= size:
            parts.append(f"{_under_1000(n // size)} {name}")
            n %= size
    if n:
        parts.append(_under_1000(n))
    return " ".join(parts)


def kd_in_words(amount):
    """Decimal(2000) -> 'KD TWO THOUSAND ONLY'; Decimal('12.500') -> 'KD TWELVE AND FIVE HUNDRED FILS ONLY'"""
    fils_total = int((Decimal(amount) * 1000).to_integral_value())
    kd, fils = divmod(fils_total, 1000)
    parts = []
    if kd:
        parts.append(_int_words(kd))
    if fils:
        parts.append(f"{_int_words(fils)} FILS")
    if not parts:
        return "KD ZERO ONLY"
    return "KD " + " AND ".join(parts) + " ONLY"
