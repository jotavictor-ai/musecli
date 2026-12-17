import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import sys
from contextlib import ExitStack
from pathlib import Path
from subprocess import SubprocessError

from playwright.sync_api import Error as BrowserError

from .queueweb import check, fetch, media, save, start
from .web import BASE, Web


def valid(v):
    if not isinstance(v, str) or not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,63}", v):
        raise ValueError("ID inválido")
    return v


def validate(spec):
    if (
        set(spec) != {"name", "shots"}
        or not isinstance(spec["shots"], list)
        or not 1 <= len(spec["shots"]) <= 50
    ):
        raise ValueError("Use name e shots (1 a 50)")
    valid(spec["name"])
    ids = set()
    parents = set()
    photos = set()
    for s in spec["shots"]:
        name = valid(s["id"])
        kind = s["type"]
        prompt = s["prompt"]
        if (
            name in ids
            or kind not in ["image", "video"]
            or not isinstance(prompt, str)
            or not 1 <= len(prompt.strip()) <= 2000
        ):
            raise ValueError("Cena inválida ou repetida: " + name)
        ids.add(name)
        allowed = {"id", "prompt", "type"}
        if kind == "image":
            photos.add(name)
        else:
            allowed.update(["seconds", "from"])
            if type(s.get("seconds")) is not int or not 4 <= s["seconds"] <= 30:
                raise ValueError("Duração de 4 a 30 segundos")
            if "from" in s:
                if s["from"] not in photos or s["from"] in parents:
                    raise ValueError("from exige uma foto anterior exclusiva")
                parents.add(s["from"])
        if set(s) - allowed:
            raise ValueError("Opções não suportadas: " + str(set(s) - allowed))
    return spec


def report(x):
    print(
        json.dumps(
            {
                "name": x["spec"]["name"],
                "shots": [
                    {
                        k: v
                        for k, v in x["items"]
                        .get(s["id"], {"status": "pendente"})
                        .items()
                        if k in ("file", "elapsed", "status", "meta", "cut", "cut_meta")
                    }
                    | {"id": s["id"]}
                    for s in x["spec"]["shots"]
                ],
            },
            ensure_ascii=False,
        )
    )


def main():
    a = argparse.ArgumentParser(
        prog="musecli",
        description="Muse Web, fila vertical em conversas secundárias. Entrada JSON via stdin para plan e batch.",
    )
    a.add_argument("--version", action="version", version="musecli 0.1.1")
    a.add_argument(
        "--profile", help="Perfil local separado, por exemplo pessoal ou trabalho"
    )
    a.add_argument(
        "cmd", choices=["login", "probe", "plan", "batch", "status", "resume", "fetch"]
    )
    a.add_argument("job", nargs="?")
    a.add_argument(
        "--limit", type=int, default=1, help="Máximo de novos pedidos nesta execução"
    )
    a.add_argument("--wait", type=int, default=300)
    args = a.parse_args()
    job = spec = None
    cmd = args.cmd
    if args.profile is not None:
        valid(args.profile)
    if cmd in ("plan", "batch", "login", "probe") and args.job is not None:
        raise ValueError(
            "Argumento inesperado: use --profile NOME para escolher a conta local"
        )
    if not 1 <= args.limit <= 50 or not 1 <= args.wait <= 600:
        raise ValueError("Limite ou espera inválidos")
    if cmd in ("batch", "plan"):
        spec = validate(json.load(sys.stdin))
        job = spec["name"]
        if cmd == "plan":
            print(
                json.dumps(
                    {
                        "name": job,
                        "requests": len(spec["shots"]),
                        "seconds": sum(s.get("seconds", 0) for s in spec["shots"]),
                        "send": False,
                    }
                )
            )
            return
    elif cmd not in ("probe", "login"):
        job = valid(args.job)
    os.umask(0o077)
    home = (
        Path(os.environ.get("MUSECLI_HOME") or Path.home() / ".local/share/musecli")
        .expanduser()
        .resolve()
    )
    folders = [home]
    if args.profile is not None:
        folders.extend([home / "profiles", home / "profiles" / args.profile])
        home = folders[-1]
    for folder in [*folders, home / "jobs", home / "profile"]:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = folder.stat()
        if folder.is_symlink() or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError(
                "Escolha um MUSECLI_HOME privado, do seu usuário e com permissão 700"
            )
    os.chdir(home)
    with open("jobs/.lock", "a") as lock:
        return run_locked(lock, cmd, args, job, spec)


