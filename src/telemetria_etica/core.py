"""ARA 762 — Telemetria Ética: auditoria local de eventos de telemetria.

Audita uma lista de eventos (JSON) contra regras de minimização:
consentimento (opt-in), identificadores diretos, dados sensíveis,
texto livre, retenção máxima e agregação com k-anonimato (grupos
menores que k são suprimidos, nunca publicados). Tudo local/offline.
"""
from __future__ import annotations

from collections import Counter

IDENTIFICADORES = {
    "email", "e_mail", "cpf", "cnpj", "telefone", "celular", "nome",
    "nome_completo", "ip", "endereco_ip", "device_id", "usuario_id",
    "user_id", "id_usuario", "rg", "passaporte", "placa",
}
SENSIVEIS = {
    "latitude", "longitude", "localizacao_precisa", "gps", "saude",
    "diagnostico", "religiao", "opiniao_politica", "orientacao_sexual",
    "biometria", "senha", "cartao", "numero_cartao",
}
TEXTO_LIVRE = {"mensagem", "comentario", "observacao", "texto", "descricao_livre"}
QUASE_IDENTIFICADORES = ("cidade", "idade_faixa", "plano", "genero", "profissao")

# Deduções da nota (por ocorrência, com teto por categoria).
DEDUCOES = {
    "sem_consentimento": (8, 24),
    "identificador_direto": (6, 24),
    "dado_sensivel": (6, 18),
    "retencao_excessiva": (4, 12),
    "texto_livre": (3, 9),
    "grupo_pequeno": (2, 6),
}
ROTULOS = {
    "sem_consentimento": "sem consentimento (opt-in)",
    "identificador_direto": "identificador direto",
    "dado_sensivel": "dado sensível",
    "retencao_excessiva": "retenção acima do máximo",
    "texto_livre": "texto livre (pode conter PII)",
    "grupo_pequeno": "grupo menor que k (suprimido)",
}


def _eventos_demo() -> list[dict]:
    """Eventos fictícios fixos da demo (referência 2026-12-15).

    Idênticos a exemplo/eventos.json (conferido em teste).
    """
    eventos = []
    for _ in range(6):
        eventos.append({
            "nome": "compra_concluida", "consentimento": True, "retencao_dias": 30,
            "campos": {"valor_faixa": "100-200", "cidade": "São Paulo",
                       "idade_faixa": "30-39", "plano": "pro"},
        })
    for _ in range(3):
        eventos.append({
            "nome": "app_aberto", "consentimento": True, "retencao_dias": 30,
            "campos": {"plataforma": "android", "cidade": "Recife",
                       "idade_faixa": "20-29", "plano": "free"},
        })
    for _ in range(4):
        eventos.append({
            "nome": "busca_realizada", "consentimento": True, "retencao_dias": 60,
            "campos": {"termo_categoria": "livros", "cidade": "Curitiba",
                       "idade_faixa": "40-49", "plano": "pro"},
        })
    for _ in range(2):
        eventos.append({
            "nome": "clique_banner", "consentimento": False, "retencao_dias": 365,
            "campos": {"email": "pessoa@exemplo.com", "ip": "203.0.113.7", "banner": "promo"},
        })
    eventos.append({
        "nome": "localizacao_coletada", "consentimento": True, "retencao_dias": 180,
        "campos": {"latitude": -23.55, "longitude": -46.63, "cidade": "São Paulo"},
    })
    eventos.append({
        "nome": "suporte_aberto", "consentimento": True, "retencao_dias": 90,
        "campos": {"nome_completo": "Pessoa Exemplo", "telefone": "11999990000",
                   "mensagem": "não consigo entrar"},
    })
    return eventos


