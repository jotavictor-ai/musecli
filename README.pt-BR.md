[![MuseCLI](docs/cover.jpg)](https://jotavictor-ai.github.io/musecli/)

[English](README.md) · [Demonstração](https://jotavictor-ai.github.io/musecli/) · [MIT](LICENSE)

# MuseCLI

**Da primeira imagem ao clipe, sem perder a fila.** CLI independente para operar o Muse Web em conversas secundárias, salvar a mídia pelo menu **Save** e retomar uma produção por cena.

`0.2.0 · experimental · Linux / macOS / Windows · Python 3.10+ · Chrome`

Não é o Muse Code nem um produto oficial da Meta. Não requer chave de API. Requer a interface web em inglês. Não automatiza pagamentos nem publicações.

> [!IMPORTANT]
> **Geração em lote não significa geração ilimitada.** Seu plano no Muse define quais recursos você pode usar e quanto pode gerar. O MuseCLI não aumenta sua cota nem mostra quanto ainda resta.
>
> No nosso teste, o Muse informou que atingimos o limite semanal de vídeos, mas ainda conseguimos gerar imagens. Antes de iniciar um lote grande, confira seu plano no Muse e teste com uma única solicitação usando `--limit 1`.

## Sua conta, seu computador

O projeto inclui apenas código e exemplos. Cada pessoa entra na **própria conta** em `https://muse.ai/` na janela do Chrome aberta pelo CLI. A sessão persiste no computador onde você executa o comando. Não envie senhas, códigos ou cookies ao mantenedor. Os pedidos vão ao Muse da sua conta, não a um servidor do projeto. É necessário que a sua conta já ofereça criação de mídia e conversas secundárias.

## Instalação

Atalho, num ambiente virtual com Git instalado: `python -m pip install git+https://github.com/jotavictor-ai/musecli.git@v0.2.0`. Para obter também os exemplos, siga os passos abaixo. No Windows use `py -m venv .venv`, `.venv\Scripts\Activate.ps1` e `--file examples/giz.json` em vez de redirecionar com `<`.

Tenha Google Chrome, ambiente gráfico, FFmpeg e ffprobe disponíveis. No Ubuntu, instale `python3-venv` e `ffmpeg` se necessário. Em um terminal do seu usuário, sem `sudo`:

```bash
git clone https://github.com/jotavictor-ai/musecli.git
cd musecli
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

Durante `musecli login`, conclua o login e a verificação na janela aberta, espere o chat carregar e só então pressione Enter **no terminal**. O `probe` confirma acesso ao chat, não a cota. Se a sessão expirar, faça login novamente. Para sair da conta, use a opção de saída do próprio Muse na janela de login.

### Mais de uma conta no mesmo computador

Use um nome diferente por conta e repita o mesmo `--profile` em cada comando. O nome é um apelido local, não valida a identidade da Meta. Confira a conta no navegador antes de enviar. Sem o argumento, usa-se o perfil padrão.

```bash
musecli login --profile pessoal
musecli probe --profile pessoal
musecli batch --profile pessoal --limit 1 < examples/giz.json
musecli status --profile pessoal estudio01
musecli resume --profile pessoal estudio01 --limit 1
```

Cada perfil nomeado tem seu próprio `profile/` e `jobs/` em `~/.local/share/musecli/profiles/<nome>/`. Para pessoas diferentes na mesma máquina, use usuários separados do sistema: apelidos separam filas, mas não impedem a leitura por quem tem acesso ao mesmo usuário. Não use diretório compartilhado. Um projeto executado em outro perfil pode gerar de novo. Use apenas arquivos JSON que você revisou, pois as instruções são enviadas ao agente da sua conta.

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

- Vertical 9:16. Até 50 cenas por arquivo, uma por vez por padrão. Essa é uma restrição do leitor, não um benchmark. Prompt de até 2.000 caracteres. IDs alfanuméricos com `-` ou `_`, começando por letra ou número.
- `seconds`: pedido inteiro de 4 a 30 s, não garantia do modelo. Se vier mais longo, preservamos o original e geramos `.cut.mp4` com o início. Se vier mais curto, a fila para.
- Saídas: `${MUSECLI_HOME:-$HOME/.local/share/musecli}/jobs/<name>/`. O perfil Chrome fica em `profile/` na mesma raiz. Mantenha a pasta privada, fora do Git. Nunca compartilhe perfil, estado, logs, links de sessão ou prompts privados.
- `status` lê o estado local. Saída zero não garante lote completo: confira `shots[].status`. `validado` significa que o arquivo passou por checagens técnicas, não que a direção criativa foi aprovada.
- `incerto`: o processo parou perto do envio. Confira o histórico manualmente. Não renomeie o projeto para tentar de novo. `enviado`: recupere com `fetch`. `baixado`: valide o arquivo. `--wait 300` controla a espera por mídia, não o tempo total do navegador.

## Evidência e limites

O piloto que originou o projeto obteve uma foto WebP de 1152 × 2048 e um MP4 de 704 × 1248, 24 fps, com áudio. O pedido de 4 s retornou 10 s. É um teste de um par, não uma garantia de qualidade, velocidade ou custo. Sem medidor de cota ou publicação automática. Testes de instalação e fila nos três sistemas; navegador autenticado validado no Linux.

## Referência, paralelismo e MCP

Adicione `"ref":"foto.jpg"` à cena e use `musecli batch --file cenas.json --ref-dir ./referencias`. PNG, JPG ou WebP de até 20 MB. Sem caminhos dentro do JSON. Nunca combine `ref` e `from` na mesma cena. O arquivo é enviado à Meta. Na retomada, repita a pasta para referências pendentes.

`--parallel 2 --limit 2` permite duas solicitações independentes em andamento. A fila espera pela foto antes de iniciar o clipe que depende dela. Não garante ganho de velocidade. Se a cota acabar, pare e confira o histórico antes de retomar.

`python -m pip install ".[mcp]"` habilita `musecli-mcp` via stdio. Sem permissão de geração, expõe `plan`, `status` e `probe`. Defina `MUSECLI_PROFILE` para escolher o perfil e `MUSECLI_ALLOW_GENERATION=1` somente em clientes confiáveis com aprovação por pedido. O MCP não envia referências locais. Veja configuração no [README em inglês](README.md#mcp).

## Desenvolvimento

```bash
python -m unittest discover -s tests -v
```

Os testes locais não fazem login nem geram mídia. Registre falhas sem anexar dados pessoais. Prioridades no [quadro de issues](https://github.com/jotavictor-ai/musecli/issues).