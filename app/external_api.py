"""BusFinder 외부 API 연동 — PyScript에서 실행되는 Python 모듈.

JavaScript SDK/브라우저 API는 PyScript FFI를 통해 호출하며,
이 모듈에는 JavaScript 애플리케이션 로직이 필요하지 않습니다.
"""

from urllib.parse import quote
from pyscript import ffi, window


class ExternalLocationAPI:
    MODES = {"walk", "car", "traffic", "bicycle"}

    def __init__(self):
        # HTML에서 카카오 지도 SDK를 libraries=services 옵션으로 먼저 로드해야 합니다.
        try:
            services = window.kakao.maps.services
            self._geocoder = services.Geocoder.new()
            places_cls = getattr(services, "Places", None)
            self._places = places_cls.new() if places_cls is not None else None
        except Exception as exc:
            raise RuntimeError(
                "카카오 지도 SDK를 사용할 수 없습니다. JavaScript 키, "
                "허용 도메인, 카카오맵 활성화, libraries=services를 확인하세요."
            ) from exc

    @staticmethod
    def _coordinate(point):
        """공통 좌표 형식: {latitude, longitude, name(선택)}"""
        if not isinstance(point, dict):
            raise ValueError("좌표는 딕셔너리여야 합니다.")
        try:
            lat = float(point["latitude"])
            lon = float(point["longitude"])
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError("latitude와 longitude 숫자가 필요합니다.") from exc
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("위도 또는 경도 범위를 벗어났습니다.")
        return lat, lon

    def _run_search(self, search_fn, query, on_match, on_miss, on_error):
        """카카오 검색(addressSearch / keywordSearch) 공통 비동기 호출 및 FFI 프록시 정리."""
        proxy = None

        def received(results, status, *_):  # 카카오는 (result, status, pagination) 3개 전달
            try:
                services = window.kakao.maps.services
                if status == services.Status.OK and len(results) > 0:
                    on_match(results[0])
                elif status == getattr(services.Status, "ERROR", object()):
                    on_error("카카오 검색 요청 처리 중 오류가 발생했습니다.")
                else:
                    on_miss()
            except Exception as exc:
                on_error(f"검색 결과 처리 실패: {exc}")
            finally:
                proxy.destroy()

        proxy = ffi.create_proxy(received)
        try:
            search_fn(query, proxy)
        except Exception as exc:
            proxy.destroy()
            on_error(f"카카오 API 요청 실패: {exc}")

    @staticmethod
    def _place_label(item):
        """장소 검색 결과에서 표시용 이름(장소명 + 도로명/지번 주소)을 조합."""
        place_name = str(getattr(item, "place_name", "") or "").strip()
        address = str(
            getattr(item, "road_address_name", "")
            or getattr(item, "address_name", "")
            or ""
        ).strip()
        if place_name and address and place_name != address:
            return f"{place_name} ({address})"
        return place_name or address

    def address_to_coordinates(self, address, on_success, on_error):
        """비동기 위치 검색(주소 우선, 결과 없으면 장소명 키워드 검색). 성공 시 {latitude, longitude, address} 전달."""
        query = str(address).strip()
        if not query:
            on_error("검색할 주소를 입력하세요. (도로명/지번 또는 장소명)")
            return

        not_found = "위치 정보를 찾을 수 없습니다. 정확한 주소나 장소명을 입력하세요."

        def on_address_match(first):
            on_success({
                "latitude": float(first.y),  # 카카오 y = 위도
                "longitude": float(first.x), # 카카오 x = 경도
                "address": str(first.address_name),
            })

        def on_place_match(first):
            on_success({
                "latitude": float(first.y),
                "longitude": float(first.x),
                "address": self._place_label(first),
            })

        def fallback_to_places():
            if self._places is None:
                on_error(not_found)
                return
            self._run_search(
                self._places.keywordSearch,
                query,
                on_place_match,
                lambda: on_error(not_found),
                on_error,
            )

        self._run_search(
            self._geocoder.addressSearch,
            query,
            on_address_match,
            fallback_to_places,
            on_error,
        )

    def get_current_location(self, on_success, on_error):
        """사용자 허용 후 브라우저 위치를 전달. 보통 HTTPS/localhost 필요."""
        if not hasattr(window.navigator, "geolocation"):
            on_error("브라우저가 위치 정보 기능을 지원하지 않습니다.")
            return

        success_proxy = None
        error_proxy = None

        def release():
            success_proxy.destroy()
            error_proxy.destroy()

        def succeeded(position):
            try:
                on_success({
                    "latitude": float(position.coords.latitude),
                    "longitude": float(position.coords.longitude),
                })
            finally:
                release()

        def failed(error):
            try:
                on_error(f"현재 위치를 가져오지 못했습니다: {error.message}")
            finally:
                release()

        success_proxy = ffi.create_proxy(succeeded)
        error_proxy = ffi.create_proxy(failed)

        try:
            window.navigator.geolocation.getCurrentPosition(
                success_proxy,
                error_proxy,
                ffi.to_js({"enableHighAccuracy": True, "timeout": 10000}),
            )
        except Exception as exc:
            release()
            on_error(f"위치 요청 실패: {exc}")

    @classmethod
    def directions_url(cls, start, end, mode="walk"):
        """외부 카카오맵 길찾기 링크 만들기. 서버/API 호출 없음."""
        if mode not in cls.MODES:
            raise ValueError("이동수단은 walk/car/traffic/bicycle 중 하나여야 합니다.")
        start_lat, start_lon = cls._coordinate(start)
        end_lat, end_lon = cls._coordinate(end)

        def item(point, lat, lon, fallback):
            name = quote(str(point.get("name") or fallback), safe="")
            return f"{name},{lat},{lon}"

        origin = item(start, start_lat, start_lon, "현재 위치")
        target = item(end, end_lat, end_lon, "목적지")
        return f"https://map.kakao.com/link/by/{mode}/{origin}/{target}"

    def open_directions(self, start, end, mode="walk"):
        """클릭 이벤트에서 직접 호출해야 팝업 차단 가능성이 낮습니다."""
        url = self.directions_url(start, end, mode)
        window.open(url, "_blank", "noopener,noreferrer")
        return url
