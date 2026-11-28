from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    failed_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime)
    last_login = db.Column(db.DateTime)

    def set_password(self, pwd: str) -> None:
        self.password_hash = generate_password_hash(pwd)

    def check_password(self, pwd: str) -> bool:
        return check_password_hash(self.password_hash, pwd)


class Setting(db.Model):
    """Textos e links editáveis do site (chave → valor)."""

    key = db.Column(db.String(60), primary_key=True)
    value = db.Column(db.Text, default="")


class Ordered:
    position = db.Column(db.Integer, default=0, nullable=False)
    visible = db.Column(db.Boolean, default=True, nullable=False)


class Service(Ordered, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    icon = db.Column(db.String(10), default="◆")
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    bullets = db.Column(db.Text, default="")  # um item por linha

    @property
    def bullet_list(self):
        return [b.strip() for b in (self.bullets or "").splitlines() if b.strip()]


class Project(Ordered, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(60), default="")
    summary = db.Column(db.Text, nullable=False)
    stack = db.Column(db.String(200), default="")  # separado por vírgula
    highlight = db.Column(db.String(120), default="")  # métrica de destaque, ex.: "463 mil registros"
    repo_url = db.Column(db.String(300), default="")
    demo_url = db.Column(db.String(300), default="")
    image = db.Column(db.String(300), default="")
    featured = db.Column(db.Boolean, default=False, nullable=False)

    @property
    def stack_list(self):
        return [s.strip() for s in (self.stack or "").split(",") if s.strip()]


class Certification(Ordered, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    issuer = db.Column(db.String(120), nullable=False)
    year = db.Column(db.Integer)
    url = db.Column(db.String(300), default="")


class Experience(Ordered, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(120), nullable=False)
    company = db.Column(db.String(120), nullable=False)
    period = db.Column(db.String(60), default="")
    description = db.Column(db.Text, default="")


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    subject = db.Column(db.String(160), default="")
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    read = db.Column(db.Boolean, default=False, nullable=False)
    archived = db.Column(db.Boolean, default=False, nullable=False)


class PageView(db.Model):
    """Analytics próprio e anônimo: sem cookies de rastreamento nem IP salvo."""

    id = db.Column(db.Integer, primary_key=True)
    path = db.Column(db.String(200), nullable=False)
    referrer = db.Column(db.String(200), default="")
    device = db.Column(db.String(20), default="desktop")
    created_at = db.Column(db.DateTime, default=now, nullable=False, index=True)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    username = db.Column(db.String(50))
    action = db.Column(db.String(60), nullable=False)
    details = db.Column(db.String(300), default="")


# Textos padrão editáveis no painel → Configurações
DEFAULT_SETTINGS = {
    "site_title": "Sérgio Mendes · Data Science & IA",
    "hero_kicker": "DATA SCIENCE · ANALYTICS · IA APLICADA",
    "hero_title": "Transformo dados em decisões de negócio.",
    "hero_subtitle": "Cientista de Dados com experiência em gestão e design. Construo pipelines, modelos e dashboards que geram resultado.",
    "about": "",
    "location": "Niterói · RJ · Brasil",
    "availability": "Disponível para novos projetos",
    "linkedin_url": "",
    "github_url": "https://github.com/sergiohmendess",
    "certificates_url": "",
    "contact_email": "",
    "whatsapp": "",
}


def get_settings() -> dict:
    stored = {s.key: s.value for s in Setting.query.all()}
    return {k: stored.get(k, v) for k, v in DEFAULT_SETTINGS.items()}
