#!/usr/bin/env python3
"""
Agente local de captura MLBB (MVP).

Roda no PC do treino, ao lado do jogo/espectador/OBS. Captura a tela em
intervalos, lê o placar/relógio por OCR numa região configurável, detecta
mudanças (kills/gold/tempo) e salva eventos em JSON para importar no painel
"MLBB Análise de Treinos". Também salva recortes periódicos do minimapa
para calibração futura do mapa de calor.

Uso:
  pip install -r requirements.txt
  python agent.py --config config.json

Requer Tesseract OCR instalado no sistema para a leitura do placar.
Sem Tesseract, o agente ainda salva os recortes (scoreboard/minimapa)
para processamento posterior.
"""
import argparse
import json
import os
import re
import time
from datetime import datetime, timezone

try:
    import mss
    from PIL import Image
except ImportError as e:
    raise SystemExit(f"Dependência faltando: {e}. Rode: pip install -r requirements.txt")

try:
    import pytesseract
    HAS_OCR = True
except ImportError:
    HAS_OCR = False

# No Windows o instalador do Tesseract nem sempre adiciona o programa ao
# PATH; sem isso o OCR falha em silêncio e nenhum número é lido. Procura
# nos caminhos padrão de instalação antes de desistir.
if HAS_OCR and os.name == "nt":
    import shutil
    if not shutil.which("tesseract"):
        for _candidate in (
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
        ):
            if os.path.exists(_candidate):
                pytesseract.pytesseract.tesseract_cmd = _candidate
                break


def ocr_text(img, config="--psm 6"):
    if not HAS_OCR:
        return ""
    try:
        prepared = img.convert("L").resize((img.width * 2, img.height * 2))
        return pytesseract.image_to_string(prepared, config=config)
    except Exception:
        return ""


def read_clock(scoreboard_img):
    """Relógio fica no centro do placar: recorte dedicado + OCR só de dígitos."""
    w, h = scoreboard_img.size
    center = scoreboard_img.crop((int(w*.38), 0, int(w*.62), h))
    for cfg in ("--psm 7 -c tessedit_char_whitelist=0123456789:",
                "--psm 6 -c tessedit_char_whitelist=0123456789:"):
        m = re.search(r"(\d{1,2})[:;](\d{2})", ocr_text(center, cfg))
        if m and int(m.group(2)) < 60:
            return int(m.group(1)) * 60 + int(m.group(2))
    return None


ANNOUNCEMENTS = [
    ("first_blood", ["first blood", "primeiro sangue", "first kill"]),
    # Só conta objetivo morto, não "Turtle Spawned/Alive".
    ("turtle", ["turtle slain", "turtle defeated", "tartaruga morta",
                "tartaruga derrotada", "slain the turtle"]),
    ("lord", ["lord slain", "lord defeated", "lord morto", "slain the lord"]),
    # "Outer Turret Energy Shield..." não é torre destruída.
    ("turret", ["destroyed", "destruiu", "destruída", "destruida"]),
    ("double_kill", ["double kill", "abate duplo"]),
    ("triple_kill", ["triple kill", "abate triplo"]),
    ("maniac", ["maniac"]),
    ("savage", ["savage", "selvagem"]),
    ("shut_down", ["shut down", "interrompido"]),
    ("killing_spree", ["killing spree", "sequência de abates", "sequencia de abates"]),
]


def detect_announcement(text):
    low = text.lower()
    # Avisos não são eventos: nascimento/chamada de objetivo, escudo caindo.
    if any(w in low for w in ("spawn", "called out", "will spawn",
                              "energy shield", "alive")):
        return None
    if "has slain" in low and "turtle" not in low and "lord" not in low:
        return "kill"
    for kind, words in ANNOUNCEMENTS:
        if any(w in low for w in words):
            return kind
    return None


