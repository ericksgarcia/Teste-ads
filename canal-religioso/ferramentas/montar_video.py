#!/usr/bin/env python3
"""Monta o vídeo vertical (1080x1920, 30 fps) a partir do roteiro + narração.

Uso: python3 montar_video.py roteiros/001-salmo-23.json audio/001-salmo-23.wav videos/001-salmo-23.mp4

Camadas (de trás para frente):
  1. Fundo: imagem de cena (roteiro["cenas"]) OU céu procedural que muda de "clima"
     conforme a narração (aurora / vale / luz / convite), com raios de luz.
  2. Partículas de luz subindo devagar.
  3. Personagem recortado (personagens/<nome>/transparente.png) com zoom lento e balanço.
  4. Gancho em texto grande nos primeiros segundos + selo do formato.
  5. Legenda palavra a palavra (karaokê) com a palavra falada destacada.
  6. Barra de progresso fina no topo (mostra que o vídeo é curto: segura o espectador).
Áudio: narração + trilha ambiente gerada aqui (acordes suaves, sem direitos autorais).
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
AMARELO, BRANCO = (255, 213, 74), (255, 255, 255)

# paletas (topo, base) do céu procedural
CLIMAS = {
    "aurora":  ((255, 233, 196), (236, 160, 112)),
    "vale":    ((34, 44, 82), (14, 18, 36)),
    "luz":     ((255, 250, 232), (255, 208, 132)),
    "convite": ((255, 226, 186), (230, 146, 110)),
}

# ---------------------------------------------------------------- utilidades
def lerp(a, b, t): return a + (b - a) * t
def suave(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)

def ler_wav(p):
    with wave.open(p) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    return x, sr

def trilha(dur, sr=24000, seed=3):
    """Pad ambiente: I - vi - IV - I em Lá maior, senóides com leve chorus e envelope suave."""
    t = np.arange(int(dur * sr)) / sr
    acordes = [[220.0, 277.18, 329.63, 440.0], [185.0, 220.0, 277.18, 369.99],
               [146.83, 220.0, 293.66, 369.99], [220.0, 277.18, 329.63, 554.37]]
    seg = dur / len(acordes); y = np.zeros_like(t)
    for i, ac in enumerate(acordes):
        c = (i + 0.5) * seg
        env = np.clip(1 - np.abs(t - c) / (seg * 0.95), 0, 1) ** 0.8
        for f in ac:
            for d in (-0.6, 0.6):
                y += env * (np.sin(2 * np.pi * (f + d) * t) + 0.25 * np.sin(2 * np.pi * 2 * (f + d) * t)) / 10
    y *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t + 1)  # respiração lenta
    fade = np.minimum(1, np.minimum(t / 1.2, (dur - t) / 1.5))
    return (y * fade).astype(np.float32)

def fonte(tam): return ImageFont.truetype(F_BOLD, tam)

def emoji_img(ch, alt):
    f = ImageFont.truetype(F_EMOJI, 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox()); return im.resize((int(im.width * alt / im.height), alt))

def eh_emoji(s): return any(ord(c) > 0x2600 for c in s)

# ---------------------------------------------------------------- fundo
def ceu(paleta_topo, paleta_base, t):
    g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None] ** 0.9
    a = np.array(paleta_topo, np.float32); b = np.array(paleta_base, np.float32)
    img = np.repeat(a * (1 - g) + b * g, W, axis=1)
    return img

def raios(t, intensidade):
    yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
    cx, cy = W * 0.5, -H * 0.12
    ang = np.arctan2(yy - cy, xx - cx); dist = np.hypot(yy - cy, xx - cx)
    m = (0.5 + 0.5 * np.sin(ang * 22 + t * 0.25)) ** 6 * np.exp(-dist / (H * 0.75))
    m = np.kron(m, np.ones((4, 4), np.float32))[:H, :W]
    return m[..., None] * intensidade

class Particulas:
    def __init__(self, n=70, seed=7):
        r = np.random.default_rng(seed)
        self.x = r.uniform(0, W, n); self.y = r.uniform(0, H, n)
        self.r = r.uniform(3, 14, n); self.v = r.uniform(12, 45, n); self.f = r.uniform(0, 6.28, n)
    def desenhar(self, base, t, cor, alfa):
        camada = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(camada)
        for x, y, r, v, f in zip(self.x, self.y, self.r, self.v, self.f):
            yy = (y - v * t) % (H + 40) - 20; xx = x + 18 * math.sin(t * 0.6 + f)
            b = int(255 * alfa * (0.55 + 0.45 * math.sin(t * 1.3 + f)))
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=tuple(int(c * b / 255) for c in cor))
        camada = camada.filter(ImageFilter.GaussianBlur(3))
        return np.minimum(255, base + np.asarray(camada, np.float32))

# ---------------------------------------------------------------- legendas
def palavras_com_tempo(falas):
    out = []
    for f in falas:
        ws = f["texto"].split(); pesos = [len(w) + 2 for w in ws]; tot = sum(pesos)
        ini, fim = f["inicio"], f["fim"]; acc = ini
        for w, p in zip(ws, pesos):
            d = (fim - ini) * p / tot; out.append({"w": w, "a": acc, "b": acc + d, "fala": f["i"]}); acc += d
    return out

def blocos(pals, max_chars=22):
    """Agrupa as palavras em blocos de no máximo 2 linhas curtas, sem cruzar falas."""
    res, cur = [], []
    for p in pals:
        txt = " ".join(x["w"] for x in cur + [p])
        quebra = cur and (p["fala"] != cur[-1]["fala"] or len(txt) > max_chars * 2 or cur[-1]["w"][-1] in ".…!?,")
        if quebra: res.append(cur); cur = []
        cur.append(p)
    if cur: res.append(cur)
    return res

def render_bloco(bl, t, y_centro, tam=82):
    f = fonte(tam); img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    linhas, cur = [], []
    for p in bl:
        if cur and d.textlength(" ".join(x["w"] for x in cur + [p]), font=f) > W * 0.82:
            linhas.append(cur); cur = []
        cur.append(p)
    linhas.append(cur)
    lh = int(tam * 1.22); y = y_centro - lh * len(linhas) / 2
    # pop-in do bloco
    for ln in linhas:
        larg = sum(d.textlength(p["w"] + " ", font=f) if not eh_emoji(p["w"]) else tam * 1.1 for p in ln)
        x = (W - larg) / 2
        for p in ln:
            ativo = p["a"] <= t < p["b"] + 0.05
            if eh_emoji(p["w"]):
                e = emoji_img(p["w"], int(tam * 0.95)); img.alpha_composite(e, (int(x), int(y + tam * 0.1))); x += tam * 1.1; continue
            cor = AMARELO if ativo else BRANCO
            d.text((x, y), p["w"], font=f, fill=cor, stroke_width=7, stroke_fill=(20, 16, 12))
            x += d.textlength(p["w"] + " ", font=f)
        y += lh
    return img

def texto_centro(txt, y, tam, cor=BRANCO, fundo=None):
    f = fonte(tam); img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    linhas = txt.split("\n"); lh = int(tam * (1.55 if fundo else 1.2))
    for i, l in enumerate(linhas):
        w = d.textlength(l, font=f); x = (W - w) / 2; yy = y + i * lh
        if fundo:
            d.rounded_rectangle((x - 28, yy - 14, x + w + 28, yy + tam + 22), radius=26, fill=fundo)
            d.text((x, yy), l, font=f, fill=cor)
        else:
            d.text((x, yy), l, font=f, fill=cor, stroke_width=8, stroke_fill=(20, 16, 12))
    return img

# ---------------------------------------------------------------- clipes de IA
class Clipe:
    """Clipe de cena gerado pelo Wan (quadros PNG a 16 fps) → interpolado a 30 fps e ampliado para 1080x1920."""
    def __init__(self, pasta_quadros, cache):
        self.mp4 = cache
        if not os.path.exists(cache):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "16", "-i", os.path.join(pasta_quadros, "%03d.png"),
                            "-vf", f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale={W}:{H}:flags=lanczos,unsharp=5:5:0.5",
                            "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", cache], check=True)
        import cv2; self.cap = cv2.VideoCapture(cache); self.n = -1; self.ultimo = None
    def quadro(self, i):
        while self.n < i:
            ok, f = self.cap.read()
            if not ok: break
            self.ultimo = f[:, :, ::-1].astype(np.float32); self.n += 1
        return self.ultimo

# ---------------------------------------------------------------- principal
def main(roteiro, audio, saida):
    rot = json.load(open(roteiro, encoding="utf-8"))
    marcas = json.load(open(os.path.splitext(audio)[0] + ".json", encoding="utf-8"))
    falas = marcas["falas"]
    for f, r in zip(falas, rot["falas"]): f["texto"] = r.get("legenda", r["texto"])
    voz, sr = ler_wav(audio)
    dur = len(voz) / sr + float(rot.get("cauda", 0.6)); N = int(dur * FPS)

    # climas por tempo: roteiro["climas"] = [[t, "aurora"], ...]; padrão baseado nas falas
    climas = rot.get("climas") or [[0, "aurora"], [falas[-1]["inicio"], "convite"]]
    def paleta(t):
        ks = [(k[0], CLIMAS[k[1]]) for k in climas]
        for (t0, p0), (t1, p1) in zip(ks, ks[1:]):
            if t < t1:
                a = suave((t - (t1 - 0.8)) / 0.8)
                return tuple(tuple(lerp(c0, c1, a) for c0, c1 in zip(x0, x1)) for x0, x1 in zip(p0, p1))
        return ks[-1][1]
    def claridade(t):
        topo = paleta(t)[0]; return (0.299 * topo[0] + 0.587 * topo[1] + 0.114 * topo[2]) / 255

    pers = Image.open(os.path.join(RAIZ, "personagens", rot["personagem"], "transparente.png")).convert("RGBA")
    alt_p = int(H * 0.62); pers = pers.resize((int(pers.width * alt_p / pers.height), alt_p), Image.LANCZOS)
    brilho = pers.split()[3].filter(ImageFilter.GaussianBlur(40))

    cenas = [(c["inicio"], Image.open(os.path.join(RAIZ, c["imagem"])).convert("RGB")) for c in rot.get("cenas", [])]
    clipes = []
    if rot.get("cenas_ia") and rot.get("usar_clipes", True):
        pasta = os.path.join(RAIZ, "cenas", rot["id"])
        for c in rot["cenas_ia"]:
            clipes.append([c["inicio"], Clipe(os.path.join(pasta, c["id"]), os.path.join(pasta, c["id"] + "_30fps.mp4"))])
    XF = 0.3  # crossfade entre cenas (s)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    VINHETA = 1 - 0.38 * np.clip(1 - yy / 0.55, 0, 1) ** 1.5   # escurece o topo, onde ficam legenda e selo
    part = Particulas(); pals = palavras_com_tempo(falas); bls = blocos(pals)
    gancho = rot.get("texto_gancho_tela", ""); selo = rot.get("selo", "")
    t_gancho = float(rot.get("duracao_gancho", 2.6))

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", saida + ".video.mp4"], stdin=subprocess.PIPE)
    for n in range(N):
        t = n / FPS
        if clipes:
            k = max([i for i, (t0, _) in enumerate(clipes) if t0 <= t] or [0])
            t0, cl = clipes[k]; base = cl.quadro(max(0, int((t - t0) * FPS)))
            if k + 1 < len(clipes) and t > clipes[k + 1][0] - XF:
                t1, cl2 = clipes[k + 1]; a = suave((t - (t1 - XF)) / XF)
                base = base * (1 - a) + cl2.quadro(0) * a
            base = base * VINHETA
        elif cenas:
            idx = max(i for i, (t0, _) in enumerate(cenas) if t0 <= t) if any(t0 <= t for t0, _ in cenas) else 0
            t0 = cenas[idx][0]; nxt = cenas[idx + 1][0] if idx + 1 < len(cenas) else dur
            z = 1.04 + 0.08 * (t - t0) / max(0.1, nxt - t0)
            im = cenas[idx][1]; sw, sh = im.size; s = max(W / sw, H / sh) * z
            im2 = im.resize((int(sw * s), int(sh * s)), Image.LANCZOS); x0 = (im2.width - W) // 2; y0 = (im2.height - H) // 2
            base = np.asarray(im2.crop((x0, y0, x0 + W, y0 + H)), np.float32)
        else:
            top, bot = paleta(t); base = ceu(top, bot, t)
            base = np.minimum(255, base + raios(t, 70 * claridade(t)))
        cl = claridade(t)
        if not clipes:
            base = part.desenhar(base, t, (255, 236, 190) if cl > 0.5 else (170, 190, 255), 0.35 + 0.3 * cl)
        quadro = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
        if not cenas and not clipes:
            # personagem: zoom lento + balanço, iluminado pelo clima
            z = 1.0 + 0.06 * t / dur; pw, ph = int(pers.width * z), int(pers.height * z)
            p2 = pers.resize((pw, ph), Image.BILINEAR); g2 = brilho.resize((pw, ph), Image.BILINEAR)
            dy = int(10 * math.sin(t * 1.1)); x = (W - pw) // 2; y = H - ph + int(ph * 0.04) + dy
            fator = 0.55 + 0.45 * cl
            if fator < 0.98:
                r, g, b, a = p2.split()
                r, g, b = [c.point(lambda v, k=fator: int(v * k)) for c in (r, g, b)]; p2 = Image.merge("RGBA", (r, g, b, a))
            halo = Image.new("RGBA", (pw, ph), (255, 240, 200, 0)); halo.putalpha(g2.point(lambda v: int(v * 0.55 * cl)))
            quadro.alpha_composite(halo, (x, y)); quadro.alpha_composite(p2, (x, y))
        # gancho
        if gancho and t < t_gancho:
            a = suave(t / 0.25) * (1 - suave((t - (t_gancho - 0.3)) / 0.3))
            g = texto_centro(gancho, 250, 74, cor=(25, 20, 15), fundo=(255, 255, 255, 240))
            g.putalpha(g.split()[3].point(lambda v: int(v * a))); quadro.alpha_composite(g)
        elif selo:
            quadro.alpha_composite(texto_centro(selo, 230, 46, cor=(25, 20, 15), fundo=(255, 255, 255, 225)))
        # legenda
        for bl in bls:
            if bl[0]["a"] - 0.05 <= t < bl[-1]["b"] + 0.25:
                quadro.alpha_composite(render_bloco(bl, t, int(H * 0.30) + 90)); break
        # barra de progresso
        d = ImageDraw.Draw(quadro); d.rectangle((0, 0, int(W * t / dur), 10), fill=(255, 213, 74, 255))
        enc.stdin.write(quadro.convert("RGB").tobytes())
    enc.stdin.close(); enc.wait()

    # áudio: narração + trilha
    pad = trilha(dur, sr); y = np.zeros(len(pad), np.float32); y[:len(voz)] += voz
    y += pad * float(rot.get("volume_trilha", 0.10)); y = y / max(1e-6, np.abs(y).max()) * 0.92
    with wave.open(saida + ".audio.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", saida + ".video.mp4", "-i", saida + ".audio.wav", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-ar", "44100", "-shortest", "-movflags", "+faststart", saida], check=True)
    os.remove(saida + ".video.mp4"); os.remove(saida + ".audio.wav")
    print("ok", saida, f"{dur:.1f}s")

if __name__ == "__main__":
    main(*sys.argv[1:4])
