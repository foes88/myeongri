"""시안 스크린샷: python shoot.py a  → shots/a_{home,life,daeun,year}_{1440,360}.png (합성 데이터만)"""
import sys, pathlib
from playwright.sync_api import sync_playwright
name = sys.argv[1]
views = {"home": "#/home", "life": "#/life", "daeun": "#/daeun/4", "year": "#/year/2026"}
out = pathlib.Path(__file__).parent / "shots"; out.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((1440, 900), (360, 780)):
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        for k, hsh in views.items():
            hsh2 = hsh + "/e" if (name == "c" and k == "year" and w == 1440) else hsh
            pg.goto(f"http://127.0.0.1:8790/{name}.html{hsh2}"); pg.reload(); pg.wait_for_timeout(500)
            full = "--full" in sys.argv
            pg.screenshot(path=str(out / f"{name}_{k}_{w}.png"), full_page=full)
            ov = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            if ov > 0: print(f"WARN {name} {k} {w}: 가로 넘침 {ov}px")
        if errs: print("ERR", set(errs))
        pg.close()
    b.close()