def run_locked(lock, cmd, args, job, spec):
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if cmd == "login":
        if not sys.stdin.isatty():
            raise ValueError(
                "Execute musecli login em um terminal interativo com tela gráfica"
            )
        with Web() as w:
            w.p.goto(BASE, wait_until="domcontentloaded", timeout=45000)
            input("Entre pelo Chrome. Pressione Enter no terminal após concluir. ")
            w.open("/thread/new")
            print("Sessão confirmada.")
        return
    if cmd == "probe":
        with Web() as w:
            w.open("/thread/new")
            print('{"side_chat":true,"sent":false}')
        return
    d = Path("jobs") / job
    f = d / "state.json"
    if f.exists():
        x = json.loads(f.read_text())
        validate(x["spec"])
        if cmd == "batch" and x["spec"] != spec:
            raise ValueError("Projeto existente com conteúdo diferente")
    elif cmd == "batch":
        d.mkdir()
        x = {"spec": spec, "items": {}}
        save(f, x)
    else:
        raise ValueError("Projeto inexistente")
    if cmd == "status":
        report(x)
        return
    if not all(shutil.which(k) for k in ("ffmpeg", "ffprobe")):
        raise RuntimeError("Instale FFmpeg e ffprobe antes de gerar")
    with ExitStack() as stack:
        w = None
        sent = 0
        for s in x["spec"]["shots"]:
            i = s["id"]
            row = x["items"].get(i)
            prev = x["items"].get(s.get("from"))
            if row and row["status"] == "incerto":
                raise RuntimeError(
                    "Envio incerto: conferir histórico manualmente, não reenviar"
                )
            if row and row["status"] == "validado":
                file = d / row["file"]
                if (
                    file.exists()
                    and hashlib.sha256(file.read_bytes()).hexdigest()
                    == row["meta"]["sha256"]
                ):
                    if "cut" in row and (
                        not (d / row["cut"]).exists()
                        or hashlib.sha256((d / row["cut"]).read_bytes()).hexdigest()
                        != row["cut_meta"]["sha256"]
                    ):
                        check(s, f, x)
                    continue
                row["status"] = "enviado"
                save(f, x)
            if row and row["status"] == "baixado" and (d / row["file"]).exists():
                check(s, f, x)
                continue
            if not row and (cmd == "fetch" or sent >= args.limit):
                break
            if not w:
                w = stack.enter_context(Web())
            if not row:
                x.pop("thread", None)
                if "from" in s:
                    if not prev or prev["status"] != "validado":
                        raise RuntimeError("Referência não validada")
                    x["thread"] = prev["thread"]
                    w.open(x["thread"])
                    if (
                        media(w.p, "image").count() != 1
                        or media(w.p, "video").count()
                        or not w.p.get_by_text(prev["message"], exact=False).count()
                    ):
                        raise RuntimeError("Conversa divergente")
                start(w, s, f, x)
                sent += 1
                row = x["items"][i]
            x["thread"] = row["thread"]
            fetch(w, s, f, x, args.wait)
    report(x)


def entry():
    try:
        main()
    except BlockingIOError:
        sys.exit("Perfil ocupado, nenhum novo envio")
    except (
        EOFError,
        OSError,
        RuntimeError,
        ValueError,
        KeyError,
        TypeError,
        SubprocessError,
        BrowserError,
    ) as e:
        sys.exit((str(e).splitlines() or [type(e).__name__])[0][:250])
