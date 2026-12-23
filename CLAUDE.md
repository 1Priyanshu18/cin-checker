# CIN / LLPIN Checker

Take-home project for an internship at FileSure. Users paste CINs and LLPINs, one per line, and see whether each is valid, what is wrong if not, and the details it contains.
After each step give a 1-3 line plain summary, no over-explaining. Propose changes and let me choose before changing decisions.

## Stack
- Python, FastAPI, Jinja2 templates
- Plain HTML and CSS, rendered on the server. No JavaScript frameworks or Node tools.
- pytest

## Structure
- `validator.py` - all CIN and LLPIN rules, no web code
- `main.py` - routes
- `templates/`, `static/` - the page
- `tests/` - validator tests

## Guidelines
- Keep the code simple and readable. I need to be able to explain all of it.
- Don't add features or libraries I didn't ask for.
- Error messages should be in plain English and say exactly what is wrong.
- This is only a format check. Never say or imply that a company exists or is active.
- If you're unsure about a rule, ask me instead of guessing.
- Run the tests after changing the validator.

## Code style
- Smallest code that works. No features "for later", no defensive layers nobody needs.
- Comments only for a non-obvious *why*. No section banners, no narrating comments, no emoji.
- Docstrings only where a function's behaviour isn't obvious from its name; one line is enough.
- Specific names.
- README in plain first-person-project voice, no template sections or marketing tone.

## Commands
```
uv sync                                # create/update .venv from uv.lock
uv run ruff check .                    # lint
uv run ruff format .                   # format
```