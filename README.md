# ARA 762 — Telemetria Ética

![demo](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="logo ARA 762">

**Conte as flores do jardim, não siga quem passeia por ele: métricas sem vigiar o usuário.**

O ARA 762 audita eventos de telemetria em JSON (`nome`, `consentimento`, `retencao_dias`, `campos`) contra as regras de minimização: **opt-in** (sem consentimento, o evento é descartado), **identificadores diretos** (`email`, `cpf`, `ip`, `device_id`…), **dados sensíveis** (GPS preciso, saúde…), **texto livre** que pode conter dados pessoais e **retenção** acima do máximo configurado. Depois ele monta a agregação publicável com **k-anonimato**: só eventos consentidos e limpos entram, e grupos menores que `k` são suprimidos — nunca publicados. O resultado traz nota de privacidade 0–100, campos removíveis e recomendações concretas. Só stdlib do Python, determinístico e 100% local.

![print do jardim com placas](assets/print.png)

## Exemplo real (demo)

`./bin/ara762 demo` audita `exemplo/eventos.json` — 17 eventos fictícios (referência 2026-12-15):

```text
Eventos auditados: 17 · consentimento 88.2% (15/17) · retenção máxima encontrada 365 dias
Nota de privacidade: 29/100 — não publicar — corrigir a coleta antes de agregar
Violações por tipo:
  sem consentimento (opt-in): 2
  identificador direto: 6
  dado sensível: 2
  retenção acima do máximo: 3
  texto livre (pode conter PII): 1
  grupo menor que k (suprimido): 2
Campos removíveis: email, ip, latitude, longitude, mensagem, nome_completo, telefone
Agregado liberado (k>=5):
  compra_concluida [cidade=São Paulo, idade_faixa=30-39, plano=pro] = 6
Agregado suprimido (grupo pequeno demais):
  app_aberto [cidade=Recife, idade_faixa=20-29, plano=free] = 3 (grupo com 3 < k=5)
  busca_realizada [cidade=Curitiba, idade_faixa=40-49, plano=pro] = 4 (grupo com 4 < k=5)
```

![gráfico dos canteiros de violações](assets/grafico.svg)

## Como rodar (CLI)

Requer Python 3.10+ (zero dependências).

```bash
./bin/ara762 demo                          # auditoria determinística de exemplo
./bin/ara762 auditar exemplo/eventos.json  # seus eventos
./bin/ara762 auditar meus-eventos.json --json
./bin/ara762 grafico assets/grafico.svg
./bin/ara762 serve                         # jardim local
./bin/ara762 --version
```

O JSON aceita `{"eventos":[...], "k_minimo":5, "retencao_max_dias":90}` ou só a lista de eventos.

## Interface web

`./bin/ara762 serve` abre o **jardim** em <http://127.0.0.1:7620>: cerca de madeira, placas de madeira com a contagem de cada violação sobre a grama, canteiros liberados/suprimidos pelo k-anonimato, recomendações de poda e um campo para auditar seus eventos.

API JSON (só localhost):

- `GET /api/health` → `{"ok":true,"agente":"ara762","versao":"1.0.0","porta":7620}`
- `GET /api/demo` → relatório completo da demo
- `POST /api/auditar` com `{"eventos":[...]}` → relatório completo

## Testes

```bash
make test    # unittest (regras, k-anonimato, servidor)
make check   # testes + gráfico byte a byte + demo + exemplo
```

## Privacidade

Tudo roda localmente: sem rede externa, sem CDN, sem telemetria (ironia evitada) e sem pacotes de terceiros. O servidor escuta só em `127.0.0.1:7620` e os eventos auditados nunca saem da sua máquina. Esta ferramenta ajuda a revisar a coleta; ela não substitui uma avaliação jurídica de privacidade/LGPD.

## Licença

MIT © 2026 allyxzs. Família ARA 7xx — Engenharia & Qualidade.