def auditar(entrada, k_minimo: int = 5, retencao_max_dias: int = 90) -> dict:
    if isinstance(entrada, dict):
        eventos = entrada.get("eventos")
        k_minimo = int(entrada.get("k_minimo", k_minimo))
        retencao_max_dias = int(entrada.get("retencao_max_dias", retencao_max_dias))
    else:
        eventos = entrada
    if not isinstance(eventos, list) or not eventos:
        raise ValueError('sem eventos: envie {"eventos":[{nome,consentimento,retencao_dias,campos}]}')
    if k_minimo < 2:
        raise ValueError("k_minimo deve ser >= 2")

    violacoes: list[dict] = []
    contagem: Counter = Counter()
    campos_removiveis: set[str] = set()
    com_consentimento = 0
    retencoes: list[int] = []
    elegiveis: list[dict] = []

    for ev in eventos:
        nome = str(ev.get("nome", "sem-nome"))
        campos = ev.get("campos") or {}
        if not isinstance(campos, dict):
            raise ValueError(f"campos de {nome} devem ser um objeto")
        consentiu = bool(ev.get("consentimento"))
        retencao = int(ev.get("retencao_dias", 0))
        retencoes.append(retencao)
        if consentiu:
            com_consentimento += 1
        else:
            violacoes.append({"evento": nome, "tipo": "sem_consentimento",
                              "detalhe": "coletado sem opt-in — descartar na origem"})
            contagem["sem_consentimento"] += 1
        bloqueado = not consentiu
        for campo in campos:
            chave = str(campo).lower()
            if chave in IDENTIFICADORES:
                violacoes.append({"evento": nome, "tipo": "identificador_direto",
                                  "detalhe": f"campo '{campo}' identifica a pessoa — remover ou pseudonimizar"})
                contagem["identificador_direto"] += 1
                campos_removiveis.add(str(campo))
                bloqueado = True
            elif chave in SENSIVEIS:
                violacoes.append({"evento": nome, "tipo": "dado_sensivel",
                                  "detalhe": f"campo '{campo}' é sensível — coletar só o agregado necessário"})
                contagem["dado_sensivel"] += 1
                campos_removiveis.add(str(campo))
                bloqueado = True
            elif chave in TEXTO_LIVRE:
                violacoes.append({"evento": nome, "tipo": "texto_livre",
                                  "detalhe": f"campo '{campo}' é texto livre e pode conter dados pessoais"})
                contagem["texto_livre"] += 1
                campos_removiveis.add(str(campo))
        if retencao > retencao_max_dias:
            violacoes.append({"evento": nome, "tipo": "retencao_excessiva",
                              "detalhe": f"retém {retencao} dias (máximo {retencao_max_dias}) — encurtar e apagar o excedente"})
            contagem["retencao_excessiva"] += 1
        if not bloqueado:
            elegiveis.append(ev)

    # k-anonimato: só eventos consentidos e sem identificador/sensível
    # entram na agregação; grupo menor que k é suprimido, nunca publicado.
    grupos: Counter = Counter()
    for ev in elegiveis:
        campos = ev.get("campos") or {}
        quase = tuple(f"{q}={campos[q]}" for q in QUASE_IDENTIFICADORES if q in campos)
        grupos[(str(ev.get("nome", "sem-nome")), quase)] += 1
    liberados, suprimidos = [], []
    for (nome, quase), qtd in sorted(grupos.items()):
        registro = {"evento": nome, "grupo": ", ".join(quase) or "sem quase-identificadores",
                    "quantidade": qtd}
        if qtd >= k_minimo:
            liberados.append(registro)
        else:
            suprimidos.append({**registro, "motivo": f"grupo com {qtd} < k={k_minimo}"})
            violacoes.append({"evento": nome, "tipo": "grupo_pequeno",
                              "detalhe": f"grupo ({registro['grupo']}) tem {qtd} < k={k_minimo} — suprimido da publicação"})
            contagem["grupo_pequeno"] += 1

    nota = 100
    for tipo, qtd in contagem.items():
        por_ocorrencia, teto = DEDUCOES[tipo]
        nota -= min(qtd * por_ocorrencia, teto)
    nota = max(0, nota)
    if nota >= 85:
        veredito = "jardim bem cuidado — pode publicar o agregado"
    elif nota >= 60:
        veredito = "publicável só depois de podar as violações"
    else:
        veredito = "não publicar — corrigir a coleta antes de agregar"

    recomendacoes = []
    if contagem["sem_consentimento"]:
        recomendacoes.append("ligar opt-in de verdade: sem consentimento, o evento nem nasce")
    if contagem["identificador_direto"]:
        recomendacoes.append("remover identificadores diretos (" +
                             ", ".join(sorted(c for c in campos_removiveis
                                              if c.lower() in IDENTIFICADORES)) + ")")
    if contagem["dado_sensivel"]:
        recomendacoes.append("trocar dado sensível por faixa/agregado (ex.: cidade em vez de GPS)")
    if contagem["retencao_excessiva"]:
        recomendacoes.append(f"encurtar a retenção para no máximo {retencao_max_dias} dias e apagar o excedente")
    if suprimidos:
        recomendacoes.append(f"manter a supressão de grupos < k={k_minimo} ou generalizar os quase-identificadores")

    return {
        "total_eventos": len(eventos),
        "com_consentimento": com_consentimento,
        "pct_consentimento": round(100.0 * com_consentimento / len(eventos), 1),
        "k_minimo": k_minimo,
        "retencao_max_dias": retencao_max_dias,
        "retencao_max_encontrada": max(retencoes),
        "nota": nota,
        "veredito": veredito,
        "violacoes_por_tipo": {t: contagem[t] for t in ROTULOS if contagem[t]},
        "violacoes": violacoes,
        "campos_removiveis": sorted(campos_removiveis),
        "agregado_liberado": liberados,
        "agregado_suprimido": suprimidos,
        "recomendacoes": recomendacoes,
    }


