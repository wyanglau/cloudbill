"""Webapp pages (server-rendered shells; data loads via the JSON API)."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

WEB_DIR = Path(__file__).resolve().parent
STATIC_DIR = WEB_DIR / "static"

templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))
router = APIRouter(include_in_schema=False)

# nav id -> (path, template, page title) — the app pages shown in the sidebar
PAGES: dict[str, tuple[str, str, str]] = {
    "dashboard": ("/dashboard", "dashboard.html", "Dashboard"),
    "anomalies": ("/anomalies", "anomalies.html", "Anomalies"),
    "chat": ("/chat-ui", "chat.html", "Ask CloudBill"),
    "digest": ("/digest-ui", "digest.html", "Weekly digest"),
    "providers": ("/providers", "providers.html", "Providers"),
}


def _render(request: Request, page: str) -> HTMLResponse:
    _, template, title = PAGES[page]
    return templates.TemplateResponse(
        request, template, {"active_page": page, "page_title": title, "pages": PAGES}
    )


@router.get("/", response_class=HTMLResponse)
def landing(request: Request) -> HTMLResponse:
    """Product home page (marketing shell, no sidebar)."""
    return templates.TemplateResponse(
        request, "landing.html", {"page_title": "CloudBill", "pages": PAGES}
    )


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    return _render(request, "dashboard")


@router.get("/anomalies", response_class=HTMLResponse)
def anomalies_page(request: Request) -> HTMLResponse:
    return _render(request, "anomalies")


# /chat is the JSON API (deliverable contract), so the page lives at /chat-ui
@router.get("/chat-ui", response_class=HTMLResponse)
def chat_page(request: Request) -> HTMLResponse:
    return _render(request, "chat")


@router.get("/digest-ui", response_class=HTMLResponse)
def digest_page(request: Request) -> HTMLResponse:
    return _render(request, "digest")


@router.get("/providers", response_class=HTMLResponse)
def providers_page(request: Request) -> HTMLResponse:
    return _render(request, "providers")
