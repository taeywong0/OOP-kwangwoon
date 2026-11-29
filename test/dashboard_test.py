"""app/main.py 대시보드 연동 테스트 (브라우저 없이 venv에서 실행).

가짜 pyscript 모듈(DOM, 카카오 SDK, geolocation)을 주입하고
pages/pyscript.json의 파일 배치를 임시 폴더에 재현한 뒤 app/main.py를 실행한다.
실행: venv/bin/python test/dashboard_test.py
결과 HTML: test/output/dashboard_*.html
"""

import json
import os
import runpy
import shutil
import sys
import tempfile
import types
from pathlib import Path

sys.dont_write_bytecode = True

TEST_DIR = Path(__file__).resolve().parent
ROOT = TEST_DIR.parent
PAGES = ROOT / "pages"
OUTPUT = TEST_DIR / "output"
OUTPUT.mkdir(exist_ok=True)


# ---------------- 가짜 브라우저 객체 ----------------
class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Element:
    def __init__(self, element_id="", tag="div"):
        self.id, self.tag = element_id, tag
        self.textContent = self.innerHTML = self.className = self.srcdoc = self.title = ""
        self.value = ""
        self.disabled = True
        self.children, self.listeners = [], {}

    def addEventListener(self, name, fn):
        self.listeners[name] = fn

    def appendChild(self, child):
        self.children.append(child)

    def fire(self, name, event=None):
        self.listeners[name](event or Obj(key=""))


class Document:
    def __init__(self):
        self.elements = {}

    def getElementById(self, element_id):
        return self.elements.setdefault(element_id, Element(element_id))

    def createElement(self, tag):
        return Element(tag=tag)


class Proxy:
    def __init__(self, fn):
        self.fn = fn

    def __call__(self, *args):
        return self.fn(*args)

    def destroy(self):
        pass


GEO_RESULTS = {  # 카카오 주소 검색 응답 흉내
    "서울특별시 중구 세종대로 110": [Obj(y="37.5663", x="126.9779", address_name="서울 중구 태평로1가 31")],
}

PLACE_RESULTS = {  # 카카오 키워드(장소명) 검색 응답 흉내
    "광운대학교": [Obj(
        y="37.6194", x="127.0598",
        place_name="광운대학교",
        road_address_name="서울 노원구 광운로 20",
        address_name="서울 노원구 월계동 447-1",
    )],
}


class Geocoder:
    def addressSearch(self, address, callback):
        found = GEO_RESULTS.get(address, [])
        callback(found, "OK" if found else "ZERO_RESULT", Obj())  # 실제 SDK처럼 3개 인자


class Places:
    def keywordSearch(self, keyword, callback):
        found = PLACE_RESULTS.get(keyword, [])
        callback(found, "OK" if found else "ZERO_RESULT", Obj())


position = {"ok": True}


def get_current_position(success, error, options):
    if position["ok"]:  # 광운대 새빛관
        success(Obj(coords=Obj(latitude=37.619774, longitude=127.060926)))
    else:
        error(Obj(message="User denied Geolocation"))


document = Document()
document.getElementById("mode").value = "walk"  # dashboard.html <select>의 첫 option
window = Obj(
    kakao=Obj(maps=Obj(services=Obj(
        Geocoder=Obj(new=Geocoder),
        Places=Obj(new=Places),
        Status=Obj(OK="OK", ZERO_RESULT="ZERO_RESULT", ERROR="ERROR"),
    ))),
    navigator=Obj(geolocation=Obj(getCurrentPosition=get_current_position)),
    open=lambda *a: None,
)
sys.modules["pyscript"] = types.SimpleNamespace(
    document=document, window=window,
    ffi=types.SimpleNamespace(create_proxy=Proxy, to_js=lambda x: x),
)


# ---------------- pyscript.json 파일 배치 재현 ----------------
def stage_files(workdir):
    config = json.loads((PAGES / "pyscript.json").read_text(encoding="utf-8"))
    assert {"folium", "matplotlib"} <= set(config["packages"]), "패키지 누락"
    for src, dst in config["files"].items():
        if src.startswith("http"):
            continue  # 원격 폰트는 브라우저에서만 다운로드
        source = (PAGES / src).resolve()
        assert source.exists(), f"pyscript.json 경로 오류: {src}"
        shutil.copy(source, Path(workdir) / dst)


