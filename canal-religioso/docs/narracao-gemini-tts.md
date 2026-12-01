# Narração com Gemini TTS: guia de controle de tom

Resumo da documentação oficial (Google AI Studio, "Text-to-speech generation" e "Voice design", consultadas em dez/2026) aplicada ao canal.

## Modelo
- **`gemini-3.8-flash-tts`** (usado no canal): melhor atuação, mais controle de emoção, mais estável em narração. Suporta Voice design.
- `gemini-3.8-flash-lite-tts`: mais rápido e barato, bom para produzir em volume. Mesmo formato de requisição, então dá para trocar com `TTS_MODEL=gemini-3.8-flash-lite-tts`.
- Português é suportado, e o idioma é detectado sozinho.

## Requisição (API Interactions)
`POST https://generativelanguage.googleapis.com/v1beta/interactions`
```json
{
  "model": "gemini-3.8-flash-tts",
  "input": [{"type": "user_input", "content": [{
    "type": "text",
    "text": "O Senhor é o meu pastor, e NADA me faltará.",
    "annotations": [{"type": "speech_metadata", "style": "calm and warm, speaking at a brisk, flowing pace"}]
  }]}],
  "response_format": {"type": "audio", "mime_type": "audio/l16", "sample_rate": 24000},
  "generation_config": {"speech_config": [{"voice": "voice_spevrq4ilm4m"}]}
}
```
O áudio vem em `steps[].content[]` com `type: "audio"` e `data` em base64. Com `audio/l16`, é PCM 16 bits, mono, 24 kHz, sem cabeçalho, o que facilita juntar as falas. O padrão é WAV com cabeçalho.

Para duas vozes na mesma chamada: `"speech_config": {"speakers": [{"speaker": "Vovó", "voice": "..."}, {"speaker": "Jesus", "voice": "..."}]}`, com uma fala por item e `"speaker"` no `speech_metadata`. O limite é de 2 vozes por chamada, e com vozes de Voice design é preciso fazer uma chamada por fala. A ferramenta `narrar.py` já faz uma chamada por fala.

## As três alavancas de controle
1. **`speech_metadata.style`** (vale para a fala inteira): emoção, ritmo, tom, volume. Curto e em inglês.
   - Ritmo: `"speaking at a brisk, flowing pace"`, `"speaking slowly"`
   - Emoção: `"calm and warm"`, `"deeply moving, quietly confident"`, `"intimate and soft"`, `"joyful and grateful"`
   - Tom e entonação: `"low and soft"`, `"gentle rising inflection"`
   - **Não** coloque idade, gênero ou sotaque no style (isso é da voz), e não escreva parágrafos de direção: a documentação diz que estilos longos fazem a voz "derivar".
2. **Tags inline no texto** (momento exato), em inglês e entre `< >`: `<short pause>`, `<long pause>`, `<breath>`, `<sigh>`, `<chuckle>`, `<laugh>`, `<whispers>`, `<gasp>`, `<sob>`, `<exhales>`. Use pouco: uma ou duas por vídeo.
3. **O próprio texto**: MAIÚSCULA dá ênfase ("NADA me faltará"), reticências dão hesitação, vírgulas e travessões dão respiro. Escreva como se fala ("pra", "escreve amém"), não como se escreve.

## Vozes do canal (`vozes.json`)
- **narrador** (`voice_spevrq4ilm4m`): criada por Voice design. Masculina, 50 anos, grave, serena, "lendo um salmo à luz de vela".
- **vovo_rosa** (`voice_ovmhlrjl6tuu`): criada por Voice design. Avó do interior de SP, aconchegante, levemente rouca. É a anfitriã.
- Personagens: vozes prontas da biblioteca em pt-BR (107 opções, `GET /v1beta/voices?language_code=pt-BR`).

As vozes desenhadas ficam salvas no **projeto do Google ligado à chave da API**, por 1 ano desde o último uso. **Se a chave mudar para outro projeto, esses IDs deixam de existir.** Nesse caso, recrie as vozes com o `prompt` que está em `vozes.json` (`POST /v1beta/voices`, `type: "prompted"`, `store: true`) e atualize os IDs.

## Lições do piloto (Salmo 23)
- A voz do narrador é naturalmente lenta (cerca de 2 palavras por segundo). Com `"natural pace"`, o roteiro deu 27 s. Com `"speaking at a brisk, flowing pace"`, deu 20,9 s, sem perder a calma.
- Orçamento de texto: **~45 a 50 palavras para 20 s** com essa voz.
- `"almost whispering, slow"` no gancho deixou uma frase de 7 s. Gancho tem que ser falado rápido.
