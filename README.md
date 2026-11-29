# 깊은 장바구니 (Deep Cart)

인생 룰북 ③ **2주 묵히기**를 그대로 굴리는 미니 웹앱. 사고 싶은 것이 올라오면 바로 결제하지 않고 깊은 물 아래로 내려보내, 14일 동안 가만히 둡니다. 마음이 식으면 **방어**로 넘겨 지킨 돈으로 쌓이고, 14일이 지나도 필요하면 그때 삽니다.

아이폰 사파리에서 **홈 화면에 추가**하면 앱처럼 열립니다 → https://sdmetj.github.io/deep-cart/

## 화면

- **요약** — 묵히는 중인 건수와 예상 금액, 지금까지 지킨 돈 합계
- **묵히는 중** — 등록일·판단일·남은 일수(D-N), 깊이에서 수면으로 올라오는 진행 바
  - 14일 전: `마음 식음 (방어!)` / `구매 결정` → "아직 D-N 남았어요" 안내 후 `14일 더 묵히기` 또는 `그래도 구매(긴급 해제)`
  - 14일 도달: `결정 가능`으로 강조, `마음 식었어요` / `샀어요`
- **지킨 돈 / 구매함** — 방어·구매 기록과 합계
- **백업** — 우측 상단 톱니에서 세이브 JSON 내보내기·불러오기

## 구성

- `index.html` — 앱 전체(HTML/CSS/JS 단일 파일, 외부 CDN 없음)
- `manifest.json`, `icons/` — PWA 메타·아이콘(딥 오션 아트워크)
- `sw.js` — 오프라인 캐시(화면은 네트워크 우선, 캐시 `deep-cart-v1`)
- 데이터는 브라우저 `localStorage`에만 저장 (`deepcart.v1`)
  - `{ app, version, updatedAt, seeded, items: [{ id, name, amount, amountText, memo, period, startsAt, status, extensions[], createdAt, closedAt, urgent }] }`
  - `status`: `holding` | `saved` | `bought`
  - 판단일 = `startsAt` + `period` + Σ`extensions[].days`
  - `amountText`가 있으면 화면엔 그 문구를, 계산엔 `amount`를 씀 (범위 금액은 가운데 값)
- 첫 실행 시 저장소가 비어 있으면 예시 2건을 한 번만 넣음
