import json
import os

from playwright.sync_api import sync_playwright

URL = "https://sdmetj.github.io/deep-cart/"
ROOT = os.path.dirname(os.path.abspath(__file__))
DL = os.path.abspath(os.path.join(ROOT, "..", "downloads"))
report = []


def step(name, ok, detail=""):
    report.append({"step": name, "ok": bool(ok), "detail": str(detail)})
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if str(detail) else ""))


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 393, "height": 852},
        screen={"width": 393, "height": 852},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
        locale="ko-KR",
        timezone_id="Asia/Seoul",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
    )
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

    resp = page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(900)
    step("라이브 페이지 200", resp.status == 200, resp.status)
    step("HTTPS", page.url.startswith("https://"), page.url)

    step("시드 2건 렌더", page.locator(".card").count() == 2, page.locator(".card").count())
    step("요약 금액", "117,000" in page.locator("#holdSum").inner_text(), page.locator("#holdSum").inner_text())
    badges = page.locator(".card .badge").all_inner_texts()
    step("D-9 표시", badges.count("D-9") == 2, badges)
    step("가로 넘침 없음", page.evaluate("document.documentElement.scrollWidth <= 393"), page.evaluate("document.documentElement.scrollWidth"))

    assets = page.evaluate("""async () => {
      const list = ['manifest.json','sw.js','icons/icon-192.png','icons/icon-512.png','icons/apple-touch-icon.png','icons/icon-512-maskable.png'];
      const out = {};
      for (const f of list) { const r = await fetch(f, {cache:'no-store'}); out[f] = r.status; }
      return out;
    }""")
    step("정적 자산 200", all(v == 200 for v in assets.values()), json.dumps(assets, ensure_ascii=False))
    man = page.evaluate("fetch('manifest.json').then(r=>r.json())")
    step("manifest 내용", man.get("name") == "깊은 장바구니" and len(man.get("icons", [])) == 3, f"{man.get('name')} / {man.get('theme_color')}")
    step("서비스워커", page.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length)") >= 1, "")

    page.evaluate("document.querySelector('.cta-bar').style.display='none'")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(DL, "deep_cart_main_393.png"), full_page=True)
    step("메인 스크린샷", True, "downloads/deep_cart_main_393.png")
    page.evaluate("document.querySelector('.cta-bar').style.display=''")

    # 방어 → 지킨 돈
    page.locator(".card").first.locator("[data-act=defend]").click()
    page.wait_for_timeout(500)
    step("방어 후 누적", "22,000" in page.locator("#savedSum").inner_text(), page.locator("#savedSum").inner_text())
    page.locator(".tab[data-tab=saved]").click()
    page.wait_for_timeout(500)
    step("지킨 돈 탭", page.locator(".card").count() == 1 and "22,000" in page.locator("#ledger").inner_text(), page.locator("#ledger").inner_text())
    page.evaluate("document.querySelector('.cta-bar').style.display='none'")
    page.evaluate("document.getElementById('toast').classList.remove('show')")
    page.wait_for_timeout(250)
    page.screenshot(path=os.path.join(DL, "deep_cart_saved_393.png"), full_page=True)
    step("지킨 돈 스크린샷", True, "downloads/deep_cart_saved_393.png")
    page.evaluate("document.querySelector('.cta-bar').style.display=''")

    # 새 품목 + 경고 + 탭
    page.locator(".tab[data-tab=holding]").click()
    page.wait_for_timeout(300)
    page.locator("#btnAdd").click()
    page.wait_for_timeout(700)
    page.fill("#fName", "라이브 QA - 노이즈 캔슬링 이어폰")
    page.fill("#fAmount", "6~13만 원대")
    page.wait_for_timeout(200)
    hint = page.locator("#amountHint").inner_text()
    step("범위 금액 계산", "95,000" in hint, hint)
    page.locator("#segPeriod [data-days='7']").click()
    page.locator("#fSubmit").click()
    page.wait_for_timeout(700)
    step("품목 추가", page.locator(".card").count() == 2 and "이어폰" in page.content(), page.locator(".card .badge").all_inner_texts())
    step("7일 기간 D-7", "D-7" in page.locator("#list").inner_text(), page.locator(".card .badge").all_inner_texts())

    page.locator(".card").filter(has_text="이어폰").first.locator("[data-act=buy]").click()
    page.wait_for_timeout(500)
    warn = page.locator("#sheetBody").inner_text()
    step("구매 경고 시트", "아직 D-7 남았어요" in warn and "긴급 해제" in warn, warn.split("\n")[0])
    page.locator("[data-sheet=close]").last.click()
    page.wait_for_timeout(500)
    step("시트 닫힘", not page.locator("#sheet").evaluate("e => e.classList.contains('open')"), "")

    page.locator(".tab[data-tab=bought]").click()
    page.wait_for_timeout(400)
    step("구매함 탭 비어 있음", page.locator(".empty").count() == 1, page.locator(".empty").inner_text().replace("\n", " ")[:40])

    # 영속성
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(700)
    step("새로고침 유지", "22,000" in page.locator("#savedSum").inner_text() and page.locator(".card").count() == 2,
         f"saved={page.locator('#savedSum').inner_text()}, holding={page.locator('.card').count()}")

    # 백업 시트
    page.locator("#btnSettings").click()
    page.wait_for_timeout(600)
    st = page.locator("#sheetBody").inner_text()
    step("백업 시트", "세이브 내보내기" in st and "세이브 불러오기" in st, st.split("\n")[2] if len(st.split("\n")) > 2 else st[:40])
    with page.expect_download() as dl:
        page.locator("[data-sheet=export]").click()
    d = dl.value
    step("JSON 내보내기", d.suggested_filename.endswith(".json"), d.suggested_filename)
    backup = os.path.join(ROOT, "art", "backup_test.json")
    d.save_as(backup)
    payload = json.load(open(backup, encoding="utf-8"))
    step("내보낸 파일 내용", payload.get("app") == "deep-cart" and len(payload.get("items", [])) == 3, len(payload.get("items", [])))
    page.locator("[data-sheet=close]").last.click()
    page.wait_for_timeout(400)

    # 불러오기: 상태를 바꾼 뒤 백업으로 되돌리기
    page.locator(".tab[data-tab=holding]").click()
    page.wait_for_timeout(300)
    page.locator(".card").filter(has_text="게임패드").first.locator("[data-act=defend]").click()
    page.wait_for_timeout(500)
    step("불러오기 전 상태 변경", "117,000" in page.locator("#savedSum").inner_text(), page.locator("#savedSum").inner_text())
    page.locator("#btnSettings").click()
    page.wait_for_timeout(500)
    page.set_input_files("#importFile", backup)
    page.wait_for_timeout(700)
    confirm = page.locator("#sheetBody").inner_text()
    step("불러오기 확인 시트", "3건을 불러올까요?" in confirm, confirm.split("\n")[1] if len(confirm.split("\n")) > 1 else confirm[:40])
    page.locator("[data-sheet=load]").click()
    page.wait_for_timeout(700)
    step("불러오기로 복원", "22,000" in page.locator("#savedSum").inner_text() and page.locator(".card").count() == 2,
         f"saved={page.locator('#savedSum').inner_text()}, holding={page.locator('.card').count()}")

    step("콘솔 에러 0건", len(errors) == 0, errors[:6])
    browser.close()

print("\n" + json.dumps({"total": len(report), "failed": [r for r in report if not r["ok"]]}, ensure_ascii=False, indent=1))
