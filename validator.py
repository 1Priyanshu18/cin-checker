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


@dataclass
class Result:
    input: str
    cleaned: str = ""
    kind: str = ""
    status: str = "Invalid"
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    listing: str = ""
    state: str = ""
    year: str = ""
    company_type: str = ""
    suggestion: str = ""
    duplicate_of: int | None = None


def check_list(text: str) -> list[Result]:
    """Check every non-blank line, in order, and mark repeats of an earlier line."""
    results = []
    first_row = {}
    for line in text.splitlines():
        if not clean(line)[0]:
            continue
        result = check_line(line)
        if result.cleaned in first_row:
            result.duplicate_of = first_row[result.cleaned]
        else:
            first_row[result.cleaned] = len(results) + 1
        results.append(result)
    return results


def check_line(line: str) -> Result:
    text, notes = clean(line)
    result = Result(input=line.strip(), cleaned=text, notes=notes)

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
        if "-" not in text:
            result.notes.append("Added the hyphen after the third character.")
        elif text != result.cleaned:
            result.notes.append("Moved the hyphen to after the third character.")
        fixes = check_llpin(result)
    elif len(compact) == 21:
        result.cleaned = compact
        if "-" in text:
            result.notes.append("Removed hyphens.")
        fixes = check_cin(result)
    else:
        result.errors.append(length_error(text))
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


def clean(line: str) -> tuple[str, list[str]]:
    notes = []
    # Category Cf covers zero-width spaces, byte-order marks, soft hyphens and similar.
    text = "".join(char for char in line if unicodedata.category(char) != "Cf")
    if text != line:
        notes.append("Removed invisible characters that came with the copied text.")
    text = text.strip()

    label = re.match(r"(CIN|LLPIN)\s*:\s*", text, re.IGNORECASE)
    if label:
        text = text[label.end() :]
        notes.append(f"Removed the '{label.group(1).upper()}:' label.")

    without_punctuation = text.rstrip(",;. ")
    if without_punctuation != text.rstrip():
        notes.append("Removed punctuation at the end.")
    text = without_punctuation

    if any(char.isspace() for char in text):
        text = "".join(text.split())
        notes.append("Removed spaces.")
    if any(dash in text for dash in DASHES):
        for dash in DASHES:
            text = text.replace(dash, "-")
        notes.append("Replaced a long dash with a normal hyphen.")
    if text != text.upper():
        text = text.upper()
        notes.append("Changed to capital letters.")
    return text, notes


def length_error(text: str) -> str:
    compact = text.replace("-", "")
    if re.match(r"[LU][0-9]", text):
        message = (
            f"This looks like a CIN, but has {len(compact)} characters. A CIN has 21."
        )
    elif re.match(r"[A-Z]{3}[0-9-]", text):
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
    return message


def check_cin(result: Result) -> dict[int, str]:
    """Fill in the details of a 21-character CIN and return suggested character fixes."""
    cin = result.cleaned
    result.kind = "Company"
    fixes = {}

    if cin[0] == "L":
        result.listing = "Listed"
    elif cin[0] == "U":
        result.listing = "Unlisted"
    else:
        result.errors.append(
            f"Position 1 must be L (listed) or U (unlisted), but is '{cin[0]}'."
        )

    check_chars(result, 2, 6, "Industry code", DIGITS, fixes)

    if check_chars(result, 7, 8, "State code", LETTERS, fixes):
        code = cin[6:8]
        if code in STATES:
            result.state = STATES[code]
        else:
            result.errors.append(
                f"State code '{code}' (positions 7-8) is not a known state code."
            )

    if check_chars(result, 9, 12, "Year of incorporation", DIGITS, fixes):
        year = int(cin[8:12])
        if year < FIRST_YEAR:
            result.errors.append(
                f"Year of incorporation (positions 9-12) is {year}, "
                f"but can't be earlier than {FIRST_YEAR}."
            )
        elif year > date.today().year:
            result.errors.append(
                f"Year of incorporation (positions 9-12) is {year}, which is in the future."
            )
        else:
            result.year = str(year)

    type_code = cin[12:15]
    if check_chars(result, 13, 15, "Company type", LETTERS, fixes):
        if type_code in COMPANY_TYPES:
            result.company_type = COMPANY_TYPES[type_code]
        else:
            result.errors.append(
                f"Company type '{type_code}' (positions 13-15) is not a known type."
            )

    if (
        check_chars(result, 16, 21, "Registration number", DIGITS, fixes)
        and cin[15:] == "000000"
    ):
        result.errors.append("Registration number (positions 16-21) can't be 000000.")

    if cin[0] == "L" and type_code in PRIVATE_TYPES:
        result.errors.append(
            f"It starts with L (listed), but {type_code} is a private company type. "
            "Private companies can't list their shares, so their CIN starts with U."
        )

    if type_code == "OPC" and result.year and int(result.year) < OPC_START_YEAR:
        result.notes.append(
            f"One person companies only started in {OPC_START_YEAR}, so this must be "
            "an older company that converted."
        )

    return fixes


def check_llpin(result: Result) -> dict[int, str]:
    """Fill in the details of an LLPIN and return suggested character fixes."""
    llpin = result.cleaned
    result.kind = "LLP"
    result.listing = "Unlisted"
    result.state = NOT_IN_LLPIN
    result.year = NOT_IN_LLPIN
    result.company_type = "Limited liability partnership"
    fixes = {}

    check_chars(result, 1, 3, "The first part", LETTERS, fixes)
    if (
        check_chars(result, 5, 8, "The number part", DIGITS, fixes)
        and llpin[4:] == "0000"
    ):
        result.errors.append("The number part (positions 5-8) can't be 0000.")

    return fixes


def check_chars(
    result: Result, start: int, end: int, name: str, allowed: str, fixes: dict
) -> bool:
    """Check that positions start..end use only allowed characters; record an error and any lookalike fixes if not."""
    value = result.cleaned[start - 1 : end]
    wrong = sum(char not in allowed for char in value)
    if not wrong:
        return True

    wanted = "digits" if allowed == DIGITS else "letters"
    message = f"{name} (positions {start}-{end}) must be {len(value)} {wanted}, but is '{value}'."
    lookalikes = LOOKS_LIKE_DIGIT if allowed == DIGITS else LOOKS_LIKE_LETTER
    # Lookalike hints are only useful when the part is mostly right.
    mostly_right = wrong * 2 <= len(value)
    for position, char in enumerate(value, start):
        if mostly_right and char not in allowed and char in lookalikes:
            fixes[position] = lookalikes[char]
            found = "letter" if allowed == DIGITS else "digit"
            message += (
                f" Position {position} is the {found} {char}; "
                f"did you mean {lookalikes[char]}?"
            )
    result.errors.append(message)
    return False
