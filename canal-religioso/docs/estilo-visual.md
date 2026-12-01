# Estilo visual do canal: por que 3D estilizado

## Decisão: 3D estilizado de animação (tipo filme de animação), quente e acolhedor

Comparei as três opções para um canal de histórias bíblicas curtas e salmos no TikTok:

| Estilo | A favor | Contra |
|---|---|---|
| **Realista / cinematográfico** | Impacto "épico" | O rosto de Jesus realista divide o público e gera comentários negativos. É difícil manter o mesmo rosto entre vídeos, e mãos e rostos com defeito ficam muito visíveis. Também concorre com milhares de canais iguais. |
| **Cartoon 2D chapado** | Barato e fofo | Parece infantil demais para adultos (o maior público do nicho é 30+), tem menos emoção e é mais difícil de animar com IA sem tremer. |
| **3D estilizado (escolhido)** | Agrada crianças, pais e avós. Expressões emocionais fortes, consistência fácil entre vídeos, os modelos de vídeo (Wan) animam esse estilo muito bem e fica com cara de marca | É preciso cuidar para não ficar "fofo demais" nos temas sérios: use luz e cor para dar peso |

Também combina com os produtos que você já vende (as imagens de Jesus e Maria), o que abre espaço para divulgação cruzada no futuro.

## Regras para manter a identidade
1. **Sempre** gerar cenas novas passando o `fundo_branco.png` do personagem como referência.
2. Paleta base: tons quentes (dourado, creme, terracota). O azul-noturno fica reservado para momentos de "vale", dor e medo, e o contraste devolve a luz no clímax.
3. Luz: principal quente vinda de cima à esquerda e contraluz suave. A "luz de Deus" vem sempre de cima.
4. Vídeo vertical 1080×1920. Texto **fora** das zonas cobertas pelo TikTok: deixe livres os 300 px de baixo (descrição) e os 140 px da direita (botões).
5. Fonte única: Inter ExtraBold, branca com contorno escuro. A palavra falada fica em amarelo `#FFD54A`.
6. Selo do formato no topo ("SALMO DO DIA • 23", "HISTÓRIA • PARTE 1"), sempre no mesmo lugar.

## Prompt de estilo (fixo)
Está em `personagens/estilo_prompt.txt`. Não altere: qualquer mudança quebra a consistência com os personagens já gerados.
