from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from validator import MAX_LINES, check_list

HERE = Path(__file__).parent

# A mix of valid IDs and the mistakes the checker catches.
EXAMPLES = """\
L17110MH1973PLC019786
AAA-1234
L85195TG1984PLC004507
cin: u74999dl2010opc123456
L17110MH1973PLCO19786
L72200KA2015PTC081234
aab1234
F06840
Reliance Industries
L17110MH1973PLC019786"""

app = FastAPI()
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")


def render(request: Request, text: str = "", results=None, unchecked=0, error=""):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "text": text,
            "results": results,
            "unchecked": unchecked,
            "max_lines": MAX_LINES,
            "error": error,
        },
    )


@app.get("/")
def show_form(request: Request):
    return render(request)


@app.post("/")
def check(request: Request, text: str = Form(""), example: str = Form("")):
    if example:
        text = EXAMPLES
    results, unchecked = check_list(text)
    if not results:
        return render(request, text, error="Paste at least one CIN or LLPIN.")
    return render(request, text, results, unchecked)
