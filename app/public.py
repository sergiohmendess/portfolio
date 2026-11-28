import re
from datetime import datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from .extensions import db
from .models import Certification, Experience, Message, PageView, Project, Service, get_settings, now

bp = Blueprint("public", __name__)

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
BOTS = re.compile(r"bot|crawl|spider|slurp|preview|monitor", re.I)


def _track() -> None:
    ua = request.headers.get("User-Agent", "")
    if BOTS.search(ua):
        return
    ref = (request.referrer or "")[:200]
    if request.host in ref:
        ref = ""
    device = "mobile" if re.search(r"Mobile|Android|iPhone", ua) else "desktop"
    db.session.add(PageView(path=request.path, referrer=ref, device=device))
    db.session.commit()


def _visible(model):
    return model.query.filter_by(visible=True).order_by(model.position, model.id).all()


@bp.route("/")
def index():
    _track()
    projects = _visible(Project)
    return render_template(
        "public/index.html",
        s=get_settings(),
        services=_visible(Service),
        featured=[p for p in projects if p.featured],
        others=[p for p in projects if not p.featured],
        certifications=_visible(Certification),
        experiences=_visible(Experience),
        year=datetime.now().year,
    )


@bp.route("/saude")
def health():
    """Usado por monitores (ex.: UptimeRobot) para manter o site acordado. Não conta como visita."""
    db.session.execute(db.text("SELECT 1"))
    return {"status": "ok"}


@bp.route("/contato", methods=["POST"])
def contact():
    f = request.form
    # Honeypot: campo invisível que só robôs preenchem
    if f.get("website"):
        return redirect(url_for("public.index", _anchor="contato"))

    # Limite simples: 3 mensagens a cada 10 minutos por sessão
    recent = [t for t in session.get("sent", []) if datetime.fromisoformat(t) > datetime.now() - timedelta(minutes=10)]
    if len(recent) >= 3:
        flash("Muitas mensagens em sequência. Tente novamente em alguns minutos.", "error")
        return redirect(url_for("public.index", _anchor="contato"))

    name, email = f.get("name", "").strip(), f.get("email", "").strip()
    subject, body = f.get("subject", "").strip(), f.get("body", "").strip()
    if not name or not EMAIL.match(email) or len(body) < 10:
        flash("Preencha nome, um e-mail válido e uma mensagem com pelo menos 10 caracteres.", "error")
        return redirect(url_for("public.index", _anchor="contato"))

    db.session.add(Message(name=name[:120], email=email[:160], subject=subject[:160], body=body[:5000], created_at=now()))
    db.session.commit()
    session["sent"] = [*recent, datetime.now().isoformat()]
    flash("Mensagem enviada! Retorno em breve.", "success")
    return redirect(url_for("public.index", _anchor="contato"))
