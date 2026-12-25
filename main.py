from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from validator import MAX_LINES, check_list

HERE = Path(__file__).parent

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
def check(request: Request, text: str = Form("")):
    results, unchecked = check_list(text)
    if not results:
        return render(request, text, error="Paste at least one CIN or LLPIN.")
    return render(request, text, results, unchecked)
