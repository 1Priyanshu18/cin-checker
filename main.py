from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from validator import check_list

HERE = Path(__file__).parent

app = FastAPI()
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
templates = Jinja2Templates(directory=HERE / "templates")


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
