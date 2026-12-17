"""Render social/card.html to social/today.png (1080x1350).

Run from the repo root:  python3 social/render.py
Needs Playwright and a Chrome/Chromium binary. Google Fonts may be blocked in the
build environment; if so, fonts are taken from npm @fontsource packages.
"""
import http.server, os, shutil, socketserver, subprocess, sys, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = "/tmp/ledeoff-fonts"


def ensure_fonts():
    base = os.path.join(FONTS, "node_modules/@fontsource")
    if not os.path.isdir(os.path.join(base, "anton")):
        os.makedirs(FONTS, exist_ok=True)
        subprocess.run(["npm", "i", "-s", "--prefix", FONTS, "@fontsource/anton", "@fontsource/inter"],
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    css = ["@font-face{font-family:'Anton';src:url('/f/anton/files/anton-latin-400-normal.woff2')}"]
    for w in (500, 600, 700, 800):
        css.append(f"@font-face{{font-family:'Inter';font-weight:{w};src:url('/f/inter/files/inter-latin-{w}-normal.woff2')}}")
    return base, "\n".join(css)


def chrome():
    for p in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if os.path.exists(p):
            return p
    return shutil.which("google-chrome") or shutil.which("chromium")


def main():
    base, css = ensure_fonts()
    os.chdir(ROOT)
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=ROOT, **k)
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as srv:
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            exe = chrome()
            b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
            pg = b.new_page(viewport={"width": 1080, "height": 1350})
            pg.route("**/fonts.googleapis.com/**", lambda r: r.fulfill(body=css, content_type="text/css"))
            pg.route("**/f/**", lambda r: r.fulfill(path=os.path.join(base, r.request.url.split("/f/")[1])))
            pg.goto(f"http://127.0.0.1:{port}/social/card.html", wait_until="load")
            pg.wait_for_selector("body[data-ready='1']", timeout=15000)
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(400)
            pg.screenshot(path=os.path.join(ROOT, "social/today.png"))
            b.close()
        srv.shutdown()
    print("wrote social/today.png")


if __name__ == "__main__":
    sys.exit(main())
