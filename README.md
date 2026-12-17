[![MuseCLI: From prompt to video, right in your terminal](docs/cover.jpg)](https://jotavictor-ai.github.io/musecli/)

# MuseCLI

[Watch the demo](https://jotavictor-ai.github.io/musecli/) · [Português](README.pt-BR.md) · [MIT](LICENSE) · [Issues](https://github.com/jotavictor-ai/musecli/issues)

Give Muse Web a shot list. Get a folder of original images, clips and checksums. Each independent shot uses a side chat. Resume a queue without repeating verified requests.

**Independent, experimental software.** Not affiliated with Meta or Muse Code. You need your own account with access to media generation and side chats. No API key or shared account. Your browser sends prompts and attachments to Muse. Muse terms apply.

> [!IMPORTANT]
> **Batch generation is not unlimited generation.** Your Muse plan determines which features you can use and how much you can generate. MuseCLI cannot increase your quota or check how much remains.
>
> In our test, Muse reported a weekly video limit while image generation still worked. Before starting a large batch, check your plan in Muse and try one request with `--limit 1`.

## Installation

Use Python 3.10+, Git, **Google Chrome** with a graphical desktop, FFmpeg and ffprobe on PATH. Use the English Muse interface. From an activated virtual environment:

```bash
python -m pip install git+https://github.com/jotavictor-ai/musecli.git@v0.2.0
```

Or clone for the included example:

```bash
git clone https://github.com/jotavictor-ai/musecli.git
cd musecli
python -m venv .venv
# Linux or macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install .
musecli plan --file examples/giz.json
```

Use `python3` or `py` to create the environment if needed. CLI and queue checks run on Linux, macOS and Windows. Live generation has been exercised on Linux, not every account, locale or OS.

## First render

```bash
musecli login
musecli probe
musecli batch --file examples/giz.json --limit 2
musecli status estudio01
```

Sign in directly on **muse.ai** in the Chrome window. Wait for chat to load, then press Enter in the terminal. `probe` checks the composer without sending a prompt. `batch` and `resume` submit real requests. Review the file first. `--limit` defaults to one new request per run, not one billable generation.

[![Example still](docs/still.jpg)](https://jotavictor-ai.github.io/musecli/)

[View the four-second MP4 preview](docs/demo.mp4) · [Original shot list](examples/giz.json)

The pilot produced a 1152 × 2048 WebP and a 704 × 1248 H.264 clip with audio. The request was for four seconds. Muse returned ten. The CLI kept the original and made a shorter local cut. This page shows a reduced, muted preview.

## Your own project

Save this as `shots.json`:

```json
{"name":"noir","shots":[
  {"id":"key","type":"image","prompt":"A black perfume bottle on a mirror in amber light."},
  {"id":"film","type":"video","from":"key","seconds":10,"prompt":"Animate the last image. A slow orbit, light moving through mist."}
]}
```

- `musecli plan --file shots.json` validates locally. Up to 50 shots, 2,000 characters each. Vertical 9:16. The model may reinterpret prompts.
- `musecli batch --file shots.json --limit 2` runs the pair. `from` reuses the previous image chat, not a guaranteed first-frame lock. One child per image. Requested duration: 4 to 30 seconds. Short results stop the queue.
- For local input, add `"ref":"bottle.png"` to a shot and pass `--ref-dir ./refs`. Only use files you can share. One PNG, JPEG or WebP up to 20 MB, no paths or symlinks. Do not mix `ref` and `from`. Repeat the flag when resuming pending uploads.
- `--parallel 2 --limit 2` allows two independent requests in flight. Default is sequential. Dependent clips wait for the parent. This does not override quotas or guarantee faster service.
- `musecli fetch noir` checks past requests without submitting new ones. `musecli resume noir` may send a pending request. Do not rename jobs to retry. If the result is ambiguous (`incerto`), inspect the side chat manually. A successful exit can include pending shots. Inspect `shots[].status`: `validado` means technically verified, not creatively approved.

## Privacy and profiles

Keep `~/.local/share/musecli/` private. Jobs live in `jobs/<name>` and the Chrome session lives under `profile/`. Override the root with `MUSECLI_HOME`. On Unix the directory must be owner-only (0700). On Windows use your private user folder. Use separate OS accounts for different people. Never commit or send profile folders, cookies, credentials, state files or private logs.

For multiple accounts, use `--profile work` consistently on login, probe, batch, resume and status. Each alias has separate storage under `profiles/<alias>/`. Aliases are not identity checks. Check the account before submitting. The same job name under another profile can generate again.

## MCP

From the clone, run `python -m pip install ".[mcp]"`. Configure a local stdio client with the absolute path to the installed executable:

```json
{"mcpServers":{"musecli":{"command":"/absolute/path/to/musecli-mcp"}}}
```

Tools: `plan`, `status`, `probe`. Set `MUSECLI_PROFILE` to select a named account. `generate` is disabled unless the server starts with `MUSECLI_ALLOW_GENERATION=1`. Only enable it in a trusted client with per-request approval. One new request per call. No local uploads over MCP.

## Development

`python -m unittest discover -s tests -v` runs offline checks without a Muse login. Never paste personal information into an issue. The MIT license covers the software, not third-party services.
