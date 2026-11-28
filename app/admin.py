"""Área administrativa (endereço definido por ADMIN_PATH)."""

import os
import uuid
from datetime import timedelta
from functools import wraps
from urllib.parse import urlparse

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
from sqlalchemy import func

from .extensions import db
from .models import DEFAULT_SETTINGS, Admin, AuditLog, Message, PageView, Setting, get_settings, now
from .resources import RESOURCES

bp = Blueprint("admin", __name__, url_prefix="/painel")


# ----------------------------------------------------------------- autenticação
@bp.before_app_request
def load_admin():
    uid = session.get("admin_id")
    g.admin = db.session.get(Admin, uid) if uid else None


def login_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if g.admin is None:
            return redirect(url_for("admin.login", next=request.path))
        return view(*a, **kw)

    return wrapped


def audit(action: str, details: str = "") -> None:
    db.session.add(AuditLog(username=g.admin.username if g.admin else None, action=action, details=details[:300]))


@bp.app_context_processor
def inject_nav():
    unread = Message.query.filter_by(read=False, archived=False).count() if g.get("admin") else 0
    return {"resources": RESOURCES, "unread_count": unread}


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.admin:
        return redirect(url_for("admin.dashboard"))
    if request.method == "POST":
        cfg = current_app.config
        user = Admin.query.filter_by(username=request.form.get("username", "").strip()).first()
        t = now()
        if user and user.locked_until and user.locked_until > t:
            flash(f"Acesso bloqueado até {user.locked_until:%H:%M} por excesso de tentativas.", "error")
        elif user and user.check_password(request.form.get("password", "")):
            session.clear()
            session.permanent = True
            session["admin_id"] = user.id
            user.failed_attempts, user.locked_until, user.last_login = 0, None, t
            g.admin = user
            audit("LOGIN")
            db.session.commit()
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith(current_app.config["ADMIN_PATH"] + "/") else url_for("admin.dashboard"))
        else:
            if user:
                user.failed_attempts += 1
                if user.failed_attempts >= cfg["LOGIN_MAX_ATTEMPTS"]:
                    user.locked_until = t + timedelta(minutes=cfg["LOGIN_LOCK_MINUTES"])
                    user.failed_attempts = 0
            db.session.add(AuditLog(username=request.form.get("username", "")[:50], action="LOGIN_FALHOU"))
            db.session.commit()
            flash("Usuário ou senha inválidos.", "error")
    return render_template("admin/login.html")


@bp.route("/sair", methods=["POST"])
@login_required
def logout():
    audit("LOGOUT")
    db.session.commit()
    session.clear()
    return redirect(url_for("admin.login"))


# ----------------------------------------------------------------- dashboard
@bp.route("/")
@login_required
def dashboard():
    t = now()
    days = [(t - timedelta(days=i)).date() for i in range(13, -1, -1)]
    since = t - timedelta(days=14)
    rows = (
        db.session.query(func.date(PageView.created_at), func.count())
        .filter(PageView.created_at >= since)
        .group_by(func.date(PageView.created_at))
        .all()
    )
    per_day = {str(d): n for d, n in rows}
    series = [(d.strftime("%d/%m"), per_day.get(str(d), 0)) for d in days]
    stats = {
        "views_today": per_day.get(str(t.date()), 0),
        "views_7d": PageView.query.filter(PageView.created_at >= t - timedelta(days=7)).count(),
        "views_total": PageView.query.count(),
        "mobile_pct": round(100 * PageView.query.filter_by(device="mobile").count() / max(PageView.query.count(), 1)),
        "messages": Message.query.filter_by(archived=False).count(),
    }
    referrers = (
        db.session.query(PageView.referrer, func.count())
        .filter(PageView.referrer != "")
        .group_by(PageView.referrer)
        .order_by(func.count().desc())
        .limit(5)
        .all()
    )
    counts = {slug: r.model.query.count() for slug, r in RESOURCES.items()}
    return render_template(
        "admin/dashboard.html", stats=stats, series=series, max_views=max([n for _, n in series] + [1]),
        referrers=referrers, counts=counts,
        recent_msgs=Message.query.filter_by(archived=False).order_by(Message.id.desc()).limit(5).all(),
        recent_log=AuditLog.query.order_by(AuditLog.id.desc()).limit(6).all(),
    )


# ----------------------------------------------------------------- CRUD genérico
def _resource(slug):
    return RESOURCES.get(slug) or abort(404)


def _save_upload(file):
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in current_app.config["ALLOWED_IMAGES"]:
        raise ValueError("Formato de imagem não permitido (use png, jpg, webp ou gif).")
    name = uuid.uuid4().hex  # nome aleatório: evita sobrescrita e path traversal
    if os.environ.get("CLOUDINARY_URL"):
        # Em hospedagens com disco temporário (ex.: Render grátis), a imagem vai para a nuvem
        import cloudinary.uploader

        result = cloudinary.uploader.upload(file, public_id=f"portfolio/{name}", resource_type="image")
        return result["secure_url"]
    try:
        file.save(current_app.config["UPLOAD_DIR"] / f"{name}.{ext}")
    except OSError as exc:
        raise ValueError("Envio de arquivos indisponível neste servidor. Use o campo de URL da imagem.") from exc
    return url_for("static", filename=f"uploads/{name}.{ext}")


