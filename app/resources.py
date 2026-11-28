"""Declaração dos recursos editáveis no painel.

O CRUD do painel é genérico: para adicionar uma nova seção ao site, basta criar
o modelo e descrevê-lo aqui — formulário, listagem e validação vêm prontos.
"""

from dataclasses import dataclass, field

from .models import Certification, Experience, Project, Service


@dataclass(frozen=True)
class Field:
    name: str
    label: str
    type: str = "text"  # text | textarea | int | bool | url | image
    required: bool = False
    help: str = ""


@dataclass(frozen=True)
class Resource:
    slug: str
    model: type
    title: str
    singular: str
    icon: str
    group: str
    fields: list[Field]
    columns: list[str] = field(default_factory=list)


RESOURCES = {
    r.slug: r
    for r in [
        Resource(
            "projetos", Project, "Projetos", "projeto", "▣", "Conteúdo",
            [
                Field("title", "Título", required=True),
                Field("category", "Categoria", help="Ex.: Data Engineering, Machine Learning"),
                Field("summary", "Resumo", "textarea", required=True),
                Field("highlight", "Destaque", help="Métrica curta, ex.: 463 mil registros"),
                Field("stack", "Tecnologias", help="Separadas por vírgula"),
                Field("repo_url", "Link do código", "url"),
                Field("demo_url", "Link da demo", "url"),
                Field("image", "Imagem", "image"),
                Field("featured", "Destaque na página principal", "bool"),
                Field("visible", "Visível no site", "bool"),
                Field("position", "Ordem", "int"),
            ],
            ["title", "category", "featured", "visible", "position"],
        ),
        Resource(
            "servicos", Service, "Serviços", "serviço", "◆", "Conteúdo",
            [
                Field("icon", "Ícone", help="Um símbolo curto, ex.: ◆ ▲ ◉"),
                Field("title", "Título", required=True),
                Field("description", "Descrição", "textarea", required=True),
                Field("bullets", "Entregas", "textarea", help="Uma por linha"),
                Field("visible", "Visível no site", "bool"),
                Field("position", "Ordem", "int"),
            ],
            ["title", "visible", "position"],
        ),
        Resource(
            "experiencias", Experience, "Experiências", "experiência", "◷", "Conteúdo",
            [
                Field("role", "Cargo", required=True),
                Field("company", "Empresa", required=True),
                Field("period", "Período"),
                Field("description", "Descrição", "textarea"),
                Field("visible", "Visível no site", "bool"),
                Field("position", "Ordem", "int"),
            ],
            ["role", "company", "period", "visible"],
        ),
        Resource(
            "certificacoes", Certification, "Certificações", "certificação", "✦", "Conteúdo",
            [
                Field("name", "Nome", required=True),
                Field("issuer", "Instituição", required=True),
                Field("year", "Ano", "int"),
                Field("url", "Link do certificado", "url"),
                Field("visible", "Visível no site", "bool"),
                Field("position", "Ordem", "int"),
            ],
            ["name", "issuer", "year", "visible"],
        ),
    ]
}
