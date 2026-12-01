# Personagens fixos do canal

Cada personagem tem uma pasta com:
- `fundo_branco.png`: original em fundo branco liso. Use como **referência** ao gerar cenas novas, para manter rosto e roupa.
- `transparente.png`: recortado, sem fundo. Use como **sobreposição** direta no vídeo.

Todos foram gerados com o mesmo prompt de estilo (`estilo_prompt.txt`), e o **Jesus é a âncora de estilo**: ele entra como imagem de referência em todo personagem novo. Assim todos ficam no mesmo universo visual. Para criar um novo personagem:

```bash
python3 ferramentas/gerar_personagem.py moises "Moses, a wise elderly man around 80, long white wavy hair and a long white beard, ..."
```

| Pasta | Personagem | Visual fixo (não mudar) | Voz (vozes.json) |
|---|---|---|---|
| `jesus/` | Jesus | Cabelo castanho ondulado na altura dos ombros, barba curta, túnica de linho clara, faixa vermelha no ombro, sandálias | `jesus` |
| `maria/` | Maria | Véu branco, manto azul-claro, vestido creme, mãos unidas no peito | `maria` |
| `jose/` | José | Cabelo escuro cacheado, barba cheia, túnica marrom de lã, cinto trançado, bolsa de ferramentas | `jose` |
| `davi/` | Davi (jovem pastor, autor dos Salmos) | Cabelo ruivo cacheado, sardas, colete de pele de ovelha, funda na cintura, lira na mão | `davi` |

## Ainda por gerar (o crédito do Replicate acabou no meio)
Os prompts já estão prontos em `pendentes.json`. Com crédito, gere cada um com `gerar_personagem.py`:
- **moises**: idoso, barba branca longa, manto vermelho-terra, cajado
- **pedro**: pescador forte, barba grisalha, túnica azul-acinzentada, rede no ombro
- **anjo**: figura jovem e luminosa, cabelo dourado, manto branco e dourado, asas
- **vovo_rosa**: anfitriã do canal, avó brasileira de óculos dourados, cardigã lilás, Bíblia no peito

A Vovó Rosa é importante: um rosto e uma voz fixos que abrem os vídeos criam reconhecimento e fazem o público voltar.
