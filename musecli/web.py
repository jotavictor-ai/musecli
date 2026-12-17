import re
from pathlib import Path

from playwright.sync_api import TimeoutError as BrowserTimeout
from playwright.sync_api import sync_playwright

BASE = "https://muse.ai"


class Web:
    def __enter__(self):
        self.w = sync_playwright().start()
        self.c = self.w.chromium.launch_persistent_context(
            str(Path("profile").resolve()),
            channel="chrome",
            locale="en-US",
            headless=False,
            viewport={"width": 1440, "height": 900},
            accept_downloads=True,
        )
        self.p = self.c.pages[0]
        self.p.set_default_timeout(12000)
        return self

    def __exit__(self, *a):
        self.c.close()
        self.w.stop()

    def open(self, path):
        if not re.fullmatch(r"/thread/[a-zA-Z0-9_-]+", path):
            raise ValueError("Apenas conversas secundárias")
        p = self.p
        p.goto(BASE + path, wait_until="domcontentloaded", timeout=45000)
        try:
            p.get_by_role("button", name="New side chat", exact=True).wait_for()
            self.box = p.locator("textarea[aria-label=Message]:visible")
            self.box.wait_for()
        except BrowserTimeout as exc:
            raise RuntimeError(
                "Sessão ou conversa secundária indisponível. Rode musecli login com o mesmo --profile e confira se a interface está em inglês."
            ) from exc
        p.wait_for_timeout(1300)
        if p.url != BASE + path:
            raise RuntimeError("Não é a conversa secundária solicitada")

    def send(self, path, text):
        p = self.p
        if self.box.input_value():
            raise RuntimeError("rascunho presente")
        self.box.fill(text)
        b = p.get_by_role("button", name="Send", exact=True)
        b.wait_for()
        if p.url != BASE + path or self.box.input_value() != text:
            raise RuntimeError("destino ou texto divergente")
        b.click()
        if path == "/thread/new":
            p.wait_for_url(
                re.compile(r"^https://muse[.]ai/thread/(?!new$)[a-zA-Z0-9_-]+$"),
                timeout=20000,
            )
        return p.evaluate("location.pathname")
