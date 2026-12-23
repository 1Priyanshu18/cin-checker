from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.templating import Jinja2Templates

from validator import check_list

app = FastAPI()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/")
def show_form(request: Request):
    return templates.TemplateResponse(
        request, "index.html", {"text": "", "results": None}
    )


@app.post("/")
def check(request: Request, text: str = Form("")):
    return templates.TemplateResponse(
        request, "index.html", {"text": text, "results": check_list(text)}
    )