def parse_scoreboard(text):
    """Extrai relógio mm:ss e números do placar de forma tolerante."""
    clock = None
    m = re.search(r"(\d{1,2})[:;](\d{2})", text)
    if m:
        clock = int(m.group(1)) * 60 + int(m.group(2))
    numbers = [int(n) for n in re.findall(r"\b\d+\b", text)]
    return {"clock_seconds": clock, "numbers": numbers, "raw": text.strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.json")
    args = ap.parse_args()
    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)

    out_dir = cfg.get("output_dir", "captures")
    os.makedirs(out_dir, exist_ok=True)
    interval = float(cfg.get("interval_seconds", 2))
    save_every = int(cfg.get("save_frame_every_n", 15))
    regions = cfg["regions"]  # scoreboard/minimap: {left, top, width, height} em frações 0-1 da tela
    # Calibração 2026-12-13: região antiga cortava o relógio no PC do Diego.
    if regions.get("scoreboard", {}).get("width", 0) < 0.4:
        regions["scoreboard"] = {"left": 0.22, "top": 0.02, "width": 0.56, "height": 0.11}
    # Recortes de 2026-12-13 mostraram só um pedaço do minimapa.
    if regions.get("minimap", {}).get("width", 0) < 0.14:
        regions["minimap"] = {"left": 0.0, "top": 0.03, "width": 0.17, "height": 0.27}

    events = []
    last = None
    last_announcement = {}
    last_clock = None
    last_kills_total = None
    frame = 0
    # Avisa na largada se o OCR não vai funcionar, em vez de rodar o
    # treino inteiro sem ler nenhum número.
    try:
        if not HAS_OCR:
            raise RuntimeError("pytesseract ausente")
        pytesseract.get_tesseract_version()
    except Exception:
        print("AVISO: Tesseract OCR não encontrado — o agente salva os "
              "recortes, mas NÃO lê placar/anúncios. Instale o Tesseract "
              "OCR e rode de novo.")
    print("Agente MLBB rodando. Ctrl+C para encerrar e salvar os eventos.")
    try:
        with mss.mss() as sct:
            monitor = sct.monitors[cfg.get("monitor", 1)]
            while True:
                frame += 1
                shot = sct.grab(monitor)
                img = Image.frombytes("RGB", shot.size, shot.rgb)
                crops = {}
                for name, r in regions.items():
                    box = (
                        int(r["left"] * img.width),
                        int(r["top"] * img.height),
                        int((r["left"] + r["width"]) * img.width),
                        int((r["top"] + r["height"]) * img.height),
                    )
                    crops[name] = img.crop(box)

                sb_text = ocr_text(crops.get("scoreboard", img))
                parsed = parse_scoreboard(sb_text)
                dedicated = read_clock(crops.get("scoreboard", img))
                if dedicated is not None:
                    parsed["clock_seconds"] = dedicated
                # Tela de draft tem cronômetro próprio: não é relógio de partida.
                phase = "draft" if any(w in sb_text.lower() for w in
                                       ("ban", "pick", "referee")) else "partida"
                parsed["phase"] = phase
                if phase == "draft":
                    parsed["clock_seconds"] = None
                # Filtro temporal: relógio de partida é monotônico; rejeita
                # leituras absurdas e detecta nova partida (volta a ~0).
                clock = parsed["clock_seconds"]
                if clock is not None and last_clock is not None:
                    if clock < last_clock - 5 and clock > 30:
                        parsed["clock_seconds"] = last_clock
                    elif clock > last_clock + 120:
                        parsed["clock_seconds"] = last_clock
                if parsed["clock_seconds"] is not None:
                    if last_clock is not None and parsed["clock_seconds"] < 30 and last_clock > 300:
                        last_kills_total = None  # nova partida
                    last_clock = parsed["clock_seconds"]
                state = (parsed["clock_seconds"], tuple(parsed["numbers"]))
                if state != last and (parsed["clock_seconds"] is not None or parsed["numbers"]):
                    events.append({
                        "captured_at": datetime.now(timezone.utc).isoformat(),
                        "type": "scoreboard_change",
                        "clock_seconds": parsed["clock_seconds"],
                        "numbers": parsed["numbers"],
                        "raw_ocr": parsed["raw"],
                    })
                    print("LEITURA " + json.dumps(
                        {"fase": phase, "relogio": parsed["clock_seconds"],
                         "numeros": parsed["numbers"]}, ensure_ascii=False))
                    last = state

                if "announcements" in crops:
                    ann_text = ocr_text(crops["announcements"])
                    kind = detect_announcement(ann_text)
                    now = time.time()
                    if kind and now - last_announcement.get(kind, 0) > 20:
                        last_announcement[kind] = now
                        events.append({
                            "captured_at": datetime.now(timezone.utc).isoformat(),
                            "type": kind,
                            "clock_seconds": parsed["clock_seconds"],
                            "confidence": 0.8,
                            "evidence": ["announcement_ocr"],
                            "needs_review": True,
                            "raw_ocr": ann_text.strip(),
                        })
                        print("EVENTO " + json.dumps(
                            {"tipo": kind, "relogio": parsed["clock_seconds"]},
                            ensure_ascii=False))
                        stamp = datetime.now().strftime("%H%M%S")
                        crops["announcements"].save(
                            os.path.join(out_dir, f"{stamp}-evento-{kind}.png"))

                if frame % 5 == 0:
                    # Salva periodicamente: fechar a janela do app não
                    # pode custar os eventos do treino.
                    with open(os.path.join(out_dir, "events.json"), "w", encoding="utf-8") as f:
                        json.dump({"source": "mlbb-capture-agent", "events": events},
                                  f, ensure_ascii=False, indent=2)
                if frame % save_every == 0:
                    stamp = datetime.now().strftime("%H%M%S")
                    for name, crop in crops.items():
                        crop.save(os.path.join(out_dir, f"{stamp}-{name}.png"))
                time.sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        path = os.path.join(out_dir, "events.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"source": "mlbb-capture-agent", "events": events}, f, ensure_ascii=False, indent=2)
        print(f"Salvo: {path} ({len(events)} eventos)")


if __name__ == "__main__":
    main()
