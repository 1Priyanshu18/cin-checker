from datetime import date

from validator import MAX_LINES, check_line, check_list


def test_brief_cin_example():
    r = check_line("L17110MH1973PLC019786")
    assert r.status == "Valid"
    assert r.kind == "Company"
    assert r.listing == "Listed"
    assert r.state == "Maharashtra"
    assert r.year == "1973"
    assert r.company_type == "Public company"
    assert r.errors == []
    assert r.notes == []


def test_brief_llpin_example():
    r = check_line("AAA-1234")
    assert r.status == "Valid"
    assert r.kind == "LLP"
    assert r.listing == "Unlisted"
    assert r.state == "Not part of an LLPIN"
    assert r.year == "Not part of an LLPIN"


def test_lowercase_and_spaces_are_cleaned_without_notes():
    r = check_line("  l17110 mh1973plc019786 ")
    assert r.status == "Valid"
    assert r.cleaned == "L17110MH1973PLC019786"
    assert r.notes == []


def test_llpin_without_hyphen_or_with_long_dash():
    no_hyphen = check_line("aab1234")
    assert no_hyphen.status == "Valid"
    assert no_hyphen.cleaned == "AAB-1234"

    en_dash = check_line("AAB\u20131234")
    assert en_dash.status == "Valid"
    assert en_dash.cleaned == "AAB-1234"


def test_letter_o_instead_of_zero_is_not_fixed_silently():
    r = check_line("L17110MH1973PLCO19786")
    assert r.status == "Invalid"
    assert "Position 16 is the letter O; did you mean 0?" in r.errors[0]
    assert r.suggestion == "L17110MH1973PLC019786"


def test_digit_zero_instead_of_letter_in_llpin():
    r = check_line("AA0-1234")
    assert r.status == "Invalid"
    assert r.suggestion == "AAO-1234"


def test_all_problems_are_reported_and_readable_details_kept():
    r = check_line("X17110XX2999PLC000000")
    assert r.status == "Invalid"
    assert len(r.errors) == 4
    assert any("Position 1" in e for e in r.errors)
    assert any("'XX'" in e for e in r.errors)
    assert any("2999" in e for e in r.errors)
    assert any("000000" in e for e in r.errors)
    assert r.company_type == "Public company"


def test_unknown_company_type_still_shows_other_details():
    r = check_line("L17110MH1973PVT019786")
    assert r.status == "Invalid"
    assert "Company type 'PVT' (positions 13-15) is not a known type." in r.errors
    assert r.listing == "Listed"
    assert r.state == "Maharashtra"
    assert r.year == "1973"


def test_listed_private_company_is_invalid():
    for type_code in ["PTC", "OPC", "FTC", "GAT", "ULT"]:
        r = check_line(f"L17110MH2015{type_code}019786")
        assert r.status == "Invalid", type_code
        assert "private company type" in r.errors[0]


def test_state_is_not_rejected_because_of_year():
    assert check_line("L85195TG1984PLC004507").status == "Valid"


def test_alternative_state_codes():
    for code, name in [
        ("TS", "Telangana"),
        ("OD", "Odisha"),
        ("UT", "Uttarakhand"),
        ("PN", "Maharashtra (Pune ROC)"),
        ("TZ", "Tamil Nadu (Coimbatore ROC)"),
        ("LH", "Ladakh"),
    ]:
        r = check_line(f"U17110{code}2015PTC019786")
        assert r.status == "Valid", code
        assert r.state == name


def test_old_opc_is_valid_with_a_note():
    r = check_line("U74999DL2010OPC123456")
    assert r.status == "Valid"
    assert any("only started in 2014" in n for n in r.notes)


def test_industry_code_99999_is_accepted():
    assert check_line("U99999DL2000PTC012345").status == "Valid"


def test_year_limits():
    assert check_line("U17110MH1850PTC019786").status == "Valid"
    assert check_line("U17110MH1849PTC019786").status == "Invalid"
    this_year = date.today().year
    assert check_line(f"U17110MH{this_year}PTC019786").status == "Valid"
    assert check_line(f"U17110MH{this_year + 1}PTC019786").status == "Invalid"


def test_llpin_number_cannot_be_zero():
    r = check_line("AAA-0000")
    assert r.status == "Invalid"
    assert "can't be 0000" in r.errors[0]


def test_foreign_company_number():
    r = check_line("f06840")
    assert r.status == "Not a CIN or LLPIN"
    assert r.kind == "Foreign company"


def test_wrong_length():
    assert "has 20" in check_line("L17110MH1973PLC01978").errors[0]
    assert "AAA-1234" in check_line("AAA-12345").errors[0]


def test_list_skips_blank_lines_keeps_order_and_marks_duplicates():
    results, unchecked = check_list(
        "AAA-1234\n\n  \nL17110MH1973PLC019786\r\naaa1234\n"
    )
    assert unchecked == 0
    assert [r.input for r in results] == [
        "AAA-1234",
        "L17110MH1973PLC019786",
        "aaa1234",
    ]
    assert results[0].duplicate_of is None
    assert results[2].duplicate_of == 1
    assert results[2].status == "Same as row 1"
    assert results[2].category == "duplicate"


