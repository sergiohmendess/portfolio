"""Comandos: `flask create-admin USUARIO` e `flask seed` (conteúdo inicial do currículo)."""

import os

import click

from .extensions import db
from .models import Admin, Certification, Experience, Project, Service, Setting

SERVICES = [
    ("◆", "Soluções com IA", "Automação e inteligência aplicada ao dia a dia da empresa, sem complicação.",
     "Automação de planilhas e relatórios\nModelos de previsão de demanda e vendas\nAssistentes e chatbots com IA\nClassificação e extração de dados de documentos"),
    ("▲", "Consultoria para pequenos negócios", "Diagnóstico orientado por dados, com a experiência de quem já geriu um negócio no varejo.",
     "Análise de margem e precificação\nControle de estoque baseado em demanda\nIndicadores e metas (KPIs)\nPadronização de processos"),
    ("◉", "Dashboards & BI", "Painéis claros e bonitos, que mostram o que importa em um olhar.",
     "Dashboards em Power BI\nModelagem de dados (Star Schema)\nIntegração de planilhas e bancos\nRelatórios gerenciais automáticos"),
    ("✦", "Rebranding com IA", "Identidade visual e posicionamento de produtos com apoio de IA e base em dados de mercado.",
     "Pesquisa e análise de concorrência\nIdentidade visual e materiais digitais\nTestes de conceito com IA generativa\nLayout de interfaces (UX/UI)"),
]

PROJECTS = [
    ("Eleições 2024 · Data Warehouse", "Data Engineering", "Pipeline ETL dos dados abertos do TSE com Data Warehouse em Star Schema no PostgreSQL, checagens de qualidade, API REST e dashboard em Power BI.",
     "463 mil registros", "Python, SQL, PostgreSQL, Flask, Power BI, Docker", "https://github.com/sergiohmendess/projeto-eleicoes-2024-dw", "", True),
    ("Oráculo BTC", "Machine Learning", "Aplicação full-stack que estima a probabilidade de alta ou queda do Bitcoin em 15 minutos com dados ao vivo e modelo validado em walk-forward.",
     "Dados ao vivo", "FastAPI, scikit-learn, React, Vite", "https://github.com/sergiohmendess/oraculo-btc", "https://oraculo-btc.vercel.app", True),
    ("Sistema de Agendamento", "Desenvolvimento Web", "Agendamento online para studio de beleza com disponibilidade em tempo real, confirmação por e-mail e painel administrativo.",
     "24 testes automatizados", "Flask, SQLAlchemy, Bootstrap, pytest", "https://github.com/sergiohmendess/SistemaAgendamento", "", True),
    ("DataAdminPro", "Segurança · Desktop", "Painel administrativo desktop com hash PBKDF2, bloqueio contra força bruta, papéis de acesso e trilha de auditoria.",
     "PBKDF2 · auditoria", "Java 21, Swing, JDBC, JUnit 5", "https://github.com/sergiohmendess/LoginSystem", "", True),
    ("Modelo preditivo de criptomoedas", "Ciência de Dados", "Revisão metodológica de modelo preditivo: correção de vazamento de dados, validação temporal e backtest com custos.",
     "", "Python, scikit-learn, pandas", "https://github.com/sergiohmendess/predictivemodel_cryptos", "", False),
    ("Dashboard de emissoras de TV", "Business Intelligence", "Faturamento, audiência e valor de mercado das emissoras brasileiras em Power BI e versão web interativa.",
     "", "Power BI, Chart.js, Python", "https://github.com/sergiohmendess/dashboard-emissoras-tv-br", "", False),
    ("ETL-System", "Data Engineering", "ETL em Node.js orientado a schema, em streaming, com validação e relatório de registros rejeitados.",
     "", "Node.js, JavaScript", "https://github.com/sergiohmendess/ETL-System", "", False),
]

