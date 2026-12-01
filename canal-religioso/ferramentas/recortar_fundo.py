#!/usr/bin/env python3
"""Remove o fundo branco liso de um personagem e salva PNG transparente.

Uso: python3 recortar_fundo.py entrada.png saida.png [--tol 14]

Como funciona: preenche a partir das bordas da imagem todos os pixels quase
brancos conectados ao fundo, usando os contornos (Canny) como barreira para
não invadir roupas brancas. Depois suaviza a borda do alfa e remove o halo
branco (des-multiplica a cor contra o branco).
"""
import argparse, cv2, numpy as np

def recortar(img, tol=14, margem=24):
    h, w = img.shape[:2]
    f = img.astype(np.float32)
    dist = (255 - f).max(axis=2)                      # 0 = branco puro
    quase_branco = (dist < tol).astype(np.uint8)
    bordas = cv2.Canny(cv2.GaussianBlur(img, (3, 3), 0), 20, 60)
    barreira = cv2.dilate(bordas, np.ones((3, 3), np.uint8)) > 0
    livre = (quase_branco > 0) & (~barreira)
    # flood fill a partir de todas as bordas
    m = np.zeros((h + 2, w + 2), np.uint8)
    m[1:-1, 1:-1] = (~livre).astype(np.uint8)        # 1 = bloqueado
    fundo = np.zeros((h, w), np.uint8)
    seeds = [(x, 0) for x in range(0, w, 7)] + [(x, h - 1) for x in range(0, w, 7)] + \
            [(0, y) for y in range(0, h, 7)] + [(w - 1, y) for y in range(0, h, 7)]
    tmp = np.zeros((h, w), np.uint8)
    for (x, y) in seeds:
        if livre[y, x] and fundo[y, x] == 0:
            mm = m.copy()
            cv2.floodFill(tmp, mm, (x, y), 255, flags=4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
            fundo |= (mm[1:-1, 1:-1] == 255).astype(np.uint8)
    # a barreira de bordas que fica entre o fundo e a figura também é fundo se for quase branca
    fundo = cv2.morphologyEx(fundo, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    viz = cv2.dilate(fundo, np.ones((5, 5), np.uint8)) > 0
    fundo = np.where(viz & (dist < tol * 2.2), 1, fundo).astype(np.uint8)
    # sombra de contato sob os pés: cinza claro e pouco saturado, conectado ao fundo, só na faixa de baixo
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    ys = np.where(fundo.min(axis=1) == 0)[0]
    if len(ys):
        ytop, ybot = ys.min(), ys.max()
        faixa = int(ytop + (ybot - ytop) * 0.90)
        sombra = (dist < 70) & (hsv[..., 1] < 40)
        sombra[:faixa] = False
        for _ in range(40):
            cresce = cv2.dilate(fundo, np.ones((3, 3), np.uint8)).astype(bool) & sombra & (fundo == 0)
            if not cresce.any(): break
            fundo[cresce] = 1
        # bolsões de fundo presos entre as pernas/pés (branco puro, faixa inferior da figura)
        faixa2 = int(ytop + (ybot - ytop) * 0.72)
        puro = ((dist < 9) & (fundo == 0)).astype(np.uint8)
        puro[:faixa2] = 0
        n, lab, st, _ = cv2.connectedComponentsWithStats(puro, 8)
        for k in range(1, n):
            if st[k, cv2.CC_STAT_AREA] > 150:
                comp = (lab == k).astype(np.uint8)
                comp = cv2.dilate(comp, np.ones((5, 5), np.uint8)) & ((dist < 40) | (comp > 0)).astype(np.uint8)
                fundo[comp > 0] = 1
    fundo = cv2.dilate(fundo, np.ones((3, 3), np.uint8))   # come 1 px da borda: tira o halo branco
    alfa = (1 - fundo).astype(np.float32)
    alfa = cv2.GaussianBlur(alfa, (0, 0), 0.9)
    # des-multiplicação contra branco para tirar o halo
    a = np.clip(alfa, 1e-3, 1)[..., None]
    cor = np.clip((f - (1 - a) * 255) / a, 0, 255)
    rgba = np.dstack([cor.astype(np.uint8), (alfa * 255).astype(np.uint8)])
    ys, xs = np.where(alfa > 0.02)
    y0, y1 = max(ys.min() - margem, 0), min(ys.max() + margem, h)
    x0, x1 = max(xs.min() - margem, 0), min(xs.max() + margem, w)
    return rgba[y0:y1, x0:x1]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("saida"); ap.add_argument("--tol", type=float, default=14)
    a = ap.parse_args()
    img = cv2.imread(a.entrada, cv2.IMREAD_COLOR)
    cv2.imwrite(a.saida, recortar(img, a.tol))
    print("ok", a.saida)
