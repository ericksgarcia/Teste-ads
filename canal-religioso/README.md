# Canal religioso: base de produção (TikTok)

Vídeos verticais de ~20 s: salmos do dia, histórias bíblicas curtas, orações e curiosidades.

## Estrutura
```
canal-religioso/
├── personagens/           personagens fixos (fundo branco + PNG transparente), reutilizados sempre
│   ├── estilo_prompt.txt  prompt de estilo fixo (não mudar)
│   └── pendentes.json     prompts dos personagens que faltam gerar
├── vozes.json             vozes de cada personagem (Gemini TTS)
├── roteiros/              um JSON por vídeo (falas, tom, legenda, gancho, climas)
├── audio/                 narração gerada (.wav) + tempos de cada fala (.json)
├── cenas/                 imagens e clipes animados de cada vídeo (cenas/<id>/)
├── videos/                vídeos prontos
├── ferramentas/
│   ├── narrar.py          roteiro → narração (Gemini TTS, tom por fala)
│   ├── montar_video.py    roteiro + narração → vídeo 1080x1920 com legenda karaokê
│   ├── gpu_cenas.py       cenas com IA na 4090: imagem (Qwen-Image-Edit) + movimento (Wan 2.2)
│   ├── gerar_personagem.py  cria personagem novo no estilo do canal
│   └── recortar_fundo.py  fundo branco → PNG transparente
└── docs/
    ├── retencao.md        playbook de retenção (checklist obrigatório para todo roteiro)
    ├── estilo-visual.md   por que 3D estilizado e as regras visuais
    └── narracao-gemini-tts.md  como controlar tom, ritmo e emoção no TTS
```

## Fluxo de produção
O movimento é gerado por IA numa **RTX 4090 no RunPod**; a edição (voz, texto, montagem) roda aqui, com a GPU já desligada.

1. **Roteiro** (`roteiros/NNN-nome.json`): falas com tom, legenda, gancho e `cenas_ia` (uma cena por trecho da narração, com o prompt da imagem, o prompt do movimento e os personagens de referência). Siga o checklist de `docs/retencao.md`.
2. **Narração**: `python3 ferramentas/narrar.py roteiros/NNN.json audio/NNN.wav`. Ajuste o `inicio` de cada cena com os tempos de `audio/NNN.json`.
3. **Cenas na GPU**: ligue o pod e rode `python3 ferramentas/gpu_cenas.py roteiros/NNN.json https://<pod>-8188.proxy.runpod.net`.
   - **Imagem**: Qwen-Image-Edit 2509 com os personagens de `personagens/` como referência. Cerca de 15 s por cena.
   - **Movimento**: Wan 2.2 14B I2V (fp8 + lightx2v, 4 passos). Cerca de 2,5 min para 4 s e 4,5 min para 6 s.
   - Refaça só uma cena com `... imagens s4_comigo` ou `... videos s4_comigo`.
4. **Desligue o pod.**
5. **Montagem**: `python3 ferramentas/montar_video.py roteiros/NNN.json audio/NNN.wav videos/NNN.mp4`. Cerca de 5 min e sem GPU: interpola para 30 fps, aplica legenda karaokê, gancho, selo, barra de progresso, voz e trilha.

Custo do piloto (Salmo 23, 5 cenas): uns 25 min de 4090, cerca de $0,40.

## Como produzir um vídeo (sem GPU, versão simples)
1. Escreva o roteiro em `roteiros/NNN-nome.json`, seguindo o checklist de `docs/retencao.md`. Use o `001-salmo-23.json` como modelo.
2. Gere a narração:
   ```bash
   python3 ferramentas/narrar.py roteiros/NNN-nome.json audio/NNN-nome.wav
   ```
   Confira a duração no fim. Se passar de 22 s, corte texto.
3. Ajuste `climas` no roteiro com os tempos de `audio/NNN-nome.json`, para mudar a cor no momento certo.
4. Monte o vídeo (cerca de 2 min de render):
   ```bash
   python3 ferramentas/montar_video.py roteiros/NNN-nome.json audio/NNN-nome.wav videos/NNN-nome.mp4
   ```
5. Opcional: com `"cenas": [{"inicio": 0, "imagem": "cenas/xxx.png"}, ...]` no roteiro, o fundo passa a ser uma imagem de cena gerada por IA com zoom lento, no lugar do céu procedural.

## Chaves e serviços
- **Gemini TTS**: a chave é injetada pelo proxy deste ambiente e nunca fica nos arquivos. Fora dele, use `GEMINI_API_KEY`.
- **Replicate** (personagens e cenas): idem, com `REPLICATE_API_TOKEN`.