def _fill(obj, res) -> list[str]:
    errors = []
    for f in res.fields:
        raw = request.form.get(f.name, "")
        if f.type == "bool":
            value = f.name in request.form
        elif f.type == "int":
            try:
                value = int(raw) if raw.strip() else (0 if f.name == "position" else None)
            except ValueError:
                errors.append(f"{f.label}: informe um número.")
                continue
        elif f.type == "image":
            upload = request.files.get(f.name + "_file")
            if upload and upload.filename:
                try:
                    value = _save_upload(upload)
                except ValueError as e:
                    errors.append(str(e))
                    continue
            else:
                value = raw.strip()
        else:
            value = raw.strip()
            if f.type == "url" and value and urlparse(value).scheme not in {"http", "https"}:
                errors.append(f"{f.label}: o link deve começar com http:// ou https://")
                continue
        if f.required and value in ("", None):
            errors.append(f"{f.label} é obrigatório.")
            continue
        setattr(obj, f.name, value)
    return errors


@bp.route("/<slug>/")
@login_required
def crud_list(slug):
    res = _resource(slug)
    items = res.model.query.order_by(res.model.position, res.model.id).all()
    return render_template("admin/crud/list.html", res=res, items=items)


@bp.route("/<slug>/novo", methods=["GET", "POST"])
@bp.route("/<slug>/<int:item_id>", methods=["GET", "POST"])
@login_required
def crud_form(slug, item_id=None):
    res = _resource(slug)
    obj = db.get_or_404(res.model, item_id) if item_id else res.model(visible=True, position=0)
    if request.method == "POST":
        errors = _fill(obj, res)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            if item_id is None:
                db.session.add(obj)
            audit("EDITOU" if item_id else "CRIOU", f"{res.singular}: {getattr(obj, res.columns[0], '')}")
            db.session.commit()
            flash(f"{res.singular.capitalize()} salvo.", "success")
            return redirect(url_for("admin.crud_list", slug=slug))
    return render_template("admin/crud/form.html", res=res, obj=obj, is_new=item_id is None)


@bp.route("/<slug>/<int:item_id>/excluir", methods=["POST"])
@login_required
def crud_delete(slug, item_id):
    res = _resource(slug)
    obj = db.get_or_404(res.model, item_id)
    audit("EXCLUIU", f"{res.singular}: {getattr(obj, res.columns[0], '')}")
    db.session.delete(obj)
    db.session.commit()
    flash(f"{res.singular.capitalize()} excluído.", "success")
    return redirect(url_for("admin.crud_list", slug=slug))


@bp.route("/<slug>/<int:item_id>/visibilidade", methods=["POST"])
@login_required
def crud_toggle(slug, item_id):
    res = _resource(slug)
    obj = db.get_or_404(res.model, item_id)
    obj.visible = not obj.visible
    db.session.commit()
    return redirect(url_for("admin.crud_list", slug=slug))


# ----------------------------------------------------------------- mensagens
@bp.route("/mensagens/")
@login_required
def messages():
    arquivadas = request.args.get("arquivadas") == "1"
    items = Message.query.filter_by(archived=arquivadas).order_by(Message.id.desc()).all()
    return render_template("admin/messages.html", items=items, arquivadas=arquivadas)


@bp.route("/mensagens/<int:msg_id>")
@login_required
def message(msg_id):
    msg = db.get_or_404(Message, msg_id)
    if not msg.read:
        msg.read = True
        db.session.commit()
    return render_template("admin/message.html", msg=msg)


@bp.route("/mensagens/<int:msg_id>/<acao>", methods=["POST"])
@login_required
def message_action(msg_id, acao):
    msg = db.get_or_404(Message, msg_id)
    if acao == "arquivar":
        msg.archived = not msg.archived
    elif acao == "nao-lida":
        msg.read = False
    elif acao == "excluir":
        db.session.delete(msg)
    else:
        abort(400)
    db.session.commit()
    return redirect(url_for("admin.messages"))


# ----------------------------------------------------------------- configurações
SETTINGS_LABELS = {
    "site_title": ("Título da aba do navegador", "text"),
    "hero_kicker": ("Linha superior do destaque", "text"),
    "hero_title": ("Título principal", "text"),
    "hero_subtitle": ("Subtítulo", "textarea"),
    "about": ("Sobre mim", "textarea"),
    "location": ("Localização", "text"),
    "availability": ("Status de disponibilidade", "text"),
    "linkedin_url": ("LinkedIn", "url"),
    "github_url": ("GitHub", "url"),
    "certificates_url": ("Galeria de certificados", "url"),
    "contact_email": ("E-mail público (opcional)", "text"),
    "whatsapp": ("WhatsApp com DDD, só números (opcional)", "text"),
}


@bp.route("/configuracoes", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        for key in DEFAULT_SETTINGS:
            row = db.session.get(Setting, key) or Setting(key=key)
            row.value = request.form.get(key, "").strip()
            db.session.add(row)
        audit("CONFIGURACOES")
        db.session.commit()
        flash("Configurações salvas.", "success")
        return redirect(url_for("admin.settings"))
    return render_template("admin/settings.html", s=get_settings(), labels=SETTINGS_LABELS)


@bp.route("/seguranca", methods=["GET", "POST"])
@login_required
def security():
    if request.method == "POST":
        atual, nova, conf = (request.form.get(k, "") for k in ("atual", "nova", "confirmar"))
        if not g.admin.check_password(atual):
            flash("Senha atual incorreta.", "error")
        elif len(nova) < 10 or nova.isalpha() or nova.isdigit():
            flash("A nova senha precisa de 10+ caracteres, com letras e números.", "error")
        elif nova != conf:
            flash("As senhas não conferem.", "error")
        else:
            g.admin.set_password(nova)
            audit("SENHA_ALTERADA")
            db.session.commit()
            flash("Senha alterada.", "success")
        return redirect(url_for("admin.security"))
    log = AuditLog.query.order_by(AuditLog.id.desc()).limit(50).all()
    return render_template("admin/security.html", log=log)
