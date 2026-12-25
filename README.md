# CIN / LLPIN Checker

I built this page as a take-home project for FileSure. You paste a list of CINs (company numbers) and LLPINs (LLP numbers), one per line. For each one it tells you whether it's written correctly, what's wrong if it isn't, and what the number says about the company. It's meant for CAs, lawyers and business owners who handle these numbers every day.

Live: https://cin-checker-nine.vercel.app

## Running it

I use [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run uvicorn main:app --reload    # open http://127.0.0.1:8000
uv run pytest
```

`validator.py` holds all the rules, `main.py` the routes, and `templates/` and `static/` the page.

## How a CIN is read

A CIN has 21 characters, for example `L17110MH1973PLC019786`:

| Positions | Example | Meaning |
|---|---|---|
| 1 | `L` | `L` listed, `U` unlisted |
| 2-6 | `17110` | Industry code, 5 digits. Unknown codes are accepted, because real CINs use codes like `99999`. |
| 7-8 | `MH` | State or UT code |
| 9-12 | `1973` | Year of incorporation, from 1850 to this year |
| 13-15 | `PLC` | Company type, such as `PLC` public, `PTC` private, `OPC` one person, `GOI` central government, `NPL` Section 8 |
| 16-21 | `019786` | Registration number, anything except `000000` |

Some states have two codes, and I accept both: `TG`/`TS` for Telangana, `OR`/`OD` for Odisha and `UR`/`UT` for Uttarakhand. `PN` (Pune) and `TZ` (Coimbatore) are regional registrar codes for Maharashtra and Tamil Nadu.

## How an LLPIN is read

An LLPIN is 3 letters, a hyphen and 4 digits, like `AAA-1234`. The number part can't be `0000`. An LLPIN carries no state or year, so the page says that instead of leaving the fields blank. LLPs can't be listed, so they always show as unlisted.

An `F` followed by 5 digits, like `F06840`, is a foreign company number (FCRN). The page says so rather than just calling it invalid.

## Rules that aren't obvious

- **CINs get reissued.** When a company moves state, gets listed or delisted, or changes type, it gets a new CIN that keeps the original year. So `TG` with 1984 is fine, even though Telangana only formed in 2014. I never reject a state code because of the year.
- **An OPC from before 2014 must have been converted.** One person companies only exist since the Companies Act 2013 took effect. An OPC CIN with an earlier year is still valid, but the page adds a note that it must be an older company that converted.
- **A listed private company is invalid.** Private companies can't list their shares, so `L` with `PTC`, `OPC`, `FTC`, `GAT` or `ULT` is an error.

## What it cleans up, and what it doesn't

It accepts spaces, lowercase letters, en and em dashes, an LLPIN without its hyphen, a leading `CIN:` or `LLPIN:` label, and trailing commas, semicolons or full stops. It also strips invisible characters that come along when text is copied from Excel, PDFs or web pages, such as zero-width spaces and byte-order marks. When it cleaned something, the page shows what you typed next to what it read.

It never changes an actual character. If you type the letter O where a digit belongs, the line is marked invalid and the page suggests the fix, for example "did you mean 0?". It only suggests a fix when most of that part is right, and only if the fixed number would pass every check.

## What a format check can't prove

There's no checksum in a CIN or LLPIN, so a made-up number in the right format passes. This page can't tell you whether the company exists, whether it's active, or whether a CIN has since been replaced by a newer one. Only the MCA registry can.

## AI chats

I built this with Claude Code in VS Code. Claude Code has no share link, so the full, unedited session is exported with /export here: [ai-chats/claude-code-session.md](ai-chats/claude-code-session.md)
