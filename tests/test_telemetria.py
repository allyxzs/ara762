import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from telemetria_etica.core import auditar, grafico_svg, relatorio_demo, resumo_texto
from telemetria_etica.server import criar_servidor
from telemetria_etica.web import pagina_html

RAIZ = os.path.join(os.path.dirname(__file__), "..")


class TestAuditoria(unittest.TestCase):
    def test_demo_nota_e_violacoes(self):
        r = relatorio_demo()
        self.assertEqual(r["total_eventos"], 17)
        self.assertEqual(r["pct_consentimento"], 88.2)
        self.assertEqual(r["nota"], 29)
        self.assertEqual(r["violacoes_por_tipo"]["sem_consentimento"], 2)
        self.assertEqual(r["violacoes_por_tipo"]["identificador_direto"], 6)
        self.assertEqual(r["violacoes_por_tipo"]["dado_sensivel"], 2)
        self.assertEqual(r["violacoes_por_tipo"]["retencao_excessiva"], 3)
        self.assertIn("email", r["campos_removiveis"])
        self.assertIn("latitude", r["campos_removiveis"])

    def test_k_anonimato_libera_e_suprime(self):
        r = relatorio_demo()
        self.assertEqual(len(r["agregado_liberado"]), 1)
        self.assertEqual(r["agregado_liberado"][0]["evento"], "compra_concluida")
        self.assertEqual(r["agregado_liberado"][0]["quantidade"], 6)
        suprimidos = {g["evento"]: g["quantidade"] for g in r["agregado_suprimido"]}
        self.assertEqual(suprimidos, {"app_aberto": 3, "busca_realizada": 4})

    def test_exemplo_igual_a_demo(self):
        with open(os.path.join(RAIZ, "exemplo", "eventos.json"), encoding="utf-8") as f:
            dados = json.load(f)
        self.assertEqual(auditar(dados), relatorio_demo())

    def test_eventos_limpos_nota_cem(self):
        eventos = [{"nome": "app_aberto", "consentimento": True, "retencao_dias": 30,
                    "campos": {"plataforma": "android", "cidade": "Recife"}}] * 5
        r = auditar({"eventos": eventos})
        self.assertEqual(r["nota"], 100)
        self.assertEqual(r["violacoes"], [])
        self.assertEqual(r["agregado_liberado"][0]["quantidade"], 5)

    def test_sem_consentimento_nao_entra_no_agregado(self):
        eventos = [{"nome": "clique", "consentimento": False, "retencao_dias": 10,
                    "campos": {"cidade": "Recife"}}] * 10
        r = auditar(eventos)
        self.assertEqual(r["agregado_liberado"], [])
        self.assertEqual(r["violacoes_por_tipo"]["sem_consentimento"], 10)

    def test_k_e_retencao_configuraveis(self):
        eventos = [{"nome": "app_aberto", "consentimento": True, "retencao_dias": 45,
                    "campos": {"cidade": "Recife"}}] * 3
        r = auditar({"eventos": eventos, "k_minimo": 3, "retencao_max_dias": 30})
        self.assertEqual(r["agregado_liberado"][0]["quantidade"], 3)
        self.assertEqual(r["violacoes_por_tipo"]["retencao_excessiva"], 3)

    def test_entrada_invalida(self):
        with self.assertRaises(ValueError):
            auditar({"eventos": []})
        with self.assertRaises(ValueError):
            auditar({"eventos": [{"nome": "x"}], "k_minimo": 1})

    def test_demo_e_grafico_deterministicos(self):
        self.assertEqual(resumo_texto(relatorio_demo()), resumo_texto(relatorio_demo()))
        self.assertEqual(grafico_svg(), grafico_svg())
        self.assertIn("canteiros", grafico_svg())

    def test_pagina_jardim(self):
        pagina = pagina_html()
        self.assertIn("Telemetria Ética", pagina)
        self.assertIn("NÃO PISE", pagina)


class TestServidor(unittest.TestCase):
    def test_health_demo_auditar_e_pagina(self):
        srv = criar_servidor(0)
        porta = srv.server_address[1]
        fio = threading.Thread(target=srv.serve_forever, daemon=True)
        fio.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health") as resp:
                health = json.load(resp)
            self.assertEqual(health["agente"], "ara762")
            self.assertEqual(health["porta"], 7620)
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/demo") as resp:
                demo = json.load(resp)
            self.assertEqual(demo["nota"], 29)
            corpo = json.dumps({"eventos": [
                {"nome": "clique", "consentimento": False, "retencao_dias": 365,
                 "campos": {"email": "a@exemplo.com"}},
            ]}).encode()
            req = urllib.request.Request(f"http://127.0.0.1:{porta}/api/auditar",
                                         data=corpo, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req) as resp:
                auditado = json.load(resp)
            self.assertEqual(auditado["violacoes_por_tipo"]["identificador_direto"], 1)
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/") as resp:
                self.assertIn("Telemetria Ética", resp.read().decode())
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
