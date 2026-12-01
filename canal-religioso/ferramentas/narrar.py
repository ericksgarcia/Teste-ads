#!/usr/bin/env python3
"""Narração com Gemini TTS (gemini-3.8-flash-tts) a partir de um roteiro JSON.

Uso: python3 narrar.py roteiro.json saida.wav

O roteiro tem uma lista "falas"; cada fala vira uma chamada ao TTS:
  {"voz": "narrador", "estilo": "calmo e reverente", "texto": "...", "pausa_depois": 0.3}
- "voz": chave de vozes.json (ex.: "narrador", "vovo_rosa") ou um nome de voz direto
  (ex.: "Charon", "pt-br-storyteller-9", "voice_...").
- "estilo": vai para speech_metadata.style (tom, emoção, ritmo). Curto! A documentação
  diz que estilos longos fazem a voz "derivar". Deixe vazio se não precisar.
- "texto": transcrição literal. Tags vocais em inglês e entre < >: <short pause>,
  <long pause>, <breath>, <sigh>, <chuckle>, <whispers>. MAIÚSCULAS dão ênfase.
Gera também saida.json com o início/fim de cada fala (para as legendas).

A chave da API NÃO fica aqui: neste ambiente o proxy injeta o header x-goog-api-key.
Fora dele, exporte GEMINI_API_KEY.
"""
import base64, io, json, os, sys, time, urllib.request, urllib.error, wave
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODELO = os.environ.get("TTS_MODEL", "gemini-3.8-flash-tts")
SR = 24000

def vozes():
    return json.load(open(os.path.join(AQUI, "..", "vozes.json"), encoding="utf-8"))

def tts(texto, voz, estilo="", tentativas=5):
    item = {"type": "text", "text": texto}
    if estilo:
        item["annotations"] = [{"type": "speech_metadata", "style": estilo}]
    body = {"model": MODELO, "input": [{"type": "user_input", "content": [item]}],
            "response_format": {"type": "audio", "mime_type": "audio/l16", "sample_rate": SR},
            "generation_config": {"speech_config": [{"voice": voz}]}}
    h = {"content-type": "application/json", "User-Agent": "canal-religioso/1.0",
         "x-goog-api-key": os.environ.get("GEMINI_API_KEY", "injetada-pelo-proxy")}
    for t in range(tentativas):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), h), timeout=300))
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:400]
            if e.code in (429, 500, 503) and t < tentativas - 1:
                time.sleep(8 * (t + 1)); continue
            raise SystemExit(f"TTS erro {e.code}: {msg}")
    dados = None
    for st in r.get("steps", []):
        for c in st.get("content", []) or []:
            if c.get("type") == "audio" and c.get("data"):
                dados = c["data"]
    if dados is None:
        raise SystemExit("TTS sem áudio na resposta: " + json.dumps(r)[:400])
    return np.frombuffer(base64.b64decode(dados), dtype="<i2").astype(np.float32) / 32768

def aparar(x, lim=0.01, margem=0.04):
    idx = np.where(np.abs(x) > lim)[0]
    if not len(idx): return x
    a = max(idx[0] - int(margem * SR), 0); b = min(idx[-1] + int(margem * SR), len(x))
    return x[a:b]

def main(roteiro, saida):
    rot = json.load(open(roteiro, encoding="utf-8")); V = vozes()
    partes, marcas, t = [], [], float(rot.get("silencio_inicial", 0.15))
    partes.append(np.zeros(int(t * SR), np.float32))
    for i, f in enumerate(rot["falas"]):
        voz = V.get(f.get("voz", "narrador"), {}).get("id", f.get("voz"))
        x = aparar(tts(f["texto"], voz, f.get("estilo", "")))
        marcas.append({"i": i, "inicio": round(t, 3), "fim": round(t + len(x) / SR, 3),
                       "texto": f.get("legenda", f["texto"]), "voz": f.get("voz", "narrador")})
        partes.append(x); t += len(x) / SR
        p = float(f.get("pausa_depois", 0.25)); partes.append(np.zeros(int(p * SR), np.float32)); t += p
        print(f"fala {i}: {len(x)/SR:.2f}s")
    y = np.concatenate(partes)
    y = y / max(1e-6, np.abs(y).max()) * 0.89            # normaliza pico em ~-1 dBFS
    with wave.open(saida, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype("<i2").tobytes())
    json.dump({"duracao": round(t, 3), "falas": marcas}, open(os.path.splitext(saida)[0] + ".json", "w"), ensure_ascii=False, indent=1)
    print(f"ok {saida} ({t:.2f}s)")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
