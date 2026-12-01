#!/usr/bin/env python3
"""Gera um personagem novo no estilo do canal (nano-banana-pro via Replicate).

Uso: python3 gerar_personagem.py <nome> "<descrição do personagem em inglês>"
Ex.: python3 gerar_personagem.py moises "Moses, a wise elderly man around 80, long white beard..."

Usa personagens/jesus/fundo_branco.png como âncora de estilo, para todo personagem novo
sair no mesmo universo visual. Salva personagens/<nome>/fundo_branco.png e transparente.png.
O token do Replicate é injetado pelo proxy deste ambiente (fora dele: REPLICATE_API_TOKEN).
"""
import base64, io, json, os, subprocess, sys, time, urllib.request, urllib.error
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, "..")
ESTILO = open(os.path.join(RAIZ, "personagens", "estilo_prompt.txt"), encoding="utf-8").read().strip()
REF = ("Match EXACTLY the 3D rendering style, lighting, level of stylization, skin shading, eye style and white "
       "background of the character in image 1 (same animated film universe), but create a different character:")
UA = {"User-Agent": "curl/8.5.0", "content-type": "application/json", "Prefer": "wait=60",
      "Authorization": "Bearer " + os.environ.get("REPLICATE_API_TOKEN", "injetado-pelo-proxy")}

def data_uri(p):
    im = Image.open(p).convert("RGB"); im.thumbnail((1280, 1280)); b = io.BytesIO(); im.save(b, "JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

def gerar(prompt, refs, saida, ar="3:4"):
    body = {"input": {"prompt": prompt, "image_input": [data_uri(r) for r in refs], "aspect_ratio": ar,
                      "resolution": "2K", "output_format": "png"}}
    url = "https://api.replicate.com/v1/models/google/nano-banana-pro/predictions"
    for t in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), UA))); break
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(12); continue
            raise SystemExit(f"Replicate {e.code}: {e.read().decode()[:300]}")
    while r["status"] not in ("succeeded", "failed", "canceled"):
        time.sleep(4); r = json.load(urllib.request.urlopen(urllib.request.Request(r["urls"]["get"], headers=UA)))
    if r["status"] != "succeeded": raise SystemExit(f"falhou: {r.get('error')}")
    o = r["output"]; o = o[0] if isinstance(o, list) else o
    open(saida, "wb").write(urllib.request.urlopen(urllib.request.Request(o, headers={"User-Agent": "curl/8.5.0"})).read())

if __name__ == "__main__":
    nome, desc = sys.argv[1], sys.argv[2]
    pasta = os.path.join(RAIZ, "personagens", nome); os.makedirs(pasta, exist_ok=True)
    branco = os.path.join(pasta, "fundo_branco.png")
    gerar(f"{ESTILO} {REF} {desc}", [os.path.join(RAIZ, "personagens", "jesus", "fundo_branco.png")], branco)
    subprocess.run([sys.executable, os.path.join(AQUI, "recortar_fundo.py"), branco, os.path.join(pasta, "transparente.png")], check=True)
    print("ok", pasta)
