import io
from datetime import timedelta

import pytest

from app import create_app
from app.cli import seed_content
from app.config import TestConfig
from app.extensions import db
from app.models import Admin, AuditLog, Message, PageView, Project, now


@pytest.fixture()
def app(tmp_path):
    class Cfg(TestConfig):
        UPLOAD_DIR = tmp_path

    app = create_app(Cfg)
    with app.app_context():
        seed_content()
        admin = Admin(username="sergio")
        admin.set_password("SenhaForte123")
        db.session.add(admin)
        db.session.commit()
        yield app


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, pwd="SenhaForte123"):
    return client.post("/painel/login", data={"username": "sergio", "password": pwd})


# ------------------------------------------------------------------ site público
def test_landing_mostra_conteudo_do_banco(client):
    html = client.get("/").get_data(as_text=True)
    assert "SÉRGIO MENDES" in html
    assert "Eleições 2024" in html and "Consultoria para pequenos negócios" in html
    assert "Databricks Fundamentals" in html


def test_itens_ocultos_nao_aparecem(client, app):
    p = Project.query.filter_by(title="Oráculo BTC").one()
    p.visible = False
    db.session.commit()
    assert "Oráculo BTC" not in client.get("/").get_data(as_text=True)


def test_visita_e_registrada_mas_robos_nao(client):
    client.get("/")
    client.get("/", headers={"User-Agent": "Googlebot/2.1"})
    assert PageView.query.count() == 1


def test_contato_salva_mensagem(client):
    r = client.post("/contato", data={"name": "Ana", "email": "ana@ex.com", "subject": "Dashboard", "body": "Quero um dashboard para minha loja."})
    assert r.status_code == 302
    assert Message.query.one().name == "Ana"


@pytest.mark.parametrize("data", [
    {"name": "", "email": "a@b.com", "body": "mensagem longa"},
    {"name": "Ana", "email": "invalido", "body": "mensagem longa"},
    {"name": "Ana", "email": "a@b.com", "body": "curta"},
])
def test_contato_valida_campos(client, data):
    client.post("/contato", data=data)
    assert Message.query.count() == 0


def test_contato_ignora_robo_no_honeypot(client):
    client.post("/contato", data={"name": "Bot", "email": "b@b.com", "body": "spam spam spam", "website": "http://spam"})
    assert Message.query.count() == 0


def test_contato_limita_envios_em_sequencia(client):
    for _ in range(5):
        client.post("/contato", data={"name": "Ana", "email": "a@b.com", "body": "mensagem de teste"})
    assert Message.query.count() == 3


def test_pagina_404(client):
    assert client.get("/nao-existe").status_code == 404


def test_cabecalhos_de_seguranca(client):
    r = client.get("/")
    assert r.headers["X-Frame-Options"] == "DENY"


# ------------------------------------------------------------------ painel
def test_painel_exige_login(client):
    r = client.get("/painel/")
    assert r.status_code == 302 and "/painel/login" in r.location


def test_login_e_dashboard(client):
    assert login(client).status_code == 302
    html = client.get("/painel/").get_data(as_text=True)
    assert "Visitas hoje" in html and "Projetos" in html


def test_login_errado_e_bloqueio(client, app):
    for _ in range(app.config["LOGIN_MAX_ATTEMPTS"]):
        login(client, "errada")
    assert Admin.query.one().locked_until > now()
    # Nem a senha certa entra durante o bloqueio
    login(client)
    assert client.get("/painel/").status_code == 302
    assert AuditLog.query.filter_by(action="LOGIN_FALHOU").count() == app.config["LOGIN_MAX_ATTEMPTS"]


def test_bloqueio_expira(client, app):
    admin = Admin.query.one()
    admin.locked_until = now() - timedelta(minutes=1)
    db.session.commit()
    login(client)
    assert client.get("/painel/").status_code == 200


def test_redirect_apos_login_so_para_o_painel(client):
    r = client.post("/painel/login?next=https://evil.com", data={"username": "sergio", "password": "SenhaForte123"})
    assert "evil.com" not in r.location


