import re
import string
import unicodedata
from dataclasses import dataclass, field
from datetime import date

STATES = {
    "AN": "Andaman & Nicobar",
    "AP": "Andhra Pradesh",
    "AR": "Arunachal Pradesh",
    "AS": "Assam",
    "BR": "Bihar",
    "CH": "Chandigarh",
    "CT": "Chhattisgarh",
    "DD": "Daman & Diu",
    "DL": "Delhi",
    "DN": "Dadra & Nagar Haveli",
    "GA": "Goa",
    "GJ": "Gujarat",
    "HP": "Himachal Pradesh",
    "HR": "Haryana",
    "JH": "Jharkhand",
    "JK": "Jammu & Kashmir",
    "KA": "Karnataka",
    "KL": "Kerala",
    "LD": "Lakshadweep",
    "LH": "Ladakh",
    "MH": "Maharashtra",
    "ML": "Meghalaya",
    "MN": "Manipur",
    "MP": "Madhya Pradesh",
    "MZ": "Mizoram",
    "NL": "Nagaland",
    "PB": "Punjab",
    "PY": "Puducherry",
    "RJ": "Rajasthan",
    "SK": "Sikkim",
    "TN": "Tamil Nadu",
    "TR": "Tripura",
    "UP": "Uttar Pradesh",
    "WB": "West Bengal",
    "TG": "Telangana",
    "TS": "Telangana",
    "OR": "Odisha",
    "OD": "Odisha",
    "UR": "Uttarakhand",
    "UT": "Uttarakhand",
    "PN": "Maharashtra (Pune ROC)",
    "TZ": "Tamil Nadu (Coimbatore ROC)",
}

COMPANY_TYPES = {
    "PLC": "Public company",
    "PTC": "Private company",
    "OPC": "One person company",
    "GOI": "Central government company",
    "SGC": "State government company",
    "NPL": "Not-for-profit company (Section 8)",
    "FTC": "Private subsidiary of a foreign company",
    "FLC": "Public subsidiary of a foreign company",
    "PLN": "Nidhi company",
    "GAP": "Public company limited by guarantee",
    "GAT": "Private company limited by guarantee",
    "ULL": "Public unlimited company",
    "ULT": "Private unlimited company",
}

PRIVATE_TYPES = {"PTC", "OPC", "FTC", "GAT", "ULT"}

FIRST_YEAR = 1850
OPC_START_YEAR = 2014

DIGITS = string.digits
LETTERS = string.ascii_uppercase
DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"

