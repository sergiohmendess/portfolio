# >_ Portfólio · Sérgio Mendes

Landing page profissional que funciona como portfólio, com **painel administrativo no estilo cPanel**: todo o conteúdo do site é editado pelo navegador, sem mexer em código.

![Python](https://img.shields.io/badge/Python-0D0D0D?style=for-the-badge&logo=python&logoColor=00FF41)
![Flask](https://img.shields.io/badge/Flask-0D0D0D?style=for-the-badge&logo=flask&logoColor=00FF41)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-0D0D0D?style=for-the-badge&logo=sqlalchemy&logoColor=00FF41)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-0D0D0D?style=for-the-badge&logo=postgresql&logoColor=00FF41)

## Site público

Visual Matrix em verde e preto, igual ao do perfil do GitHub: chuva de código animada, título com efeito *glitch*, digitação e seções que surgem ao rolar a página.

| Seção | Conteúdo |
|---|---|
| Hero | Nome, proposta de valor e chamadas para projetos e orçamento |
| Números | Contadores animados |
| Sobre | Apresentação em formato de terminal (`$ whoami`) |
| Serviços | Soluções com IA, consultoria para pequenos negócios, BI e rebranding |
| Projetos | Cards em destaque e lista dos demais |
| Trajetória | Linha do tempo profissional e certificações |
| Contato | Formulário com validação e proteção contra spam |

## Painel administrativo (`/painel`)

| Módulo | O que faz |
|---|---|
| **Dashboard** | Visitas de hoje, dos últimos 7 dias e totais, % de acessos mobile, gráfico de 14 dias, origem das visitas, mensagens e atividade recentes |
| **Projetos · Serviços · Experiências · Certificações** | Criar, editar, ocultar, ordenar e excluir, com upload de imagens |
| **Mensagens** | Caixa de entrada do formulário de contato: lidas e não lidas, arquivar e responder por e-mail |
| **Configurações** | Todos os textos do site, links e canais de contato |
| **Segurança** | Troca de senha e registro de auditoria |

O CRUD é **genérico** ([`app/resources.py`](app/resources.py)): para criar uma nova seção editável, basta descrever os campos, e o formulário, a listagem e a validação são gerados automaticamente.

## Segurança

- Senhas com hash (Werkzeug/PBKDF2) e **bloqueio após 5 tentativas** de login por 15 minutos
- Proteção **CSRF** em todos os formulários; logout só via POST
- Upload restrito a imagens, com nome aleatório (sem *path traversal*) e limite de 4 MB
- Links aceitam só `http(s)` (bloqueia `javascript:`); redirecionamento pós-login só para o painel
- Formulário de contato com *honeypot* contra robôs e limite de envios por sessão
- Cabeçalhos `X-Frame-Options`, `X-Content-Type-Options` e `Referrer-Policy`; painel marcado como `noindex`
- Analytics **próprio e anônimo**: não salva IP nem usa cookies de rastreamento (adequado à LGPD)
- Auditoria de logins e alterações

## Rodando localmente

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/Mac: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env            # defina ADMIN_USERNAME e ADMIN_PASSWORD
flask --app wsgi run
```

- Site: http://127.0.0.1:5000
- Painel: http://127.0.0.1:5000/painel

Na primeira execução, o conteúdo do currículo é carregado automaticamente. Para criar ou redefinir o admin pelo terminal: `flask --app wsgi create-admin SEU_USUARIO`.

## Publicar (grátis no Render)

1. Suba este repositório no GitHub.
2. No [Render](https://render.com): **New → Blueprint** → selecione o repositório. O `render.yaml` cria o site e o banco PostgreSQL.
3. Preencha `ADMIN_USERNAME` e `ADMIN_PASSWORD` (10+ caracteres) quando o Render pedir.
4. Acesse `https://SEU-SITE.onrender.com/painel`.

> No plano gratuito, o site "dorme" após 15 min sem acesso, e a primeira visita seguinte demora cerca de 30 s. As imagens enviadas pelo painel ficam no disco do servidor, que é apagado a cada deploy. Para imagens permanentes, use links externos (ex.: imagens do próprio GitHub) no campo de URL.

## Testes

```bash
pytest        # 25 testes: site, contato, login/bloqueio, CRUD, upload, configurações, senha
ruff check .
```

---

`// EOF` · Desenvolvido por **Sérgio Mendes**
