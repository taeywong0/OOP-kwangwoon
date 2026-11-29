# BusFinder

> 광운대학교 객체지향프로그래밍 팀 프로젝트 (OOP-kwangwoon)
>
> **서울시 버스 정류소 위치 기반 맞춤형 탐색 대시보드**
> 사용자의 현재 위치나 입력한 주소를 기준으로 인접한 버스 정류소를 빠르게 탐색하고, 인터랙티브 지도 및 유형별 분포 통계를 제공하는 객체지향 프로그래밍(OOP) 기반 웹 대시보드입니다.

---

## 목차
1. [프로젝트 개요](#1-프로젝트-개요)
2. [실행 방법](#2-실행-방법)
3. [사용 데이터](#3-사용-데이터)
4. [클래스 설계 및 객체 간 상호작용 (SOLID 원칙 적용)](#4-클래스-설계-및-객체-간-상호작용-solid-원칙-적용)
5. [대시보드 기능 설명](#5-대시보드-기능-설명)
6. [출처 및 라이선스](#6-출처-및-라이선스)

---

## 1. 프로젝트 개요

**BusFinder**는 서울시 버스 정류소 위치 공공데이터를 기반으로 사용자 위치에서 가장 가까운 버스 정류소 정보를 계산하여 직관적으로 시각화하는 웹 애플리케이션입니다.

- **객체지향 설계(OOP) 및 SOLID 원칙**: 개별 정류소 데이터를 캡슐화하는 `BusStop`, CSV 로딩을 전담하는 `StationDataLoader`, 거리 계산 책임을 분리한 `DistanceCalculator` 및 `HaversineCalculator`, 정류소 컬렉션 관리 및 탐색을 담당하는 `StationManager`로 역할을 분리했습니다. 시각화(`ShowMap`, `ShowGraph`)와 외부 API 연동(`ExternalLocationAPI`)도 각각 독립된 모듈로 분리했습니다.
- **서버리스 웹 런타임 (PyScript)**: 별도의 백엔드 서버 없이 브라우저에서 WebAssembly 기반 PyScript(Pyodide)를 실행하여 파이썬 객체지향 로직과 HTML DOM을 직접 바인딩합니다.
- **외부 API 연동**: 카카오 지도 SDK로 주소를 좌표로 변환하고, 브라우저 Geolocation API로 현재 위치를 가져오며, 카카오맵 길찾기 링크를 제공합니다.
- **접근성**: 정적 웹 호스팅 서비스인 **GitHub Pages**를 통해 링크 접속만으로 구동됩니다.

---

## 2. 실행 방법

PyScript 런타임이 브라우저 내부에서 파이썬 코드를 실행하므로, 사용자는 별도 설치 없이 웹 링크 접속만으로 사용할 수 있습니다.

### 온라인 접속 (GitHub Pages)
1. 웹 브라우저로 대시보드에 접속합니다.
   - **https://taeywong0.github.io/OOP-kwangwoon/pages/dashboard.html**
2. 접속 즉시 서울시 전체 정류소 지도가 표시됩니다.
3. PyScript 런타임 초기화가 끝나 상태 표시줄에 **"준비 완료"**가 나타나면 버튼이 활성화됩니다. *(첫 접속 시 파이썬 패키지를 내려받느라 수십 초 걸릴 수 있습니다.)*
4. 다음 중 한 가지 방법으로 기준 위치를 지정합니다.
   - **주소 → 좌표**: 서울 주소(예: `서울특별시 중구 세종대로 110`)를 입력하고 버튼을 누르거나 Enter
   - **내 위치 가져오기**: 브라우저의 위치 정보 접근 권한 요청 창에서 **'허용'** 선택 *(권한을 차단한 경우 주소 검색을 이용하세요.)*

### 로컬 실행 (개발자용)
저장소 루트에서 정적 서버를 띄운 뒤 접속합니다. 카카오 JavaScript 키에 등록된 도메인이 `localhost:5521`이므로 **반드시 5521 포트**를 사용해야 합니다.

```bash
python -m http.server 5521        # 저장소 루트에서 실행 (VS Code Live Server도 루트 기준, 5521 포트)
# 브라우저: http://localhost:5521/pages/dashboard.html
```

개발 환경 설정, 테스트, 배포 절차는 [DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md)를 참고하세요.

---

## 3. 사용 데이터

[서울 열린데이터광장](https://data.seoul.go.kr/)에서 제공하는 **서울시 버스 정류소 위치 정보** CSV 데이터(`data/busStop.csv`, 정류소 11,239개)를 사용합니다.

| 속성명 | CSV 컬럼 | 데이터 타입 | 설명 |
| :--- | :--- | :--- | :--- |
| `station_no` (정류소 번호) | `정류소번호` | `str` | 각 정류소를 식별하는 고유 관리 번호 |
| `name` (정류소명) | `정류소명` | `str` | 버스 정류소의 공식 명칭 |
| `longitude` (경도) | `X좌표` | `float` | 정류소의 WGS84 경도 좌표 ($\lambda$) |
| `latitude` (위도) | `Y좌표` | `float` | 정류소의 WGS84 위도 좌표 ($\phi$) |
| `node` (노드 ID) | `노드_ID` | `str` | 교통 네트워크 연계용 정류소 노드 식별자 |
| `type` (정류장 유형) | `정류장_유형` | `str` | 일반차로, 마을버스, 중앙차로, 가로변시간/전일, 한강선착장 등 설치 형태 |

---

## 4. 클래스 설계 및 객체 간 상호작용 (SOLID 원칙 적용)
  - [4.1. UML 클래스 다이어그램](#41-uml-클래스-다이어그램)
  - [4.2. 시스템 아키텍처 및 데이터 흐름](#42-시스템-아키텍처-및-데이터-흐름)
  - [4.3. 클래스 상세 명세 및 SOLID 원칙 매핑](#43-클래스-상세-명세-및-solid-원칙-매핑)
  - [4.4. 거리 계산 알고리즘 (하버사인 공식)](#44-거리-계산-알고리즘-하버사인-공식)

### 4.1. UML 클래스 다이어그램

데이터 엔티티, 데이터 로더, 추상 거리 계산기, 관리자, 시각화 및 외부 API 클래스 간의 구조적 관계입니다.

```mermaid
classDiagram
    direction LR

    class BusStop {
        +str station_no
        +str name
        +float longitude
        +float latitude
        +str node
        +str type
    }

    class StationDataLoader {
        +str file_name
        +load_data() List~BusStop~
    }

    class DistanceCalculator {
        <<abstract>>
        +calculate_distance(lat1, lon1, lat2, lon2)* float
    }

    class HaversineCalculator {
        +calculate_distance(lat1, lon1, lat2, lon2) float
    }

    class StationManager {
        +List~BusStop~ stations
        +DistanceCalculator calculator
        +find_nearest_stations(user_lat, user_lon, count) List
    }

    class ShowMap {
        +show_map(stations) folium.Map
        +show_nearest_station(result, latitude, longitude) folium.Map
    }

    class ShowGraph {
        +show_distance_by_station(result) Figure
        +show_station_table(result) Figure
        +show_graph_by_type(result) Figure
        +show_nearest_station_graph(result) dict
    }

    class ExternalLocationAPI {
        +address_to_coordinates(address, on_success, on_error)
        +get_current_location(on_success, on_error)
        +directions_url(start, end, mode)$ str
        +open_directions(start, end, mode) str
    }

    DistanceCalculator <|-- HaversineCalculator : inherits
    StationManager "1" o-- "*" BusStop : manages
    StationManager --> DistanceCalculator : uses (DIP)
    StationDataLoader --> BusStop : instantiates
    ShowMap ..> BusStop : reads
    ShowGraph ..> BusStop : reads
```

> `ShowMap`, `ShowGraph`는 `StationManager`를 import 하지 않고, 전달받은 결과(`[(BusStop, 거리 km), ...]`)만 그립니다.
> `ExternalLocationAPI`는 좌표만 만들어 전달하며, 정류장 탐색 로직과 결합되지 않습니다. 이들을 연결하는 것은 `app/main.py`입니다.

---

### 4.2. 시스템 아키텍처 및 데이터 흐름

위치 입력부터 좌표 변환, 정류소 탐색, 시각화, 화면 갱신까지의 전체 흐름입니다. 모든 파이썬 코드는 PyScript로 브라우저 안에서 실행됩니다.

```mermaid
flowchart TD
    subgraph Input["위치 입력 (pages/dashboard.html)"]
        IN_Addr["주소 입력"]
        IN_Loc["내 위치 가져오기"]
    end

    subgraph External["ExternalLocationAPI (app/external_api.py)"]
        EX_Kakao["카카오 지도 SDK<br/>주소 → 좌표"]
        EX_Geo["Geolocation API<br/>현재 위치"]
    end

    Main["app/main.py<br/>대시보드 연동"]

    CSV[("CSV 파일<br/>(data/busStop.csv)")]

    subgraph Core["핵심 로직 (scr/stationmanager.py)"]
        DL["StationDataLoader.load_data()<br/>CSV 파싱 및 예외 처리"]
        SM["StationManager.find_nearest_stations()<br/>heapq로 상위 K개 탐색"]
        HC["HaversineCalculator<br/>(DistanceCalculator 구현)"]
    end

    subgraph Show["시각화 (scr/show.py)"]
        SH_Map["ShowMap<br/>folium 지도"]
        SH_Graph["ShowGraph<br/>matplotlib 그래프"]
    end

    subgraph Dashboard["대시보드 화면"]
        UI_Map["인근 정류소 지도"]
        UI_List["정류소 목록 + 길찾기 링크"]
        UI_Chart["거리 / 목록 / 유형 그래프"]
    end

    IN_Addr --> EX_Kakao
    IN_Loc --> EX_Geo
    EX_Kakao -->|"(lat, lon)"| Main
    EX_Geo -->|"(lat, lon)"| Main
    CSV --> DL -->|"List[BusStop]"| SM
    HC -. "의존성 주입 (DIP)" .-> SM
    Main -->|"좌표"| SM
    SM -->|"[(BusStop, 거리)]"| Main
    Main --> SH_Map --> UI_Map
    Main --> SH_Graph --> UI_Chart
    Main --> UI_List

    style Input fill:#e1f5fe,stroke:#0288d1,stroke-width:2px
    style External fill:#fce4ec,stroke:#c2185b,stroke-width:2px
    style Core fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style Show fill:#e8f5e9,stroke:#388e3c,stroke-width:2px
    style Dashboard fill:#ede7f6,stroke:#512da8,stroke-width:2px
```

---

### 4.3. 클래스 상세 명세 및 SOLID 원칙 매핑

#### 1) `BusStop` 클래스
- **SOLID - SRP (단일 책임 원칙)**: 하나의 버스 정류소 정보를 표현하고 저장하는 역할만 담당합니다.
- **주요 속성**: `station_no`, `name`, `longitude`, `latitude`, `node`, `type`

#### 2) `StationDataLoader` 클래스
- **SOLID - SRP**: CSV 파일을 읽어 파싱하고 `BusStop` 객체 리스트로 변환하는 역할만 수행합니다.
- **주요 메서드**: `load_data()` (영문 컬럼명 행 및 비정상 좌표 행 건너뛰기)

#### 3) `DistanceCalculator` & `HaversineCalculator` 클래스
- **SOLID - OCP (개방-폐쇄 원칙)**: 새로운 거리 계산 알고리즘이 필요하면 기존 코드를 수정하지 않고 `DistanceCalculator`를 상속받는 자식 클래스로 확장할 수 있습니다.
- **SOLID - LSP (리스코프 치환 원칙)**: `HaversineCalculator`는 부모와 같은 형식으로 메서드를 구현하여 다른 계산기로 교체할 수 있습니다.
- **SOLID - ISP (인터페이스 분리 원칙)**: 거리 계산에 필요한 최소한의 메서드만 추상 인터페이스로 정의합니다.
- **주요 메서드**: `calculate_distance(lat1, lon1, lat2, lon2)` → 거리(km)

#### 4) `StationManager` 클래스
- **SOLID - SRP**: 정류소 컬렉션을 관리하고 가까운 정류장을 검색하는 로직에만 집중합니다. (파일 로딩 및 거리 계산 공식은 외부 클래스에 위임)
- **SOLID - DIP (의존성 역전 원칙)**: 구체적인 거리 계산기가 아닌 추상화된 규약(`DistanceCalculator`)에 의존합니다.
- **주요 메서드**: `find_nearest_stations(user_lat, user_lon, count=5)` → `[(BusStop, 거리 km), ...]` (거리 오름차순)
  - `heapq.nsmallest`로 전체 정렬 없이 상위 K개만 선택: 정류소 N개 기준 $O(N \log K)$ (전체 정렬 시 $O(N \log N)$)
  - 대시보드에서는 `count=10`으로 호출합니다.

#### 5) `ShowMap` & `ShowGraph` 클래스 (`scr/show.py`)
- **SOLID - SRP / DIP**: 정류장을 검색하지 않고, 전달받은 데이터를 그리기만 합니다. 화면에 직접 띄우지 않고 `folium.Map` / matplotlib `Figure` 객체를 반환하여 파일 저장·웹 표시 등 사용처를 자유롭게 합니다.

#### 6) `ExternalLocationAPI` 클래스 (`app/external_api.py`)
- **SOLID - SRP**: 브라우저·카카오 외부 API 호출만 담당하며, 결과를 공통 좌표 형식 `{latitude, longitude}`으로 전달합니다.
- **주요 메서드**
  - `address_to_coordinates()`: 카카오 지도 SDK `Geocoder.addressSearch`로 주소 → 좌표 (비동기 콜백)
  - `get_current_location()`: `navigator.geolocation`으로 현재 위치 (HTTPS 또는 localhost 필요)
  - `directions_url()`: 카카오맵 길찾기 링크 생성 (도보/대중교통/자동차/자전거)

---

### 4.4. 거리 계산 알고리즘 (하버사인 공식)

지구 구면 곡률을 고려하여 두 지점 사이의 대원 거리(Great-circle distance)를 구하기 위해 **하버사인 공식(Haversine Formula)**을 적용했습니다.

두 지점의 위도/경도 $(\phi_1, \lambda_1)$과 $(\phi_2, \lambda_2)$ 사이의 거리 $d$는 다음과 같이 도출됩니다:

$$
\Delta \phi = \phi_2 - \phi_1, \quad \Delta \lambda = \lambda_2 - \lambda_1
$$

$$
a = \sin^2\left(\frac{\Delta \phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta \lambda}{2}\right)
$$

$$
c = 2 \cdot \arctan2\left(\sqrt{a}, \sqrt{1-a}\right)
$$

$$
d = R \cdot c
$$

*(단, 지구의 평균 반지름 $R = 6371\text{ km}$를 기준 상수로 적용하며, 부동소수점 오차로 $a$가 $[0, 1]$ 범위를 벗어나지 않도록 보정)*

---

## 5. 대시보드 기능 설명

시각화 모듈(`scr/show.py`)은 `StationManager`와 독립적으로 분리되어 검색 결과를 받아 렌더링만 담당하고, `app/main.py`가 결과를 화면에 연결합니다.

| 화면 요소 | 생성 | 기능 및 설명 |
| :--- | :--- | :--- |
| **전체 지도** (첫 화면) | `ShowMap.show_map` | 서울시 전체 정류소를 MarkerCluster로 시각화. 렌더링이 오래 걸려 `data/build_map_all.py`로 미리 생성한 `data/map_all.html`을 표시 |
| **인근 정류소 지도** | `ShowMap.show_nearest_station` | 기준 위치(빨간 핀)와 주변 정류소 10개(주황 핀)를 확대 표시 |
| **정류소 목록** | `app/main.py` | 순위, 정류소명, 유형 태그, 거리(m), **카카오맵 길찾기 링크** (이동수단: 도보/대중교통/자동차/자전거 선택) |
| **거리 막대그래프** | `ShowGraph.show_distance_by_station` | 가까운 정류소 순으로 정렬된 수평 막대그래프 |
| **정류소 상세 표** | `ShowGraph.show_station_table` | 이름, 노드 ID, 거리 정보를 표로 정리 |
| **유형별 원그래프** | `ShowGraph.show_graph_by_type` | 탐색된 정류소들의 유형별 분포를 파이 차트로 시각화 |
| **상태 표시줄** | `app/main.py` | 초기화 진행, 기준 좌표, 오류(주소 없음, 위치 권한 거부 등) 안내 |

---

## 6. 출처 및 라이선스

- **정류소 데이터**: [서울 열린데이터광장](https://data.seoul.go.kr/) 서울시 버스 정류소 위치 정보
- **지도 타일**: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL](https://opendatacommons.org/licenses/odbl/) 라이선스 (대시보드 화면 하단에도 표기)
- **주소 검색 / 길찾기**: [카카오 지도 API](https://apis.map.kakao.com/), 카카오맵
- **그래프 한글 폰트**: [나눔고딕](https://fonts.google.com/specimen/Nanum+Gothic) (SIL Open Font License)
- **런타임**: [PyScript](https://pyscript.net/), [folium](https://python-visualization.github.io/folium/), [matplotlib](https://matplotlib.org/)