def test_crud_criar_editar_excluir_projeto(client):
    login(client)
    client.post("/painel/projetos/novo", data={"title": "Novo Projeto", "summary": "Resumo do projeto", "visible": "on", "position": "9"})
    p = Project.query.filter_by(title="Novo Projeto").one()
    assert p.visible and p.position == 9 and not p.featured

    client.post(f"/painel/projetos/{p.id}", data={"title": "Projeto Editado", "summary": "Outro resumo", "featured": "on"})
    db.session.refresh(p)
    assert p.title == "Projeto Editado" and p.featured and not p.visible

    client.post(f"/painel/projetos/{p.id}/excluir")
    assert db.session.get(Project, p.id) is None
    assert AuditLog.query.filter_by(action="EXCLUIU").count() == 1


def test_crud_valida_obrigatorios_e_links(client):
    login(client)
    n = Project.query.count()
    client.post("/painel/projetos/novo", data={"title": "", "summary": "x"})
    client.post("/painel/projetos/novo", data={"title": "X", "summary": "y", "repo_url": "javascript:alert(1)"})
    assert Project.query.count() == n


def test_upload_de_imagem(client, app):
    login(client)
    data = {"title": "Com imagem", "summary": "teste", "image_file": (io.BytesIO(b"\x89PNG fake"), "foto.png")}
    client.post("/painel/projetos/novo", data=data, content_type="multipart/form-data")
    p = Project.query.filter_by(title="Com imagem").one()
    assert p.image.startswith("/static/uploads/") and p.image.endswith(".png")


def test_upload_rejeita_arquivo_perigoso(client):
    login(client)
    data = {"title": "Malicioso", "summary": "teste", "image_file": (io.BytesIO(b"<?php"), "shell.php")}
    client.post("/painel/projetos/novo", data=data, content_type="multipart/form-data")
    assert Project.query.filter_by(title="Malicioso").count() == 0


def test_recurso_inexistente(client):
    login(client)
    assert client.get("/painel/nada/").status_code == 404


def test_mensagens_lidas_arquivadas(client):
    client.post("/contato", data={"name": "Ana", "email": "a@b.com", "body": "mensagem de teste"})
    login(client)
    msg = Message.query.one()
    assert "Ana" in client.get("/painel/mensagens/").get_data(as_text=True)
    client.get(f"/painel/mensagens/{msg.id}")
    assert db.session.get(Message, msg.id).read
    client.post(f"/painel/mensagens/{msg.id}/arquivar")
    assert db.session.get(Message, msg.id).archived


def test_configuracoes_alteram_o_site(client):
    login(client)
    client.post("/painel/configuracoes", data={"hero_title": "Novo título do site", "whatsapp": "5521999999999"})
    html = client.get("/").get_data(as_text=True)
    assert "Novo título do site" in html and "wa.me/5521999999999" in html


def test_troca_de_senha(client):
    login(client)
    client.post("/painel/seguranca", data={"atual": "SenhaForte123", "nova": "curta", "confirmar": "curta"})
    assert Admin.query.one().check_password("SenhaForte123")
    client.post("/painel/seguranca", data={"atual": "SenhaForte123", "nova": "NovaSenha2026", "confirmar": "NovaSenha2026"})
    assert Admin.query.one().check_password("NovaSenha2026")


def test_logout_exige_post(client):
    login(client)
    client.get("/painel/sair", follow_redirects=True)  # GET não desloga (evita logout por link malicioso)
    assert client.get("/painel/").status_code == 200
    client.post("/painel/sair")
    assert client.get("/painel/").status_code == 302


def test_saude_nao_conta_visita(client):
    assert client.get("/saude").get_json() == {"status": "ok"}
    assert PageView.query.count() == 0


def test_upload_vai_para_cloudinary_quando_configurado(client, monkeypatch):
    import sys
    import types

    enviados = []
    fake = types.SimpleNamespace(upload=lambda f, **kw: enviados.append(kw) or {"secure_url": "https://res.cloudinary.com/x/img.png"})
    monkeypatch.setitem(sys.modules, "cloudinary", types.SimpleNamespace(uploader=fake))
    monkeypatch.setitem(sys.modules, "cloudinary.uploader", fake)
    monkeypatch.setenv("CLOUDINARY_URL", "cloudinary://k:s@nuvem")
    login(client)
    data = {"title": "Na nuvem", "summary": "teste", "image_file": (io.BytesIO(b"\x89PNG"), "a.png")}
    client.post("/painel/projetos/novo", data=data, content_type="multipart/form-data")
    assert Project.query.filter_by(title="Na nuvem").one().image == "https://res.cloudinary.com/x/img.png"
    assert enviados[0]["public_id"].startswith("portfolio/")
