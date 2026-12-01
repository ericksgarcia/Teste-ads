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
├── videos/                vídeos prontos
├── ferramentas/
│   ├── narrar.py          roteiro → narração (Gemini TTS, tom por fala)
│   ├── montar_video.py    roteiro + narração → vídeo 1080x1920 com legenda karaokê
│   ├── gerar_personagem.py  cria personagem novo no estilo do canal
│   └── recortar_fundo.py  fundo branco → PNG transparente
└── docs/
    ├── retencao.md        playbook de retenção (checklist obrigatório para todo roteiro)
    ├── estilo-visual.md   por que 3D estilizado e as regras visuais
    └── narracao-gemini-tts.md  como controlar tom, ritmo e emoção no TTS
```

## Como produzir um vídeo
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
