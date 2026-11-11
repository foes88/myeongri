"""브라우저 통합 테스트 fixture. 마커 browser; playwright/chromium 이 없으면 skip. 로컬 127.0.0.1 서버만 사용한다."""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]
WEB = BACKEND.parent / "web"
OUT = BACKEND / "data_private" / "browser"   # 스크린샷·결과(gitignored)

try:
    from playwright.sync_api import sync_playwright
except Exception:  # pragma: no cover
    sync_playwright = None


def pytest_configure(config):
    config.addinivalue_line("markers", "browser: 실제 브라우저(Playwright) 테스트 — 기본 실행에서는 -m browser 로만 선택")


def pytest_collection_modifyitems(config, items):
    if "browser" in (config.getoption("-m") or ""):
        return
    skip = pytest.mark.skip(reason="브라우저 테스트: python -m pytest -m browser tests/browser (playwright+chromium 필요)")
    for it in items:
        if "browser" in it.keywords:
            it.add_marker(skip)


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def wait_http(url, timeout=40):
    t = time.time()
    while time.time() - t < timeout:
        try:
            urllib.request.urlopen(url, timeout=2)
            return
        except Exception as e:
            if getattr(e, "code", None):
                return
            time.sleep(0.4)
    raise RuntimeError(f"서버 시작 실패: {url}")


class Env:
    pass


