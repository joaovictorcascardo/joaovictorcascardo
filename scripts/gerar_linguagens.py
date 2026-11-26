"""Gera assets/linguagens-dark.svg com a porcentagem de cada linguagem nos repositórios do perfil.

Soma os bytes de código que o GitHub detecta em cada repositório próprio (públicos e privados,
sem forks). Precisa da variável de ambiente GH_TOKEN com um token que enxergue os repositórios.
"""

import json
import os
import urllib.request
from html import escape
from pathlib import Path

USUARIO = "joaovictorcascardo"
MAX_LINGUAGENS = 8
SAIDA = Path(__file__).resolve().parent.parent / "assets" / "linguagens-dark.svg"

QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes { languages(first: 20) { edges { size node { name color } } } }
    }
  }
}
"""


def buscar_linguagens(token):
    totais = {}
    cores = {}
    repositorios = 0
    cursor = None
    while True:
        corpo = json.dumps({"query": QUERY, "variables": {"login": USUARIO, "cursor": cursor}}).encode()
        requisicao = urllib.request.Request(
            "https://api.github.com/graphql",
            data=corpo,
            headers={"Authorization": f"bearer {token}", "User-Agent": "gerar-linguagens"},
        )
        with urllib.request.urlopen(requisicao) as resposta:
            dados = json.load(resposta)
        if "errors" in dados:
            raise SystemExit(dados["errors"])

        pagina = dados["data"]["user"]["repositories"]
        for repo in pagina["nodes"]:
            repositorios += 1
            for aresta in repo["languages"]["edges"]:
                nome = aresta["node"]["name"]
                totais[nome] = totais.get(nome, 0) + aresta["size"]
                cores[nome] = aresta["node"]["color"] or "#8b949e"

        if not pagina["pageInfo"]["hasNextPage"]:
            break
        cursor = pagina["pageInfo"]["endCursor"]
    return totais, cores, repositorios


def montar_svg(totais, cores, repositorios):
    total = sum(totais.values())
    ordenadas = sorted(totais.items(), key=lambda item: item[1], reverse=True)
    itens = [(nome, tamanho / total * 100, cores[nome]) for nome, tamanho in ordenadas[:MAX_LINGUAGENS]]
    resto = sum(tamanho for _, tamanho in ordenadas[MAX_LINGUAGENS:])
    if resto:
        itens.append(("Outras", resto / total * 100, "#8b949e"))

    largura, altura = 1200, 270
    barra_x, barra_y, barra_largura, barra_altura = 40, 110, largura - 80, 18

    segmentos = []
    x = barra_x
    for nome, porcentagem, cor in itens:
        largura_segmento = barra_largura * porcentagem / 100
        segmentos.append(
            f'<rect x="{x:.2f}" y="{barra_y}" width="{largura_segmento:.2f}" height="{barra_altura}" fill="{cor}"/>'
        )
        x += largura_segmento

    colunas = 4
    largura_coluna = barra_largura / colunas
    legenda = []
    for i, (nome, porcentagem, cor) in enumerate(itens):
        lx = barra_x + (i % colunas) * largura_coluna
        ly = 185 + (i // colunas) * 50
        legenda.append(
            f'<circle cx="{lx + 8:.1f}" cy="{ly - 6}" r="8" fill="{cor}"/>'
            f'<text x="{lx + 26:.1f}" y="{ly}" class="nome">{escape(nome)}</text>'
            f'<text x="{lx + largura_coluna - 30:.1f}" y="{ly}" text-anchor="end" class="pct">{porcentagem:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}" role="img" aria-label="Linguagens mais usadas">
  <style>
    .repo {{ font: 600 16px ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace; fill: #3fb950; }}
    .title {{ font: 700 28px -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; fill: #e6edf3; }}
    .nome {{ font: 600 19px -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; fill: #e6edf3; }}
    .pct {{ font: 400 19px ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace; fill: #9da7b3; }}
  </style>
  <rect x="1" y="1" width="{largura - 2}" height="{altura - 2}" rx="14" fill="#161b22" stroke="#3d444d" stroke-width="2"/>
  <text x="40" y="50" class="repo">{repositorios} repositórios</text>
  <text x="40" y="86" class="title">Linguagens que mais uso</text>
  <clipPath id="barra"><rect x="{barra_x}" y="{barra_y}" width="{barra_largura}" height="{barra_altura}" rx="9"/></clipPath>
  <g clip-path="url(#barra)">{"".join(segmentos)}</g>
  {"".join(legenda)}
</svg>
"""


def main():
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("Defina a variável GH_TOKEN.")
    totais, cores, repositorios = buscar_linguagens(token)
    SAIDA.write_text(montar_svg(totais, cores, repositorios), encoding="utf-8")
    print(f"{SAIDA.name} gerado com {len(totais)} linguagens de {repositorios} repositórios.")


if __name__ == "__main__":
    main()