def test_invisible_characters_are_removed():
    for invisible in ["\ufeff", "\u200b", "\u200d", "\u2060", "\u00ad"]:
        r = check_line(f"{invisible}L17110MH1973PLC0{invisible}19786")
        assert r.status == "Valid", repr(invisible)
        assert r.cleaned == "L17110MH1973PLC019786"
        assert r.input == "L17110MH1973PLC019786"


def test_line_with_only_invisible_characters_is_skipped():
    results, _ = check_list("\ufeff\nAAA-1234\n\u200b")
    assert len(results) == 1


def test_label_and_trailing_punctuation_are_removed():
    r = check_line("CIN: L17110MH1973PLC019786,")
    assert r.status == "Valid"
    assert r.cleaned == "L17110MH1973PLC019786"
    assert r.notes == []

    r = check_line("llpin : aaa-1234 ;.")
    assert r.status == "Valid"
    assert r.cleaned == "AAA-1234"


def test_wrong_length_messages_always_give_the_count():
    cin = check_line("L17110MH1973PLC01978").errors[0]
    assert "looks like a CIN" in cin and "20 characters" in cin

    llpin = check_line("AAA-12345").errors[0]
    assert "looks like an LLPIN" in llpin and "8 characters" in llpin

    name = check_line("Reliance Industries").errors[0]
    assert "doesn't look like a CIN or LLPIN" in name
    assert "18 characters" in name


def test_f_with_wrong_number_of_digits_is_a_bad_foreign_company_number():
    for text in ["F0684", "F068401"]:
        r = check_line(text)
        assert r.status == "Invalid"
        assert r.kind == "Foreign company"
        assert "foreign company number (FCRN)" in r.errors[0]


def test_hints_only_when_a_part_is_mostly_right():
    r = check_line("1234-AAA")
    assert r.status == "Invalid"
    assert not any("did you mean" in e for e in r.errors)
    assert r.suggestion == ""

    year_typo = check_line("L17110MH2O1OPLC019786")
    assert "Position 10 is the letter O; did you mean 0?" in year_typo.errors[0]
    assert year_typo.suggestion == "L17110MH2010PLC019786"


def test_cin_is_split_into_labelled_parts():
    r = check_line("L17110MH1973PLC019786")
    assert [(p.label, p.value) for p in r.parts] == [
        ("Listing", "L"),
        ("Industry", "17110"),
        ("State", "MH"),
        ("Year", "1973"),
        ("Type", "PLC"),
        ("Reg. no.", "019786"),
    ]
    assert all(p.error_numbers == [] for p in r.parts)

    llpin = check_line("AAA-1234")
    assert [(p.label, p.value) for p in llpin.parts] == [
        ("Letters", "AAA"),
        ("Number", "1234"),
    ]


def test_errors_are_numbered_on_the_parts_they_are_about():
    r = check_line("L17110XX1973PTCO19786")
    parts = {p.label: p.error_numbers for p in r.parts}
    assert "'XX'" in r.errors[parts["State"][0] - 1]
    assert "Registration number" in r.errors[parts["Reg. no."][0] - 1]
    # The listed-but-private error points at both the listing and the type.
    combined = parts["Listing"][0]
    assert parts["Type"] == [combined]
    assert "private company type" in r.errors[combined - 1]
    assert parts["Industry"] == [] and parts["Year"] == []


def test_wrong_length_sets_kind_only_when_it_looks_like_an_id():
    assert check_line("L17110MH1973PLC01978").kind == "Company"
    assert check_line("AAA-12345").kind == "LLP"
    assert check_line("Reliance Industries").kind == ""


def test_categories():
    assert check_line("AAA-1234").category == "valid"
    assert check_line("AAA-0000").category == "problem"
    assert check_line("F06840").category == "info"


def test_only_the_first_max_lines_are_checked():
    results, unchecked = check_list("\n".join(["AAA-1234"] * (MAX_LINES + 7)))
    assert len(results) == MAX_LINES
    assert unchecked == 7


def render_page(text):
    from main import templates

    results, unchecked = check_list(text)
    return templates.get_template("index.html").render(
        text=text, results=results, unchecked=unchecked, max_lines=MAX_LINES, error=""
    )


def test_page_shows_what_was_entered_only_when_useful():
    html = render_page("cin: l17110mh1973plc019786")
    assert "You entered: <span>cin: l17110mh1973plc019786</span>" in html

    assert "You entered" not in render_page("L17110MH1973PLC019786")

    html = render_page("Reliance Industries")
    assert "You entered: <span>Reliance Industries</span>" in html
    assert "RELIANCEINDUSTRIES" not in html


def test_page_marks_duplicates_and_hides_cleaning_notes():
    html = render_page("AAA-1234\naaa1234")
    assert "Same as row 1" in html
    assert 'class="card duplicate"' in html
    assert "Removed" not in html and "Added the hyphen" not in html
