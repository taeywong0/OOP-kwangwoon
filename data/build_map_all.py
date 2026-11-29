"""대시보드 첫 화면용 전체 정류장 지도(data/map_all.html) 생성.

ShowMap.show_map(전체 정류장)은 렌더링이 느리고(수십 초) 결과가 커서
브라우저(PyScript)에서 매번 만들지 않고 미리 생성해 정적 파일로 둔다.
busStop.csv가 바뀌면 다시 실행: venv/bin/python data/build_map_all.py
"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scr.stationmanager import StationDataLoader
from scr.show import ShowMap


def main():
    stations = StationDataLoader(str(ROOT / "data" / "busStop.csv")).load_data()
    out = ROOT / "data" / "map_all.html"
    ShowMap().show_map(stations).save(str(out))
    print(f"정류장 {len(stations)}개 → {out} ({out.stat().st_size / 1e6:.1f}MB)")


if __name__ == "__main__":
    main()
