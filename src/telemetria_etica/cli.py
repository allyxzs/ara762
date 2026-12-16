import json
import sys

from .core import auditar, grafico_svg, relatorio_demo, resumo_texto
from .server import PORTA, servir

VERSAO = "1.0.0"
USO = f"""ARA 762 — Telemetria Ética (jardim com placas "não pise")
Métricas sem vigiar o usuário: opt-in, minimização, retenção e k-anonimato.

Uso:
  ara762 demo                    auditoria determinística de exemplo
  ara762 auditar <eventos.json>  audita eventos em JSON
  ara762 auditar <eventos.json> --json
  ara762 grafico [arquivo]       gera o SVG dos canteiros (ou stdout)
  ara762 serve                   interface web em http://127.0.0.1:{PORTA}
  ara762 --version | --help
"""


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "ajuda"):
        print(USO)
        return 0
    comando, resto = args[0], args[1:]
    try:
        if comando in ("--version", "-v"):
            print("ara762", VERSAO)
        elif comando == "demo":
            print(resumo_texto(relatorio_demo()), end="")
        elif comando == "grafico":
            if resto:
                with open(resto[0], "w", encoding="utf-8") as f:
                    f.write(grafico_svg())
            else:
                print(grafico_svg(), end="")
        elif comando == "serve":
            servir()
        elif comando == "auditar":
            json_out = "--json" in resto
            resto = [a for a in resto if a != "--json"]
            if not resto:
                print("informe o arquivo JSON de eventos", file=sys.stderr)
                return 1
            with open(resto[0], encoding="utf-8") as f:
                rel = auditar(json.load(f))
            if json_out:
                print(json.dumps(rel, ensure_ascii=False, indent=2))
            else:
                print(resumo_texto(rel), end="")
        else:
            print("comando desconhecido:", comando, file=sys.stderr)
            print(USO)
            return 1
    except (ValueError, OSError) as e:
        print("erro:", e, file=sys.stderr)
        return 1
    return 0
