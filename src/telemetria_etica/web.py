"""Página-objeto do ARA 762: jardim com cerca de madeira, placas
'não pise' e canteiros — métricas sem vigiar quem passeia."""
from html import escape

from .core import ROTULOS, relatorio_demo


def pagina_html() -> str:
    r = relatorio_demo()
    placas = "".join(
        f'<div class="placa" style="transform:rotate({-3 + i * 2}deg)">'
        f"<b>{qtd}</b><span>{escape(ROTULOS[tipo])}</span></div>"
        for i, (tipo, qtd) in enumerate(r["violacoes_por_tipo"].items())
    )
    liberados = "".join(
        f"<li>🌻 <b>{escape(g['evento'])}</b> [{escape(g['grupo'])}] = {g['quantidade']}</li>"
        for g in r["agregado_liberado"]
    )
    suprimidos = "".join(
        f"<li>🚧 <b>{escape(g['evento'])}</b> [{escape(g['grupo'])}] = {g['quantidade']} — {escape(g['motivo'])}</li>"
        for g in r["agregado_suprimido"]
    )
    recomendacoes = "".join(f"<li>{escape(rec)}</li>" for rec in r["recomendacoes"])
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>ARA 762 — Telemetria Ética</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#dff0d8;color:#274d1d;font-family:Georgia,'Times New Roman',serif}}
.cerca{{height:74px;background:repeating-linear-gradient(90deg,#b08954 0 34px,#8a6844 34px 38px,#dff0d8 38px 46px);
border-bottom:10px solid #7d5a38;clip-path:polygon(0 18%,100% 18%,100% 100%,0 100%)}}
.jardim{{max-width:1020px;margin:0 auto;padding:10px 16px 48px}}
h1{{margin:6px 0 0}}.sub{{color:#3d6b30;font-style:italic}}
.grama{{background:linear-gradient(#8fce77,#6db45a);border-radius:14px;padding:26px 18px 18px;margin:20px 0;
box-shadow:inset 0 -14px 0 #5da34c}}
.placas{{display:flex;gap:18px;flex-wrap:wrap;justify-content:center}}
.placa{{background:#a67c52;border:3px solid #7d5a38;border-radius:6px;color:#fff8ea;width:150px;
text-align:center;padding:12px 8px 26px;position:relative;box-shadow:0 4px 0 #0002}}
.placa::after{{content:"";position:absolute;left:50%;bottom:-34px;width:9px;height:34px;background:#8a6844;transform:translateX(-50%)}}
.placa b{{display:block;font-size:34px}}.placa span{{font-size:13px;font-family:'Courier New',monospace}}
.naopise{{text-align:center;font-family:'Courier New',monospace;letter-spacing:3px;color:#274d1d;margin:44px 0 4px}}
.painel{{background:#fffdf4;border:2px solid #b9d6a8;border-radius:12px;padding:16px 22px;margin:16px 0}}
ul{{line-height:1.9}}code{{color:#8a4b12}}
textarea{{width:100%;min-height:130px;background:#f4faee;color:#274d1d;border:1px solid #9cc487;font-family:monospace;padding:10px}}
button{{background:#3d7a2a;color:#fff;border:0;padding:10px 22px;font-size:15px;border-radius:20px;cursor:pointer;font-family:Georgia,serif}}
pre{{background:#f4faee;padding:14px;overflow-x:auto;border-radius:6px;font-size:13px}}
footer{{text-align:center;color:#3d6b30;font-size:13px}}
</style></head><body><div class="cerca"></div><div class="jardim">
<h1>🌿 ARA 762 · Telemetria Ética</h1>
<p class="sub">Métricas sem vigiar o usuário: conte as flores do jardim, não siga quem passeia por ele.</p>
<div class="grama"><div class="placas">{placas}</div>
<p class="naopise">— NÃO PISE · nota de privacidade {r['nota']}/100 · {escape(r['veredito'])} —</p></div>
<section class="painel"><h2>Canteiros que podem florescer em público (k≥{r['k_minimo']})</h2>
<ul>{liberados}</ul><h3>Grupos pequenos demais (suprimidos)</h3><ul>{suprimidos}</ul>
<p>Consentimento: <b>{r['pct_consentimento']}%</b> ({r['com_consentimento']}/{r['total_eventos']}) ·
retenção máxima encontrada: <b>{r['retencao_max_encontrada']} dias</b> (limite {r['retencao_max_dias']}) ·
campos removíveis: <code>{escape(', '.join(r['campos_removiveis']))}</code></p></section>
<section class="painel"><h2>Como cuidar deste jardim</h2><ul>{recomendacoes}</ul></section>
<section class="painel"><h2>Audite seus eventos</h2>
<textarea id="eventos" placeholder='{{"eventos":[{{"nome":"app_aberto","consentimento":true,"retencao_dias":30,"campos":{{"plataforma":"android"}}}}]}}'></textarea>
<p><button id="btn">Auditar jardim</button> <span id="resumo"></span></p>
<pre id="saida">O relatório da auditoria aparece aqui.</pre></section>
<footer>ARA 762 · porta 7620 · só 127.0.0.1</footer></div>
<script>
document.getElementById('btn').onclick=async()=>{{
 let corpo; try{{corpo=JSON.parse(document.getElementById('eventos').value);}}
 catch(e){{document.getElementById('resumo').textContent='JSON inválido';return;}}
 const r=await fetch('/api/auditar',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(corpo)}});
 const d=await r.json();
 document.getElementById('resumo').textContent=d.erro?d.erro:('nota '+d.nota+'/100 · '+d.veredito);
 document.getElementById('saida').textContent=JSON.stringify(d,null,2);
}};
</script></body></html>"""