def relatorio_demo() -> dict:
    return auditar({"eventos": _eventos_demo(), "k_minimo": 5, "retencao_max_dias": 90})


def resumo_texto(r: dict) -> str:
    linhas = [
        f"Eventos auditados: {r['total_eventos']} · consentimento {r['pct_consentimento']}% "
        f"({r['com_consentimento']}/{r['total_eventos']}) · retenção máxima encontrada {r['retencao_max_encontrada']} dias",
        f"Nota de privacidade: {r['nota']}/100 — {r['veredito']}",
        "Violações por tipo:",
    ]
    for tipo, qtd in r["violacoes_por_tipo"].items():
        linhas.append(f"  {ROTULOS[tipo]}: {qtd}")
    linhas.append(f"Campos removíveis: {', '.join(r['campos_removiveis']) or 'nenhum'}")
    linhas.append(f"Agregado liberado (k>={r['k_minimo']}):")
    for g in r["agregado_liberado"]:
        linhas.append(f"  {g['evento']} [{g['grupo']}] = {g['quantidade']}")
    linhas.append("Agregado suprimido (grupo pequeno demais):")
    for g in r["agregado_suprimido"]:
        linhas.append(f"  {g['evento']} [{g['grupo']}] = {g['quantidade']} ({g['motivo']})")
    linhas.append("Recomendações:")
    for rec in r["recomendacoes"]:
        linhas.append(f"  - {rec}")
    return "\n".join(linhas) + "\n"


def grafico_svg() -> str:
    """Canteiros do jardim: uma placa por tipo de violação da demo.

    Determinístico byte a byte (make check faz diff).
    """
    r = relatorio_demo()
    tipos = [(t, r["violacoes_por_tipo"].get(t, 0)) for t in ROTULOS]
    maximo = max([q for _, q in tipos] + [1])
    cores = ["#c0392b", "#d35400", "#8e44ad", "#b7950b", "#2471a3", "#616a6b"]
    partes = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="400" viewBox="0 0 720 400">',
        '<rect width="720" height="400" fill="#dff0d8"/>',
        '<rect y="330" width="720" height="70" fill="#7cb668"/>',
        '<text x="24" y="38" font-family="Georgia,serif" font-size="20" fill="#274d1d">'
        'ARA 762 — canteiros de violações (demo)</text>',
        f'<text x="24" y="62" font-family="monospace" font-size="13" fill="#3d6b30">'
        f'{r["total_eventos"]} eventos · nota {r["nota"]}/100 · k={r["k_minimo"]} · retenção máx. {r["retencao_max_dias"]} dias</text>',
    ]
    for i, ((tipo, qtd), cor) in enumerate(zip(tipos, cores)):
        x = 52 + i * 112
        altura = round(qtd / maximo * 170)
        y = 330 - altura
        # estaca da placa + placa de madeira + flores do canteiro
        partes.append(f'<rect x="{x + 26}" y="{y}" width="8" height="{330 - y}" fill="#8a6844"/>')
        partes.append(f'<rect x="{x}" y="{y - 34}" width="60" height="36" rx="4" fill="#a67c52" stroke="#7d5a38"/>')
        partes.append(f'<text x="{x + 30}" y="{y - 11}" text-anchor="middle" font-family="monospace" '
                      f'font-size="17" fill="#fff8ea">{qtd}</text>')
        for f in range(qtd):
            fx = x + 6 + (f % 4) * 15
            fy = 344 + (f // 4) * 16
            partes.append(f'<circle cx="{fx}" cy="{fy}" r="5" fill="{cor}"/>'
                          f'<circle cx="{fx}" cy="{fy}" r="2" fill="#fff3b0"/>')
        rotulo = ROTULOS[tipo].split(" (")[0]
        partes.append(f'<text x="{x + 30}" y="392" text-anchor="middle" font-family="monospace" '
                      f'font-size="10.5" fill="#274d1d">{rotulo}</text>')
    partes += ["</svg>", ""]
    return "\n".join(partes)