# Characters people commonly type by mistake for one another.
LOOKS_LIKE_DIGIT = {"O": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8"}
LOOKS_LIKE_LETTER = {"0": "O", "1": "I", "2": "Z", "5": "S", "8": "B"}


NOT_IN_LLPIN = "Not part of an LLPIN"
MAX_LINES = 500

# Label, first position, last position.
CIN_PARTS = [
    ("Listing", 1, 1),
    ("Industry", 2, 6),
    ("State", 7, 8),
    ("Year", 9, 12),
    ("Type", 13, 15),
    ("Reg. no.", 16, 21),
]
LLPIN_PARTS = [("Letters", 1, 3), ("Number", 5, 8)]


@dataclass
class Part:
    label: str
    value: str
    start: int
    end: int
    error_numbers: list[int] = field(default_factory=list)


@dataclass
class Result:
    input: str
    cleaned: str = ""
    kind: str = ""
    status: str = "Invalid"
    parts: list[Part] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    listing: str = ""
    state: str = ""
    year: str = ""
    company_type: str = ""
    suggestion: str = ""
    duplicate_of: int | None = None

    @property
    def category(self) -> str:
        if self.duplicate_of:
            return "duplicate"
        if self.status == "Valid":
            return "valid"
        if self.errors:
            return "problem"
        return "info"


def check_list(text: str) -> tuple[list[Result], int]:
    """Check the first MAX_LINES non-blank lines in order; also return how many were left unchecked."""
    lines = [line for line in text.splitlines() if clean(line)]
    results = []
    first_row = {}
    for line in lines[:MAX_LINES]:
        result = check_line(line)
        if result.cleaned in first_row:
            result.duplicate_of = first_row[result.cleaned]
            result.status = f"Same as row {result.duplicate_of}"
        else:
            first_row[result.cleaned] = len(results) + 1
        results.append(result)
    return results, len(lines) - len(results)


def check_line(line: str) -> Result:
    text = clean(line)
    result = Result(input=remove_invisible(line).strip(), cleaned=text)

    if re.fullmatch(r"F\d{5}", text):
        result.kind = "Foreign company"
        result.status = "Not a CIN or LLPIN"
        result.notes.append(
            "This is a Foreign Company Registration Number (FCRN), given to foreign "
            "companies with a place of business in India. It is not a CIN or LLPIN."
        )
        return result

    if re.fullmatch(r"F\d+", text):
        result.kind = "Foreign company"
        result.errors.append(
            "This looks like a foreign company number (FCRN), but has "
            f"{len(text) - 1} digits after the F. An FCRN is F followed by 5 digits, "
            "like F06840."
        )
        return result

    compact = text.replace("-", "")
    if len(compact) == 7:
        result.cleaned = compact[:3] + "-" + compact[3:]
        fixes = check_llpin(result)
    elif len(compact) == 21:
        result.cleaned = compact
        fixes = check_cin(result)
    else:
        check_length(result, text)
        return result

    if not result.errors:
        result.status = "Valid"
    elif fixes:
        candidate = list(result.cleaned)
        for position, char in fixes.items():
            candidate[position - 1] = char
        candidate = "".join(candidate)
        if check_line(candidate).status == "Valid":
            result.suggestion = candidate
    return result


def remove_invisible(text: str) -> str:
    # Category Cf covers zero-width spaces, byte-order marks, soft hyphens and similar.
    return "".join(char for char in text if unicodedata.category(char) != "Cf")


def clean(line: str) -> str:
    text = remove_invisible(line).strip()
    label = re.match(r"(CIN|LLPIN)\s*:\s*", text, re.IGNORECASE)
    if label:
        text = text[label.end() :]
    text = text.rstrip(",;. ")
    text = "".join(text.split())
    for dash in DASHES:
        text = text.replace(dash, "-")
    return text.upper()


def check_length(result: Result, text: str) -> None:
    compact = text.replace("-", "")
    if re.match(r"[LU][0-9]", text):
        result.kind = "Company"
        message = (
            f"This looks like a CIN, but has {len(compact)} characters. A CIN has 21."
        )
    elif re.match(r"[A-Z]{3}[0-9-]", text):
        result.kind = "LLP"
        message = (
            f"This looks like an LLPIN, but has {len(compact)} characters "
            "(not counting the hyphen). An LLPIN has 7: 3 letters and 4 digits, "
            "like AAA-1234."
        )
    else:
        message = (
            f"This doesn't look like a CIN or LLPIN. It has {len(compact)} characters; "
            "a CIN has 21 and an LLPIN has 7, like AAA-1234."
        )
    odd = sorted({char for char in compact if char not in DIGITS + LETTERS})
    if odd:
        listed = ", ".join(f"'{char}'" for char in odd)
        message += (
            f" It also contains characters that are not letters or digits: {listed}."
        )
    result.errors.append(message)


def split_into_parts(result: Result, layout: list[tuple[str, int, int]]) -> None:
    result.parts = [
        Part(label, result.cleaned[start - 1 : end], start, end)
        for label, start, end in layout
    ]


def add_error(result: Result, message: str, *part_indexes: int) -> None:
    """Record an error and number it on the parts it is about, so the page can link them."""
    result.errors.append(message)
    for index in part_indexes:
        result.parts[index].error_numbers.append(len(result.errors))


def check_cin(result: Result) -> dict[int, str]:
    """Fill in the details of a 21-character CIN and return suggested character fixes."""
    cin = result.cleaned
    result.kind = "Company"
    split_into_parts(result, CIN_PARTS)
    listing, industry, state, year, company_type, number = range(len(CIN_PARTS))
    fixes = {}

    if cin[0] == "L":
        result.listing = "Listed"
    elif cin[0] == "U":
        result.listing = "Unlisted"
    else:
        add_error(
            result,
            f"Position 1 must be L (listed) or U (unlisted), but is '{cin[0]}'.",
            listing,
        )

    check_chars(result, industry, "Industry code", DIGITS, fixes)

    if check_chars(result, state, "State code", LETTERS, fixes):
        code = cin[6:8]
        if code in STATES:
            result.state = STATES[code]
        else:
            add_error(
                result,
                f"State code '{code}' (positions 7-8) is not a known state code.",
                state,
            )

    if check_chars(result, year, "Year of incorporation", DIGITS, fixes):
        value = int(cin[8:12])
        if value < FIRST_YEAR:
            add_error(
                result,
                f"Year of incorporation (positions 9-12) is {value}, "
                f"but can't be earlier than {FIRST_YEAR}.",
                year,
            )
        elif value > date.today().year:
            add_error(
                result,
                f"Year of incorporation (positions 9-12) is {value}, "
                "which is in the future.",
                year,
            )
        else:
            result.year = str(value)

    type_code = cin[12:15]
    if check_chars(result, company_type, "Company type", LETTERS, fixes):
        if type_code in COMPANY_TYPES:
            result.company_type = COMPANY_TYPES[type_code]
        else:
            add_error(
                result,
                f"Company type '{type_code}' (positions 13-15) is not a known type.",
                company_type,
            )

    if (
        check_chars(result, number, "Registration number", DIGITS, fixes)
        and cin[15:] == "000000"
    ):
        add_error(
            result, "Registration number (positions 16-21) can't be 000000.", number
        )

    if cin[0] == "L" and type_code in PRIVATE_TYPES:
        add_error(
            result,
            f"It starts with L (listed), but {type_code} is a private company type. "
            "Private companies can't list their shares, so their CIN starts with U.",
            listing,
            company_type,
        )

    if type_code == "OPC" and result.year and int(result.year) < OPC_START_YEAR:
        result.notes.append(
            f"One person companies only started in {OPC_START_YEAR}, so this must be "
            "an older company that converted."
        )

    return fixes


def check_llpin(result: Result) -> dict[int, str]:
    """Fill in the details of an LLPIN and return suggested character fixes."""
    result.kind = "LLP"
    result.listing = "Unlisted"
    result.state = NOT_IN_LLPIN
    result.year = NOT_IN_LLPIN
    result.company_type = "Limited liability partnership"
    split_into_parts(result, LLPIN_PARTS)
    letters, number = range(len(LLPIN_PARTS))
    fixes = {}

    check_chars(result, letters, "The first part", LETTERS, fixes)
    if (
        check_chars(result, number, "The number part", DIGITS, fixes)
        and result.parts[number].value == "0000"
    ):
        add_error(result, "The number part (positions 5-8) can't be 0000.", number)

    return fixes


def check_chars(
    result: Result, part_index: int, name: str, allowed: str, fixes: dict
) -> bool:
    """Check that a part uses only allowed characters; record an error and any lookalike fixes if not."""
    part = result.parts[part_index]
    wrong = sum(char not in allowed for char in part.value)
    if not wrong:
        return True

    wanted = "digits" if allowed == DIGITS else "letters"
    message = (
        f"{name} (positions {part.start}-{part.end}) must be "
        f"{len(part.value)} {wanted}, but is '{part.value}'."
    )
    lookalikes = LOOKS_LIKE_DIGIT if allowed == DIGITS else LOOKS_LIKE_LETTER
    # Lookalike hints are only useful when the part is mostly right.
    mostly_right = wrong * 2 <= len(part.value)
    for position, char in enumerate(part.value, part.start):
        if mostly_right and char not in allowed and char in lookalikes:
            fixes[position] = lookalikes[char]
            found = "letter" if allowed == DIGITS else "digit"
            message += (
                f" Position {position} is the {found} {char}; "
                f"did you mean {lookalikes[char]}?"
            )
    add_error(result, message, part_index)
    return False
