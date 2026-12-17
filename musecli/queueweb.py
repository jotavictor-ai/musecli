import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from .web import BASE


def save(path, x):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(x, ensure_ascii=False, indent=2))
    tmp.replace(path)


def message(s):
    kind = (
        "imagem com Muse Image 2"
        if s["type"] == "image"
        else f"vídeo de {s['seconds']} segundos com Muse Video 2"
    )
    return (
        f"Teste criativo MuseCLI. Gere aqui exatamente 1 {kind}, vertical 9:16, usando apenas a ferramenta nativa do Muse e a franquia disponível. Sem compras, API externa, handoff, publicação ou novas tentativas. Se não puder, informe o impedimento. Entregue o arquivo original para download neste chat. Direção: "
        + s["prompt"]
    )


def start(w, s, f, x, ref=None):
    path = x.get("thread", "/thread/new")
    w.open(path)
    if ref:
        w.attach(path, ref)
    msg = message(s)
    row = {"status": "incerto", "start": time.time(), "message": msg}
    x["items"][s["id"]] = row
    save(f, x)
    x["thread"] = w.send(path, msg)
    row["thread"] = x["thread"]
    row["status"] = "enviado"
    save(f, x)
    print("enviado", s["id"], flush=True, file=sys.stderr)
    w.p.wait_for_timeout(2500)


def media(p, kind):
    return p.locator('[data-hatch-thread-media][aria-label*="' + kind + '" i]')


def verify(path):
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_name,codec_type,width,height,r_frame_rate:format=duration,format_name",
            "-of",
            "json",
            str(path),
        ]
    )
    meta = json.loads(raw)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"],
        check=True,
    )
    return dict(
        meta,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        bytes=path.stat().st_size,
    )


def fetch(w, s, f, x, timeout):
    row = x["items"][s["id"]]
    p = w.p
    path = x["thread"]
    kind = s["type"]
    w.open(path)
    if not p.get_by_text(row["message"], exact=False).count():
        raise RuntimeError("Pedido não identificado. Sem reenvio.")
    end = time.monotonic() + timeout
    m = media(p, kind)
    while not m.count() and time.monotonic() < end:
        p.wait_for_timeout(1700)

    if m.count() != 1 or p.url != BASE + path:
        raise RuntimeError(
            "Mídia não identificada de forma única; retomar depois, sem reenvio"
        )
    m.click()
    p.locator("nav[aria-label=Media]").wait_for(state="attached")
    p.locator('[aria-label="More options"]:visible').last.click()
    with p.expect_download(timeout=45000) as dl:
        p.get_by_role("menuitem", name="Save", exact=True).click()
    file = dl.value
    ext = Path(file.suggested_filename).suffix.lower()
    print("formato", ext, flush=True, file=sys.stderr)
    if ext not in (
        [".jpg", ".jpeg", ".png", ".webp"]
        if kind == "image"
        else [".mp4", ".mov", ".webm"]
    ):
        raise RuntimeError("Formato inesperado")
    dest = f.parent / (s["id"] + ext)
    file.save_as(str(dest))
    row.update(file=dest.name, status="baixado")
    save(f, x)
    check(s, f, x)


def check(s, f, x):
    row = x["items"][s["id"]]
    data = verify(f.parent / row["file"])
    v = next(i for i in data["streams"] if i["codec_type"] == "video")
    row.update(meta=data, elapsed=round(time.time() - row["start"], 1))
    save(f, x)
    if abs(v["width"] / v["height"] - 9 / 16) > 0.015 or v["height"] < 1000:
        raise RuntimeError("Tamanho fora do esperado")
    if s["type"] == "video":
        dur = float(data["format"]["duration"])
        n = s["seconds"]
        if dur < n - 0.1:
            raise RuntimeError("Clipe curto demais, sem reenvio")
        if dur > n + 0.1:
            cut = f.parent / (s["id"] + ".cut.mp4")
            tmp = cut.with_suffix(".tmp.mp4")
            subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-loglevel",
                    "error",
                    "-y",
                    "-i",
                    str(f.parent / row["file"]),
                    "-t",
                    str(n),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "slow",
                    "-crf",
                    "14",
                    "-af",
                    f"afade=t=out:st={n - 0.18}:d=0.18",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-movflags",
                    "+faststart",
                    str(tmp),
                ],
                check=True,
            )
            result = verify(tmp)
            if abs(float(result["format"]["duration"]) - n) > 0.08:
                raise RuntimeError("Corte inválido")
            tmp.replace(cut)
            row.update(cut=cut.name, cut_meta=result)

    row["status"] = "validado"
    save(f, x)
    print(row["file"], flush=True, file=sys.stderr)
