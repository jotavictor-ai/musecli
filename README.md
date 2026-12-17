# MuseCLI

**Da primeira imagem ao clipe, sem perder a fila.** CLI independente para operar o Muse Web em conversas secundárias, salvar a mídia pelo menu **Save** e retomar uma produção por cena.

`0.1.0 · experimental · Linux · Python 3.10+ · Chrome`

Não é o Muse Code nem um produto oficial da Meta. Não requer chave de API. Depende da interface web em inglês, das permissões e da franquia da conta. Não garante gratuidade nem mede saldo. Não automatiza pagamentos ou publicação.

## Instalação

Tenha Google Chrome, ambiente gráfico, FFmpeg e ffprobe disponíveis. No Ubuntu, instale `python3-venv` e `ffmpeg` se necessário. Na raiz do clone:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
musecli --version
musecli plan < examples/giz.json
```

O plano é local e não gera mídia. Para conectar, use uma conta autorizada em uma tela privada. Nunca envie credenciais ao terminal ou a um agente.

```bash
musecli login  # entre na janela do Chrome e confirme no terminal
musecli probe  # verifica a presença do compositor sem enviar mensagem
```

## Produção por cena

Revise o JSON e os limites da sua conta. `batch` e `resume` enviam pedidos reais. O padrão é **um novo pedido por execução**. Um pedido ao agente não equivale a um teto de custo.

```bash
musecli batch --limit 1 < examples/giz.json
musecli status estudio01
musecli resume estudio01 --limit 1
musecli fetch estudio01  # só recupera, sem novo pedido
```

```json
{
  "name": "estudio01",
  "shots": [
    {"id":"foto", "type":"image", "prompt":"Kettlebell preto em contraluz âmbar, com a inscrição 24 KG."},
    {"id":"clipe", "type":"video", "from":"foto", "seconds":4, "prompt":"Use a imagem anterior como primeiro quadro. Uma nuvem de magnésio cai sobre a alça."}
  ]
}
```

Use o mesmo JSON ao retomar. O bloco acima é uma versão curta, não substitua o exemplo depois de criar o projeto. Cada cena independente inicia uma conversa secundária. `from` reutiliza a conversa de uma imagem anterior para pedir um clipe; não é injeção determinística de pixels. Um clipe por foto. O agente pode reinterpretar o texto. Conversa separada não implica memória isolada.

- Vertical 9:16. Até 50 cenas por arquivo, uma por vez. Essa é uma restrição do leitor, não um benchmark. Prompt de até 2.000 caracteres. IDs alfanuméricos com `-` ou `_`, começando por letra ou número.
- `seconds`: pedido inteiro de 4 a 30 s, não garantia do modelo. Se vier mais longo, preservamos o original e geramos `.cut.mp4` com o início. Se vier mais curto, a fila para.
- Saídas: `${MUSECLI_HOME:-$HOME/.local/share/musecli}/jobs/<name>/`. O perfil Chrome fica em `profile/` na mesma raiz. Mantenha a pasta privada, fora do Git. Nunca compartilhe perfil, estado, logs, links de sessão ou prompts privados.
- `status` lê o estado local. Saída zero não garante lote completo: confira `shots[].status`. `validado` significa que o arquivo passou por checagens técnicas, não que a direção criativa foi aprovada.
- `incerto`: o processo parou perto do envio. Confira o histórico manualmente. Não renomeie o projeto para tentar de novo. `enviado`: recupere com `fetch`. `baixado`: valide o arquivo. `--wait 300` controla a espera por mídia, não o tempo total do navegador.

## Evidência e limites

O piloto que originou o projeto obteve uma foto WebP de 1152 × 2048 e um MP4 de 704 × 1248, 24 fps, com áudio. O pedido de 4 s retornou 10 s. É um teste de um par, não uma garantia de qualidade, velocidade ou custo. Sem envio de referência local, paralelismo, leitura de cota ou publicação automática nesta versão.

## Desenvolvimento

```bash
python -m unittest discover -s tests -v
```

Os testes locais não fazem login nem geram mídia. Registre falhas sem anexar dados pessoais. Prioridades no [quadro de issues](https://github.com/jotavictor-ai/musecli/issues).
