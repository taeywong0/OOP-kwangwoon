# OOP-kwangwoon 가이드 라인
본 문서는 BusFinder 프로그램의 원활한 개발과 충돌을 방지하기 위한 가이드 문서입니다.

## 개발 순서 (완료되면 체크해주세요)
- [x] 핵심 로직 및 데이터
- [x] 지도 시각화
- [x] 외부 API 연동
- [x] 웹 UX/UI 디자인
- [x] 통합 및 테스트
- [x] 배포

## 파일 관리 (다음을 기준으로 합니다)
폴더 | 파일 | 설명
---|---|---
app | py | 브라우저(PyScript)에서 실행되는 연동 코드 — `external_api.py`(카카오·위치 API), `main.py`(대시보드 연동)
data | csv, 생성 스크립트·생성물 | `busStop.csv`(원본), `build_map_all.py` → `map_all.html`(첫 화면 전체 지도)
pages | html, css, json | `dashboard.html`, `dashboard.css`, `pyscript.json`(PyScript 패키지·파일 설정)
scr | py | 핵심 로직 — `stationmanager.py`(탐색), `show.py`(시각화)
test | 테스트 파일 관리 | 모든 로직 검증·테스트는 이 폴더에서만 수행 (결과물은 `test/output/`, 커밋 제외)

## 데이터 명세
`data/busStop.csv` → `BusStop` 객체 (모든 값은 문자열로 읽고 좌표만 `float` 변환)

| 속성명 | CSV 컬럼 | 데이터 타입 | 설명 |
| :--- | :--- | :--- | :--- |
| `station_no` (정류소 번호) | `정류소번호` | `str` | 각 정류소를 식별하는 고유 관리 번호 |
| `name` (정류소명) | `정류소명` | `str` | 버스 정류소의 공식 명칭 |
| `longitude` (경도) | `X좌표` | `float` | 정류소의 WGS84 경도 좌표 ($\lambda$) |
| `latitude` (위도) | `Y좌표` | `float` | 정류소의 WGS84 위도 좌표 ($\phi$) |
| `node` (노드 ID) | `노드_ID` | `str` | 교통 네트워크 연계용 정류소 노드 식별자 |
| `type` (정류장 유형) | `정류장_유형` | `str` | 일반차로, 마을버스, 중앙차로, 가로변시간/전일, 한강선착장 등 설치 형태 |

## 개발 환경
- Python 3.14, 프로젝트 가상환경 `venv/` 사용
  ```bash
  python -m venv venv
  venv/bin/pip install -r requirements.txt     # folium, matplotlib
  ```
- 로컬 실행·테스트는 항상 `venv/bin/python`으로 실행합니다.
- 브라우저에서는 venv가 아닌 PyScript(Pyodide)가 실행되며, 필요한 패키지와 파일은 `pages/pyscript.json`에 등록합니다. 새 모듈이나 데이터 파일을 추가하면 이 파일에도 추가해야 합니다.

## 테스트
```bash
venv/bin/python test/test.py              # 핵심 로직 + 지도/그래프 생성 → test/output/
venv/bin/python test/dashboard_test.py    # 대시보드 연동 (가짜 pyscript로 브라우저 없이 검증)
```
- `test/api-test.html`: 외부 API(주소 → 좌표, 내 위치, 길찾기) 브라우저 테스트 페이지

## 로컬 실행 (브라우저 확인)
```bash
venv/bin/python -m http.server 5521       # 반드시 저장소 루트에서, 5521 포트
```
- 대시보드: http://localhost:5521/pages/dashboard.html
- API 테스트: http://localhost:5521/test/api-test.html
- 저장소 루트에서 띄워야 `../app/`, `../scr/`, `../data/` 상대 경로가 동작합니다. (VS Code Live Server도 동일)
- 카카오 JavaScript 키는 등록된 도메인에서만 동작하므로 다른 포트를 쓰면 SDK가 401(`domain mismatched`)로 거부됩니다.
- PyScript는 `.py` 파일을 캐시하므로, 수정 후 확인할 때는 개발자 도구(F12) → Network → **Disable cache**를 켜고 새로고침합니다.

## 카카오 API 설정
- [카카오 개발자 콘솔](https://developers.kakao.com) → 앱 설정 → 플랫폼 → Web → 사이트 도메인
  - `https://taeywong0.github.io` (배포)
  - `http://localhost:5521` (로컬)
- 같은 앱에서 **카카오맵 사용 설정**이 켜져 있어야 합니다.
- **JavaScript 키**만 HTML에 사용합니다 (브라우저 공개용 키, 도메인 등록으로 보호). REST API 키·Admin 키는 절대 커밋하지 않습니다.

## 데이터 변경 시
`data/busStop.csv`가 바뀌면 첫 화면 전체 지도를 다시 생성해 함께 커밋합니다.
```bash
venv/bin/python data/build_map_all.py
```

## 배포 (GitHub Pages)
- 저장소 Settings → Pages → Build and deployment
  - Source: `Deploy from a branch`
  - Branch: `main`, 디렉터리 `/(root)`
- `main`에 병합되면 1~2분 후 자동 배포됩니다: https://taeywong0.github.io/OOP-kwangwoon/pages/dashboard.html
- GitHub Pages는 파일을 최대 10분간 캐시하므로, 배포 직후에는 Disable cache 또는 시크릿 창으로 확인합니다.

## Git 규칙
- `main`에 직접 커밋하지 않고 브랜치를 만들어 PR로 병합합니다.
  - `feat/…` 기능 추가, `fix/…` 버그 수정, `refactor/…` 구조 개선, `docs/…` 문서
- 커밋 메시지: `<type>: <변경 요약>` (예: `fix: 주소 검색 콜백 인자 수정`)
- 커밋 제외 대상은 `.gitignore`에 등록되어 있습니다: `__pycache__/`, `venv/`, `test/output/`, `.vscode/`, `.env`