@pytest.fixture(scope="session")
def env(tmp_path_factory):
    if sync_playwright is None:
        pytest.skip("playwright 미설치")
    e = Env()
    e.api_port, e.web_port = free_port(), free_port()
    e.api, e.web = f"http://127.0.0.1:{e.api_port}", f"http://127.0.0.1:{e.web_port}"
    e.consult_dir = tmp_path_factory.mktemp("consult")
    envv = dict(os.environ, CONSULT_DIR=str(e.consult_dir), CORS_ORIGINS=e.web, PYTHONIOENCODING="utf-8")
    e.p_api = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(e.api_port), "--host", "127.0.0.1", "--log-level", "warning"],
                               cwd=BACKEND, env=envv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import re as _re
    import shutil
    live = tmp_path_factory.mktemp("live_web") / "web"
    shutil.copytree(WEB, live, ignore=shutil.ignore_patterns("src"))
    cf = live / "consult.html"
    cf.write_text(_re.sub(r'name="mingli-mode" content="[a-z-]+"', 'name="mingli-mode" content="live"', cf.read_text(encoding="utf-8")), encoding="utf-8")  # 라이브(저장형 상담) 모드로 검증
    e.p_web = subprocess.Popen([sys.executable, "-m", "http.server", str(e.web_port), "--bind", "127.0.0.1", "--directory", str(live)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_http(e.api + "/api/v1/health")
        wait_http(e.web + "/consult.html")
        yield e
    finally:
        for p in (e.p_api, e.p_web):
            p.terminate()
            try:
                p.wait(timeout=10)
            except Exception:
                p.kill()


@pytest.fixture(scope="session")
def browser():
    if sync_playwright is None:
        pytest.skip("playwright 미설치")
    pw = sync_playwright().start()
    try:
        b = pw.chromium.launch()
    except Exception as ex:
        pw.stop()
        pytest.skip(f"chromium 실행 불가: {ex}")
    yield b
    b.close()
    pw.stop()


class Session:
    def __init__(self, page, env):
        self.page, self.env = page, env
        self.console, self.requests = [], []
        page.on("console", lambda m: self.console.append(m.text))
        page.on("pageerror", lambda e: self.console.append("PAGEERROR " + str(e)))
        page.on("request", lambda r: self.requests.append((r.method, r.url, r.post_data)))

    def open(self, api=None):
        self.page.goto(self.env.web + "/consult.html")
        self.page.fill("#api", api or self.env.api)

    def fill_birth(self, date="1984-06-15", time_="10:00", gender="male", cal="solar", leap="false", prof="standard"):  # 가상 입력
        p = self.page
        p.fill("#date", date)
        p.fill("#time", time_)
        p.select_option("#gender", gender)
        open_adv(p)
        p.select_option("#cal", cal)
        p.select_option("#leap", leap)
        p.select_option("#prof", prof)

    def set_domains(self, doms):
        for cb in self.page.query_selector_all("#doms input"):
            want = cb.get_attribute("value") in doms
            if cb.is_checked() != want:
                cb.set_checked(want)

    def start(self):
        if self.page.locator("#formbar").is_visible():  # v6.9: 분석 후 입력란이 접혀 있으면 펼친다
            self.page.click("#formedit")
        self.page.click("#f button[type=submit]")
        self.page.wait_for_selector("#session:not([hidden])", timeout=60000)


@pytest.fixture()
def sess(browser, env):
    ctx = browser.new_context(viewport={"width": 1100, "height": 900})
    page = ctx.new_page()
    s = Session(page, env)
    yield s
    ctx.close()


@pytest.fixture(scope="session")
def results():
    r = {}
    yield r
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "browser_results.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")


def expanded_text(page, sel):
    """접힌 상세(details)를 모두 펼친 뒤 텍스트를 읽는다. 접힌 영역은 inner_text 에 보이지 않으므로 상세 내용을 검사할 때만 쓴다."""
    page.evaluate("s => document.querySelectorAll(s + ' details').forEach(d => d.open = true)", sel)
    return page.inner_text(sel)


def show_form(page):
    """분석 후 접힌 입력란을 다시 연다(이미 열려 있으면 아무 것도 하지 않음)."""
    if page.locator("#dash-edit").count() and page.locator("#dash-edit").is_visible():   # v10.1: 대시보드 컨트롤 바의 '입력 수정'
        page.click("#dash-edit")
    elif page.locator("#formbar").is_visible():
        page.click("#formedit")


REPORT_ORDER = ["유리하게 읽히는 조건", "주의하거나 상반되는 조건", "관심 분야별 핵심 요약", "더 자세히 살펴볼 내용"]


def assert_report_order(page):
    """v6.9 첫 화면 순서: 핵심 해석(또는 기간 핵심 흐름) → 유리 조건 → 주의 조건 → 분야별 요약 → 더 자세히. 상세 접힘 영역은 기본으로 닫혀 있다."""
    heads = [t.strip() for t in page.eval_on_selector_all("#report h2, #report h3, #report h4", "els=>els.map(e=>e.textContent)")]
    first = next(i for i, t in enumerate(heads) if t in ("핵심 해석", "기간 핵심 흐름"))
    pos = [first] + [heads.index(t) for t in REPORT_ORDER]
    assert pos == sorted(pos), heads
    assert page.locator("#more details.fold[open]").count() == 0
    assert page.locator("#more details.fold").count() == 10


OPEN_ADV = "(()=>{const a=document.getElementById('adv');if(a)a.open=true})()"


def open_adv(page):
    """고급 옵션(시간 보정·해설의 깊이)은 기본으로 접혀 있다. 해당 입력을 다루는 테스트에서만 연다."""
    page.evaluate(OPEN_ADV)


import re as _re

JARGON_RE = _re.compile(r"\[?[A-Z]\d?-[A-Z0-9-]*\d{3}\]?|claim|지장간|십성|식상|재성|관성|인성|비겁|격국|용신|통근|득령|투간|생극제화|식상생재|재생관|관인상생|살인상생|상관견관|군겁쟁재|대운|세운|원국|천간|(?:^|[\s(·])지지|암장|궁위|월주|연주|일주|시주|[\u4e00-\u9fff]")


def assert_verdict_layout(page):
    """v10.1 결과 화면: 컨트롤 바 → 핵심 결론이 먼저 보이고, 근거·조건은 접혀 있으며, 사용자 문장에 전문 용어·규칙 번호·한자가 없다(내 사주 표는 접힌 영역)."""
    page.wait_for_selector("#verdict .dash-conclusion .concl-text, #verdict .verdict-a, #verdict .vperiod")
    assert page.locator("#more").count() == 0 and page.locator("#keypoints").count() == 0
    assert page.locator("#status details").count() == 1 and page.evaluate("document.querySelector('#status details').open") is False
    assert page.locator("#verdict .dash-conclusion details[open]:not(.hero-more)").count() == 0   # v12: 연도 풀이에서는 해의 전체 해석(.hero-more)을 접지 않는다
    # v12: '내 사주(네 기둥)' 표와 글자 풀이(.basis-saju)는 한자를 보이는 구역이다(기존 '계산 상태' 표 예외와 같은 원칙). 그 밖의 문장에는 한자·전문 용어가 없어야 한다
    txt = page.evaluate("(()=>{const v=document.getElementById('verdict').cloneNode(true);v.querySelectorAll('.basis-saju').forEach(e=>e.remove());return v.textContent+document.getElementById('cover').textContent})()")
    bad = JARGON_RE.findall(txt)
    assert not bad, bad[:5]
    first_h = page.evaluate("document.querySelector('#verdict h2').textContent")
    assert first_h and "핵심 해석" not in first_h


def open_year(page):
    """v12 2단계: 결과의 첫 화면은 '홈'이다. 연도 풀이 화면의 요소(변화·분야·월별 등)를 보는 점검은 여기서 연도 풀이로 들어간다."""
    page.wait_for_selector("#dash[data-view]", state="attached", timeout=60000)
    if page.evaluate("document.getElementById('dash').dataset.view") == "home":
        page.click("#dash-open-year")
    page.wait_for_function("document.getElementById('dash').dataset.view==='year'")