EXPERIENCES = [
    ("Sócio-Gerente / Gestor Operacional", "Comércio e Varejo Local", "2023 – 2024",
     "Gestão de estoque baseada em demanda, análise de margem e precificação, padronização de processos e qualidade no atendimento."),
    ("Designer Gráfico e Digital", "Autônomo (remoto)", "2020 – 2023",
     "Identidades visuais, layouts de interface e materiais digitais. Base de UX/UI aplicada hoje em dashboards de BI."),
    ("Assistente de Vendas Jr.", "HM Seguros", "2017",
     "Atendimento ao público, intermediação entre seguradoras e segurados e organização de documentação."),
]

CERTS = [
    ("Databricks Fundamentals", "Databricks Academy", 2026),
    ("Azure AI-900: Fundamentos de IA", "Microsoft / Fundação Bradesco", 2026),
    ("Information Technology Fundamentals", "IBM SkillsBuild", 2026),
    ("Jornada Python", "Hashtag Treinamentos", 2026),
    ("Imersão Cloud na Prática (AWS, Azure, GCP, OCI)", "The Cloud Bootcamp", 2025),
    ("Intensivão de Power BI", "Hashtag Treinamentos", 2025),
    ("IA Aplicada a Dados", "DIO com Heineken", 2025),
]

SETTINGS = {
    "about": "Sou Cientista de Dados formado pela Unilasalle, onde ingressei com bolsa de 85% por mérito no ENEM. "
             "Antes da tecnologia, geri a operação de um negócio no varejo e trabalhei como designer — por isso uno "
             "análise de dados, visão de negócio e comunicação visual. Meu foco é prático: entender o problema, "
             "construir a solução e entregar algo que gere resultado.",
    "linkedin_url": "https://www.linkedin.com/in/sergio-mendes-21a80728a/",
    "certificates_url": "https://drive.google.com/drive/folders/15fnddkzmTV89Rj93DsWbR7CKKkZC_yg0?usp=sharing",
}


def seed_content() -> None:
    if Service.query.count() or Project.query.count():
        return
    for i, (icon, title, desc, bullets) in enumerate(SERVICES):
        db.session.add(Service(icon=icon, title=title, description=desc, bullets=bullets, position=i))
    for i, (title, cat, summary, hl, stack, repo, demo, feat) in enumerate(PROJECTS):
        db.session.add(Project(title=title, category=cat, summary=summary, highlight=hl, stack=stack,
                               repo_url=repo, demo_url=demo, featured=feat, position=i))
    for i, (role, company, period, desc) in enumerate(EXPERIENCES):
        db.session.add(Experience(role=role, company=company, period=period, description=desc, position=i))
    for i, (name, issuer, year) in enumerate(CERTS):
        db.session.add(Certification(name=name, issuer=issuer, year=year, position=i))
    for k, v in SETTINGS.items():
        db.session.merge(Setting(key=k, value=v))
    db.session.commit()


def bootstrap_admin_from_env() -> None:
    """Cria o primeiro admin a partir de ADMIN_USERNAME/ADMIN_PASSWORD (útil em hospedagens sem terminal).

    Só age se ainda não existir nenhum administrador; depois disso a senha é trocada pelo painel.
    """
    username, password = os.environ.get("ADMIN_USERNAME"), os.environ.get("ADMIN_PASSWORD")
    if not username or not password or Admin.query.count():
        return
    if len(password) < 10:
        raise RuntimeError("ADMIN_PASSWORD precisa ter pelo menos 10 caracteres.")
    user = Admin(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()


def register(app) -> None:
    @app.cli.command("seed")
    def seed():
        """Carrega o conteúdo inicial (só se o banco estiver vazio)."""
        seed_content()
        click.echo("Conteúdo inicial carregado.")

    @app.cli.command("create-admin")
    @click.argument("username")
    @click.password_option()
    def create_admin(username, password):
        """Cria ou redefine o usuário administrador."""
        if len(password) < 10:
            raise click.ClickException("Use uma senha com pelo menos 10 caracteres.")
        user = Admin.query.filter_by(username=username).first() or Admin(username=username)
        user.set_password(password)
        user.failed_attempts, user.locked_until = 0, None
        db.session.add(user)
        db.session.commit()
        click.echo(f"Administrador '{username}' pronto. Acesse /painel")
