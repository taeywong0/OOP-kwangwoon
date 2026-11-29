"""대시보드 연동 — PyScript에서 실행.

흐름: 버튼 → ExternalLocationAPI(좌표) → StationManager(가까운 정류장)
      → ShowMap / ShowGraph(지도·그래프) → pages/dashboard.html 갱신
scr/ 모듈은 pages/pyscript.json이 가상 파일시스템 루트로 복사해 둔다.
"""

import base64
import html

from pathlib import Path

from matplotlib import font_manager
from pyscript import document, ffi

# 브라우저에는 한글 폰트가 없으므로 pyscript.json이 받아 둔 나눔고딕을
# show.py import 전에 등록 → show.py의 한글 폰트 탐색이 'NanumGothic'을 찾음
if Path("NanumGothic.ttf").exists():
    font_manager.fontManager.addfont("NanumGothic.ttf")

from external_api import ExternalLocationAPI
from stationmanager import StationDataLoader, HaversineCalculator, StationManager
from show import ShowMap, ShowGraph, figure_to_png_bytes

COUNT = 10
GRAPH_TITLES = {"distance": "거리", "table": "목록", "type": "유형"}

service = ExternalLocationAPI()
manager = StationManager(StationDataLoader("busStop.csv").load_data(), HaversineCalculator())
show_map = ShowMap()
show_graph = ShowGraph()
handlers = []  # JS 이벤트 리스너가 사용하는 Python 프록시 유지
last = {}       # 이동수단 변경 시 길찾기 링크 재생성용


def el(element_id):
    return document.getElementById(element_id)


def status(message, error=False):
    box = el("status")
    box.textContent = str(message)
    box.className = "status error" if error else "status"


def show_error(message):
    status(message, error=True)


def render_list(result, origin):
    mode = str(el("mode").value)
    items = []
    for rank, (station, distance) in enumerate(result, start=1):
        target = {"latitude": station.latitude, "longitude": station.longitude,
                  "name": station.name}
        url = ExternalLocationAPI.directions_url(origin, target, mode)
        tag = "village" if station.type == "마을버스" else "road"
        items.append(
            f'<li class="{"nearest" if rank == 1 else ""}">'
            f'<span class="rank">{rank}</span>'
            f'<div class="info"><div class="name">{html.escape(station.name)}</div>'
            f'<span class="tag {tag}">{html.escape(station.type)}</span></div>'
            f'<span class="dist">{distance * 1000:.0f}m</span>'
            f'<a class="route-link" href="{html.escape(url)}" target="_blank" '
            f'rel="noopener noreferrer">길찾기</a></li>'
        )
    el("station-list").innerHTML = "".join(items) or '<li class="empty">주변 정류장이 없습니다.</li>'


def render_map(result, lat, lon):
    frame = document.createElement("iframe")
    frame.title = "가까운 정류장 지도"
    frame.srcdoc = show_map.show_nearest_station(result, lat, lon).get_root().render()
    container = el("map-container")
    container.innerHTML = ""
    container.appendChild(frame)


def render_graphs(result):
    parts = []
    for key, fig in show_graph.show_nearest_station_graph(result).items():
        data = base64.b64encode(figure_to_png_bytes(fig, dpi=100)).decode("ascii")
        parts.append(f'<img src="data:image/png;base64,{data}" '
                     f'alt="{GRAPH_TITLES.get(key, key)} 그래프">')
    el("graph-container").innerHTML = "".join(parts)


def update_dashboard(point, label):
    try:
        lat, lon = ExternalLocationAPI._coordinate(point)
        status(f"{label} 주변 정류장을 계산하고 있습니다...")
        result = manager.find_nearest_stations(lat, lon, COUNT)
        origin = {"latitude": lat, "longitude": lon, "name": label}
        last.update(result=result, origin=origin)
        render_list(result, origin)
        render_map(result, lat, lon)
        render_graphs(result)
        status(f"{label} (위도 {lat:.6f}, 경도 {lon:.6f}) 기준 가까운 정류장 {len(result)}개")
    except Exception as exc:
        show_error(f"대시보드 갱신 실패: {exc}")


def on_search(event):
    status("위치를 검색하고 있습니다...")
    service.address_to_coordinates(
        el("input-address").value,
        lambda data: update_dashboard(data, data["address"]),
        show_error,
    )


def on_current_location(event):
    status("현재 위치를 확인하고 있습니다. 위치 권한을 허용하세요.")
    service.get_current_location(
        lambda data: update_dashboard(data, "현재 위치"),
        show_error,
    )


def on_enter(event):
    if event.key == "Enter":
        on_search(event)


def on_mode_change(event):
    if last:
        render_list(last["result"], last["origin"])


def bind(element_id, event_name, fn):
    proxy = ffi.create_proxy(fn)
    handlers.append(proxy)
    element = el(element_id)
    element.addEventListener(event_name, proxy)
    element.disabled = False


bind("btn-search-address", "click", on_search)
bind("btn-current-location", "click", on_current_location)
bind("input-address", "keydown", on_enter)
bind("mode", "change", on_mode_change)
status(f"준비 완료: 정류장 {len(manager.stations)}개 로드. 주소를 검색하거나 내 위치를 가져오세요.")