def check_html_ids():
    page = (PAGES / "dashboard.html").read_text(encoding="utf-8")
    for element_id in ["input-address", "btn-search-address", "btn-current-location",
                       "mode", "status", "station-list", "graph-container", "map-container"]:
        assert f'id="{element_id}"' in page, f"dashboard.html에 #{element_id} 없음"
    assert 'src="../app/main.py"' in page, "main.py 경로 오류"
    assert "OpenStreetMap contributors" in page and "ODbL" in page, "OSM 출처 표기 누락"
    assert (PAGES / "../app/main.py").resolve().exists()
    assert 'src="../data/map_all.html"' in page, "첫 화면 전체 지도 iframe 누락"
    assert (PAGES / "../data/map_all.html").resolve().exists(), "data/build_map_all.py 실행 필요"


def save_snapshot(name):
    frame = document.getElementById("map-container").children[-1]
    (OUTPUT / f"dashboard_{name}_map.html").write_text(frame.srcdoc, encoding="utf-8")
    body = (f'<p>{document.getElementById("status").textContent}</p>'
            f'<ol>{document.getElementById("station-list").innerHTML}</ol>'
            f'{document.getElementById("graph-container").innerHTML}')
    (OUTPUT / f"dashboard_{name}_panel.html").write_text(
        f'<meta charset="utf-8"><link rel="stylesheet" href="../../pages/dashboard.css">{body}',
        encoding="utf-8")


def main():
    check_html_ids()
    print("HTML/경로 검증 통과")

    workdir = tempfile.mkdtemp()
    stage_files(workdir)
    sys.path.insert(0, workdir)
    cwd = os.getcwd()
    os.chdir(workdir)  # 브라우저 가상 파일시스템처럼 busStop.csv를 상대 경로로 읽음
    try:
        runpy.run_path(str(ROOT / "app" / "main.py"), run_name="__main__")
    finally:
        os.chdir(cwd)
    el = document.getElementById
    status = lambda: el("status").textContent

    assert status().startswith("준비 완료"), status()
    assert not el("btn-search-address").disabled and not el("btn-current-location").disabled
    print("초기화:", status())

    # 1) 주소 → 좌표 → 대시보드
    el("input-address").value = "서울특별시 중구 세종대로 110"
    el("btn-search-address").fire("click")
    assert "가까운 정류장 10개" in status(), status()
    assert el("station-list").innerHTML.count("<li") == 10
    assert "map.kakao.com/link/by/walk/" in el("station-list").innerHTML
    assert el("graph-container").innerHTML.count("<img") == 3
    assert "leaflet" in el("map-container").children[-1].srcdoc.lower()
    assert "openstreetmap" in el("map-container").children[-1].srcdoc.lower()
    print("주소 검색:", status())
    save_snapshot("address")

    # 1-2) 장소명(키워드) 검색 폴백 → 대시보드
    el("input-address").value = "광운대학교"
    el("btn-search-address").fire("click")
    assert "광운대학교 (서울 노원구 광운로 20)" in status() and "가까운 정류장 10개" in status(), status()
    assert el("station-list").innerHTML.count("<li") == 10
    print("키워드 검색:", status())

    # 2) 이동수단 변경 → 길찾기 링크 갱신
    el("mode").value = "traffic"
    el("mode").fire("change")
    assert "map.kakao.com/link/by/traffic/" in el("station-list").innerHTML
    print("이동수단 변경 통과")

    # 3) 내 위치 → 대시보드
    el("btn-current-location").fire("click")
    assert "현재 위치" in status() and "가까운 정류장 10개" in status(), status()
    print("내 위치:", status())
    save_snapshot("location")

    # 4) 오류 경로
    el("input-address").value = "없는 주소"
    el("btn-search-address").fire("click")
    assert el("status").className == "status error" and "찾을 수 없습니다" in status()
    el("input-address").value = ""
    el("input-address").fire("keydown", Obj(key="Enter"))
    assert "주소를 입력하세요" in status()
    position["ok"] = False
    el("btn-current-location").fire("click")
    assert "위치를 가져오지 못했습니다" in status()
    print("오류 경로 통과")

    shutil.rmtree(workdir, ignore_errors=True)
    print(f"완료: 결과 스냅샷은 {OUTPUT}/dashboard_*.html")


if __name__ == "__main__":
    main()
