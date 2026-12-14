#!/usr/bin/env python3
"""Interface nova do aplicativo MLBB: abre no navegador, estilo ferramenta
de coaching. Serve a interface.html e controla o agente de captura."""
import json
import os
import subprocess
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

VERSAO = "v21"
BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)
proc = None


def eventos_recentes():
    path = os.path.join(BASE, "captures", "events.json")
    if not os.path.exists(path):
        return []
    try:
        eventos = json.load(open(path, encoding="utf-8")).get("events", [])
    except Exception:
        return []
    nomes = {"first_blood": "First Blood", "kill": "Kill", "double_kill": "Double Kill",
             "triple_kill": "Triple Kill", "turret": "Torre destruída", "turtle": "Turtle",
             "lord": "Lord", "shut_down": "Shut Down", "killing_spree": "Killing Spree",
             "maniac": "Maniac", "savage": "Savage"}
    linhas = []
    for e in eventos:
        if e.get("type") == "scoreboard_change":
            continue
        rel = e.get("clock_seconds")
        rel_txt = f"{rel//60:02d}:{rel%60:02d}" if rel is not None else "--:--"
        linhas.append(f"{rel_txt} &nbsp; {nomes.get(e.get('type'), e.get('type'))}")
    return linhas[-30:]


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        # Sem cache: o navegador nunca mostra a versao antiga da interface.
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def _json(self, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.path = self.path.split("?", 1)[0]
        if self.path == "/":
            self.path = "/interface.html"
            return super().do_GET()
        if self.path == "/versao":
            return self._json({"versao": VERSAO, "pasta": BASE})
        if self.path == "/status":
            return self._json({"capturando": bool(proc and proc.poll() is None),
                               "eventos": eventos_recentes()})
        if self.path == "/salvos":
            linhas = ["INFORMAÇÕES SALVAS NESTE APLICATIVO", ""]
            ev = eventos_recentes()
            linhas.append(f"Eventos da última captura: {len(ev)}")
            linhas += ["  " + e.replace("&nbsp;", " ") for e in ev]
            linhas += ["", "Meta MPL Ásia: Freya, Atlas, Hirara, Paquito e Marcel",
                       "são os mais contestados PH/ID/MY S18. IA completa no painel."]
            return self._json({"texto": "\n".join(linhas)})
        return super().do_GET()

    def do_POST(self):
        global proc
        if self.path == "/iniciar":
            if not (proc and proc.poll() is None):
                proc = subprocess.Popen(
                    [sys.executable, "-u", os.path.join(BASE, "agent.py"),
                     "--config", os.path.join(BASE, "config.json")],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return self._json({"capturando": True})
        if self.path == "/parar":
            if proc and proc.poll() is None:
                proc.terminate()
            return self._json({"capturando": False})
        self.send_error(404)


def atualizar_atalho():
    """Aponta o icone da area de trabalho para ESTA pasta, toda vez que abre.
    Assim o atalho nunca abre uma copia antiga do aplicativo."""
    if sys.platform != "win32":
        return
    try:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(desktop):
            desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
        alvo = os.path.join(BASE, "ABRIR-APP.bat")
        icone = os.path.join(BASE, "icone.ico")
        atalho = os.path.join(desktop, "MLBB Captura.lnk")
        script = (
            "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
            "$s.TargetPath='%s';$s.WorkingDirectory='%s';"
            "$s.IconLocation='%s';$s.Save()" % (atalho, alvo, BASE, icone)
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", script],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
    except Exception:
        pass  # atalho e conveniencia; nunca impede o aplicativo de abrir


# --- atualização automática via GitHub do Diego ---
VERSAO = 37
REPO_RAW = "https://api.github.com/repos/diegocasadocosta-coder/mlbb-app/contents"

def auto_atualizar():
    import urllib.request, ssl, json as _json
    try:
        import certifi
        CTX = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        CTX = ssl._create_unverified_context()
    try:
        req = urllib.request.Request(REPO_RAW + "/versao.json", headers={"Accept": "application/vnd.github.raw", "User-Agent": "MLBB-App"})
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            nova = _json.load(r).get("versao", VERSAO)
        if nova <= VERSAO:
            return
        print(f"Versão nova v{nova} encontrada. Atualizando...")
        req = urllib.request.Request(REPO_RAW + "/versao.json", headers={"Accept": "application/vnd.github.raw", "User-Agent": "MLBB-App"})
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            arquivos = _json.load(r).get("arquivos", [])
        for rel in arquivos:
            destino = os.path.join(BASE, rel)
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            req = urllib.request.Request(REPO_RAW + "/" + rel, headers={"Accept": "application/vnd.github.raw", "User-Agent": "MLBB-App"})
            with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
                dados = r.read()
            with open(destino, "wb") as f:
                f.write(dados)
        print("Atualizado. Reinicie o aplicativo para usar a versão nova.")
    except Exception as e:
        print("Sem atualização automática desta vez:", e)

if __name__ == "__main__":
    auto_atualizar()
    atualizar_atalho()
    servidor = None
    # Se uma copia antiga ainda estiver rodando na porta, usa a proxima livre
    # e abre o navegador nela: a versao nova nunca fica escondida atras da velha.
    for porta in range(8775, 8795):
        try:
            servidor = ThreadingHTTPServer(("127.0.0.1", porta), Handler)
            break
        except OSError:
            continue
    if servidor is None:
        print("Nao consegui abrir o aplicativo: todas as portas locais ocupadas.")
        raise SystemExit(1)
    print(f"Aplicativo MLBB {VERSAO} em http://localhost:{porta} - feche esta janela para encerrar.", flush=True)
    webbrowser.open(f"http://localhost:{porta}/?v={VERSAO}")
    servidor.serve_forever()
