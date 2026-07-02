# Music Streaming Event Log Pipeline

## 프로젝트 개요

이 프로젝트는 음악 스트리밍 서비스에서 발생할 수 있는 사용자 행동 로그를 합성 데이터로 생성하고, 이를 MariaDB에 저장한 뒤 SQL로 집계하고 시각화하는 작은 데이터 파이프라인입니다.

전체 흐름은 다음과 같습니다.

```text
이벤트 생성 → MariaDB 저장 → SQL 집계 → CSV 저장 → PNG 시각화
```

실제 Spotify API나 실제 사용자 데이터를 사용하지 않았으며, 모든 사용자·트랙·플레이리스트·이벤트 데이터는 과제 수행을 위해 생성한 synthetic data입니다.

---

## 실행 방법

### 1. 필요한 도구

이 프로젝트는 Docker Compose로 MariaDB와 Python app을 함께 실행합니다.

필요한 도구는 다음과 같습니다.

- Docker Desktop
- Docker Compose

설치 확인은 터미널에서 아래 명령어로 할 수 있습니다.

```bash
docker --version
docker compose version
```

### 2. 프로젝트 실행

프로젝트 루트 디렉터리에서 아래 명령어를 실행합니다.

```bash
docker compose up --build
```

이 명령어 한 번으로 다음 작업이 자동으로 실행됩니다.

```text
1. MariaDB 컨테이너 실행
2. users, tracks, playlists, events 테이블 생성
3. Python app 컨테이너 빌드 및 실행
4. synthetic users/tracks/playlists/events 생성
5. MariaDB에 데이터 저장
6. SQL 집계 실행
7. outputs/results/에 CSV 저장
8. outputs/figures/에 PNG 차트 저장
```

`.env` 파일은 필수가 아닙니다. 기본값만으로 실행되며, 값을 바꾸고 싶을 때는 `.env.example`을 참고해 `.env` 파일을 만들면 됩니다. 예를 들어 `.env`에 `RANDOM_SEED=42`를 지정하면 같은 설정에서 재현 가능한 synthetic data를 생성할 수 있고, 지정하지 않으면 실행할 때마다 다른 데이터가 생성됩니다.

### 3. 실행 결과 확인

실행이 정상적으로 끝나면 로그에 아래와 같은 메시지가 출력됩니다.

```text
Pipeline completed successfully.
CSV outputs: outputs/results
PNG outputs: outputs/figures
```

CSV 결과는 아래 디렉터리에 생성됩니다.

```text
outputs/results/
```

주요 CSV 파일은 다음과 같습니다.

```text
event_type_counts.csv
source_type_playback_rates.csv
age_group_source_type_playback_rates.csv
library_playlist_event_counts.csv
gender_engagement_rates.csv
hourly_usage_error_rate.csv
network_error_rate.csv
```

PNG 차트는 아래 디렉터리에 생성됩니다.

```text
outputs/figures/
```

주요 PNG 파일은 다음과 같습니다.

```text
event_type_counts.png
source_type_playback_counts.png
source_type_playback_rates.png
age_group_source_type_playback_rates.png
library_playlist_event_counts.png
gender_engagement_rates.png
hourly_event_count.png
hourly_error_rate.png
network_error_rate.png
```

### 4. MariaDB에 직접 접속하고 싶은 경우

MariaDB는 로컬 `3307` 포트로 열립니다.

```bash
mysql -h 127.0.0.1 -P 3307 -u app -papp_password music_events
```

Docker 컨테이너 안에서 직접 접속하려면 아래 명령어를 사용할 수 있습니다.

```bash
docker compose exec db mariadb -uapp -papp_password music_events
```

테이블 목록은 아래 SQL로 확인할 수 있습니다.

```sql
SHOW TABLES;
```

### 5. 스키마를 바꾼 뒤 다시 실행하는 경우

MariaDB 데이터는 Docker volume에 남습니다. 테이블 구조를 바꾼 뒤 깨끗하게 다시 실행하려면 volume을 삭제하고 재실행합니다.

```bash
docker compose down -v
docker compose up --build
```

---

## 이벤트를 이렇게 설계한 이유

이벤트를 설계할 때는 단순히 여러 종류의 로그를 많이 만드는 것보다, 생성한 데이터를 실제로 어떤 방식으로 분석할 수 있는지를 먼저 정했습니다. 그래서 먼저 이 파이프라인에서 확인하고 싶은 분석 목표를 정하고, 그 목표를 계산하기 위해 필요한 이벤트 타입과 필드를 거꾸로 설계했습니다.

이렇게 한 이유는 이벤트 로그는 단순히 저장되는 데이터가 아니라, 나중에 집계와 분석에 사용되는 데이터이기 때문입니다. 분석 목적 없이 이벤트를 만들면 이벤트 종류는 많아질 수 있지만, SQL로 의미 있는 집계를 하기 어렵고 각 필드가 왜 필요한지도 설명하기 어려워집니다. 반대로 분석 목표를 먼저 정하면 어떤 이벤트가 필요하고, 어떤 ID와 메타데이터를 함께 저장해야 하는지 더 명확해집니다.

이 프로젝트에서는 크게 세 가지 질문을 기준으로 이벤트를 설계했습니다.

첫 번째 질문은 “사용자는 어떤 경로로 음악을 재생하고, 그 재생은 어떤 결과로 끝나는가?”입니다. 음악 스트리밍 서비스에서는 사용자가 검색, 추천, 자동재생, 플레이리스트 같은 여러 경로로 곡을 재생할 수 있습니다. 따라서 재생 경로를 나타내는 `source_type`을 두고, 곡 재생이 시작되는 `track_play_started`와 재생 결과를 나타내는 `track_completed`, `track_skipped`, `playback_error`를 설계했습니다. 이를 통해 source_type별 재생 수, 스킵률, 완료율을 계산할 수 있습니다.

두 번째 질문은 “사용자는 단순히 듣기만 하는가, 아니면 보관함과 플레이리스트 기능에도 참여하는가?”입니다. 음악 서비스에서 중요한 행동은 재생뿐만 아니라 좋아요, 저장, 플레이리스트 생성, 곡 추가, 플레이리스트 재생 같은 참여 행동입니다. 이를 분석하기 위해 `track_liked`, `track_saved`, `playlist_created`, `track_added_to_playlist`, `playlist_play_started` 이벤트를 추가했습니다. 이 이벤트들을 통해 전체 참여 이벤트 수를 확인하고, 사용자 속성과 join하여 그룹별 참여도도 계산할 수 있습니다.

세 번째 질문은 “재생 오류는 언제, 어떤 환경에서 발생하는가?”입니다. 스트리밍 서비스에서는 재생이 얼마나 잘 되는지도 중요한 품질 지표입니다. 이를 위해 `playback_error` 이벤트를 두고, 각 이벤트에 `device_type`, `network_type`, `error_code`를 함께 저장했습니다. 이 필드를 사용하면 시간대별 오류율이나 네트워크 유형별 오류율을 SQL로 집계할 수 있습니다.

또한 개선 버전에서는 `users`, `tracks`, `playlists` 테이블을 추가해 이벤트 로그를 단순 집계하는 것에서 한 단계 확장했습니다. 예를 들어 `events.user_id`를 `users.user_id`와 join하면 연령대별 재생 경로 반응이나 성별별 참여도를 분석할 수 있습니다. 즉, 이벤트 자체는 `events` 테이블에 저장하되, 사용자·곡·플레이리스트의 설명 정보는 별도 테이블로 분리해 join 기반 분석이 가능하도록 설계했습니다.

최종적으로 사용한 이벤트 타입은 다음과 같습니다.

| event_type | 의미 |
|---|---|
| `app_opened` | 사용자가 앱을 실행한 이벤트 |
| `track_play_started` | 곡 재생이 시작된 이벤트 |
| `track_completed` | 곡 재생이 끝까지 완료된 이벤트 |
| `track_skipped` | 곡이 중간에 스킵된 이벤트 |
| `playback_error` | 재생 중 오류가 발생한 이벤트 |
| `track_liked` | 사용자가 곡에 좋아요를 누른 이벤트 |
| `track_saved` | 사용자가 곡을 보관함에 저장한 이벤트 |
| `playlist_created` | 사용자가 플레이리스트를 생성한 이벤트 |
| `track_added_to_playlist` | 사용자가 곡을 플레이리스트에 추가한 이벤트 |
| `playlist_play_started` | 사용자가 플레이리스트 재생을 시작한 이벤트 |

이벤트 흐름이 너무 비현실적으로 생성되지 않도록 몇 가지 규칙도 함께 두었습니다.

- 모든 세션은 `app_opened`로 시작합니다.
- 모든 세션은 최소 1개 이상의 재생 흐름을 가집니다.
- 하나의 `play_id`는 하나의 `track_play_started`와 하나의 종료 이벤트를 가집니다.
- 종료 이벤트는 `track_completed`, `track_skipped`, `playback_error` 중 하나입니다.
- `autoplay`는 첫 번째 재생에서는 발생하지 않습니다.
- `playlist` 경로의 재생은 같은 세션 안에서 `playlist_play_started`가 먼저 발생한 뒤에만 허용됩니다.
- `track_liked`, `track_saved`는 같은 세션 안에서 이미 재생된 곡에 대해서만 발생합니다.

이렇게 한 이유는 이벤트를 완전히 랜덤하게 만들면 `playlist_play_started` 없이 `source_type='playlist'`가 나오거나, 재생하지 않은 곡을 저장하는 것처럼 말이 안 되는 로그가 생길 수 있기 때문입니다.

---

## 데이터 생성 방식

이 프로젝트는 실제 서비스의 분포를 재현하는 것이 목적이 아니기 때문에, 특정 시간대나 특정 기기, 특정 사용자 그룹이 더 많이 나오도록 강한 가중치를 두지 않았습니다.

대신 이벤트의 순서와 가능 여부는 규칙으로 제한하고, 실제 발생 여부는 랜덤하게 생성했습니다.

예를 들어 `track_completed`, `track_skipped`, `playback_error`는 고정된 비율로 만들지 않았습니다. 실행 단위와 세션 단위에서 재생 완료, 스킵, 오류 성향을 랜덤하게 샘플링해, 결과가 처음 정한 비율에 지나치게 수렴하지 않도록 했습니다.

사용자, 트랙, 플레이리스트 정보도 모두 합성 데이터로 생성했습니다.

### users 생성 규칙

| 컬럼 | 생성 방식 |
|---|---|
| `user_id` | `user_0001`, `user_0002` 형식으로 순차 생성 |
| `email` | `user_0001@example.com` 형식의 synthetic email |
| `age_group` | `18-24`, `25-34`, `35-44`, `45+` 중 랜덤 |
| `gender` | `male`, `female`, `non_binary`, `prefer_not_to_say` 중 랜덤 |
| `country` | `KR`, `US`, `JP`, `FR` 중 랜덤 |
| `subscription_type` | `free`, `premium` 중 랜덤 |
| `signup_date` | 이벤트 발생 기간 이전 날짜 중 랜덤 |

`age_group`은 실제 인구 분포를 재현하기 위한 값이 아니라, 연령대별 집계 분석을 하기 위한 사용자 그룹입니다. 정확한 나이를 저장하는 대신 넓은 구간으로 나누어 분석 단위를 단순화했습니다.

`gender`, `country`, `subscription_type`도 실제 서비스 분포를 가정하지 않고 랜덤으로 생성했습니다. 이 값들은 실제 사용자 정보를 의미하지 않으며, join 기반 분석을 실험하기 위한 synthetic profile 속성입니다.

### tracks 생성 규칙

| 컬럼 | 생성 방식 |
|---|---|
| `track_id` | `track_0001`, `track_0002` 형식으로 순차 생성 |
| `track_title` | `Track 0001` 형식의 synthetic title |
| `artist_id` | `artist_0001` ~ `artist_0050` 중 랜덤 |
| `artist_name` | `Artist 0001` 형식의 synthetic name |
| `genre` | `pop`, `hiphop`, `rock`, `jazz`, `classical`, `electronic`, `indie` 중 랜덤 |
| `duration_sec` | 90초~420초 사이 정수 랜덤 |

`duration_sec`는 실제 음원 길이 분포를 재현하기 위한 값이 아닙니다. 다만 5초짜리 곡이나 10,000초짜리 곡처럼 비현실적인 값이 생기지 않도록 최소한의 범위를 둔 것입니다.

### playlists 생성 규칙

| 컬럼 | 생성 방식 |
|---|---|
| `playlist_id` | `playlist_000001` 형식으로 생성 |
| `owner_user_id` | `playlist_created` 이벤트가 발생한 세션의 사용자 |
| `playlist_name` | `Playlist 000001` 형식의 synthetic name |
| `primary_genre` | genre 목록 중 랜덤 |
| `created_at` | `playlist_created` 이벤트 시각 |

이번 버전에서는 `playlist_tracks` 테이블은 만들지 않았습니다. 따라서 `playlists` 테이블은 플레이리스트에 들어 있는 전체 곡 목록을 관리하는 테이블이 아니라, `events.playlist_id`가 참조할 수 있는 플레이리스트 메타데이터 테이블입니다.

플레이리스트 내부 트랙 구성이나 현재 곡 수를 관리하려면 향후 `playlist_tracks` 같은 bridge table을 추가하는 방식으로 확장할 수 있습니다.

---

## 저장소 선택 이유

저장소로는 MariaDB를 사용했습니다.

파일 기반 CSV나 JSON으로도 이벤트를 저장할 수 있지만, 이번 과제에서는 이벤트를 필드 단위로 저장하고 SQL 집계 분석을 수행해야 했기 때문에 관계형 데이터베이스가 더 적합하다고 판단했습니다.

MariaDB를 선택한 이유는 다음과 같습니다.

- 이벤트를 JSON 통째로 저장하지 않고, `event_type`, `event_time`, `user_id`, `track_id`, `source_type` 같은 필드 단위로 저장할 수 있습니다.
- SQL의 `GROUP BY`, `JOIN`, `SUM(CASE WHEN ...)`을 이용해 집계 분석을 쉽게 수행할 수 있습니다.
- Docker Compose에서 앱과 DB를 함께 실행하기 쉽습니다.
- users, tracks, playlists 같은 dimension table을 추가해 join 기반 분석으로 확장하기 좋습니다.
- MySQL 계열 문법과 호환되어 일반적인 백엔드/데이터 엔지니어링 환경에서도 익숙하게 사용할 수 있습니다.

---

## 스키마 설명

초기 구조는 `events` 단일 테이블이었습니다. 이 방식은 이벤트 로그 파이프라인을 단순하게 검증하기에는 충분하지만, 사용자 속성이나 곡/플레이리스트 메타데이터를 활용한 세부 분석에는 한계가 있습니다.

개선 버전에서는 다음 네 개의 테이블로 확장했습니다.

```text
users
tracks
playlists
events
```

핵심 이벤트는 여전히 `events` 테이블에 저장하고, `user_id`, `track_id`, `playlist_id`를 통해 각 메타데이터 테이블을 참조하도록 설계했습니다.

실제 DDL은 `sql/init.sql`에 있으며, `docs/` 디렉터리에는 스키마 설계와 데이터 생성 규칙을 정리한 참고 문서를 함께 두었습니다. `docs/generation_probability_notes.md`에는 generator의 랜덤 생성 정책과 hard rule을 별도로 설명했습니다.

### users

사용자 프로필 정보를 저장합니다.

| 컬럼 | 설명 |
|---|---|
| `user_id` | 사용자 ID |
| `email` | synthetic email |
| `age_group` | 연령대 그룹 |
| `gender` | 성별 그룹 |
| `country` | 국가 코드 |
| `subscription_type` | 구독 유형 |
| `signup_date` | 가입일 |

이 테이블은 연령대별 재생 경로 반응, 성별별 참여도 같은 세부 분석을 위해 추가했습니다.

### tracks

곡 메타데이터를 저장합니다.

| 컬럼 | 설명 |
|---|---|
| `track_id` | 곡 ID |
| `track_title` | synthetic track title |
| `artist_id` | 아티스트 ID |
| `artist_name` | synthetic artist name |
| `genre` | 곡 장르 |
| `duration_sec` | 곡 길이 |

이번 분석에서는 genre별 재생 반응 분석을 제외했지만, 곡 메타데이터를 별도 테이블로 두면 이후 장르, 아티스트, 곡 길이 기반 분석으로 확장할 수 있습니다.

### playlists

플레이리스트 메타데이터를 저장합니다.

| 컬럼 | 설명 |
|---|---|
| `playlist_id` | 플레이리스트 ID |
| `owner_user_id` | 플레이리스트 소유 사용자 |
| `playlist_name` | synthetic playlist name |
| `primary_genre` | 대표 장르 |
| `created_at` | 생성 시각 |

이번 버전에서 `playlists`는 플레이리스트 자체의 메타데이터를 표현하는 역할을 합니다. 플레이리스트 안의 전체 곡 목록을 관리하는 구조는 향후 개선사항으로 남겼습니다.

### events

실제 이벤트 로그를 저장하는 중심 테이블입니다.

| 컬럼 | 설명 |
|---|---|
| `event_id` | 이벤트 ID |
| `event_time` | 이벤트 발생 시각 |
| `event_type` | 이벤트 타입 |
| `user_id` | 이벤트를 발생시킨 사용자 |
| `session_id` | 세션 ID |
| `device_type` | 기기 유형 |
| `network_type` | 네트워크 유형 |
| `play_id` | 재생 단위 ID |
| `track_id` | 관련 곡 ID |
| `playlist_id` | 관련 플레이리스트 ID |
| `source_type` | 재생 경로 |
| `error_code` | 오류 코드 |

`events` 테이블은 모든 이벤트를 공통 구조로 저장합니다. 이벤트 타입에 따라 필요 없는 필드는 `NULL`이 될 수 있습니다. 예를 들어 `app_opened`는 `track_id`나 `play_id`가 필요 없지만, `track_play_started`는 `play_id`, `track_id`, `source_type`이 필요합니다.

---

## 분석 구성

SQL 집계는 먼저 생성된 이벤트 로그의 기본 분포를 확인한 뒤, 크게 세 가지 분석 흐름으로 구성했습니다.

### 0. 이벤트 분포 확인

#### Query 0. 이벤트 타입별 발생 수

`event_type`별 발생 수를 집계해 10개 이벤트 타입이 모두 생성됐는지 확인합니다. 이 결과는 이후 재생, 참여, 오류 분석을 보기 전에 데이터 커버리지를 점검하는 기본 검증 지표입니다.

### 1. 재생 경로 반응

사용자가 어떤 경로로 음악을 재생했고, 그 결과가 어떻게 끝났는지 확인합니다.

#### Query 1-1. 경로별 전체 반응

`source_type`별로 재생 수, 스킵 수, 완료 수, 스킵률, 완료율을 집계합니다.

분석 대상 경로는 다음과 같습니다.

```text
search
recommendation
autoplay
playlist
```

이 쿼리는 전체 사용자를 기준으로 재생 경로별 반응을 보는 기본 분석입니다.

#### Query 1-2. 연령대별 경로 반응

`events`와 `users`를 join해 `age_group`과 `source_type`별 재생 반응을 집계합니다.

이 분석은 기존의 전체 source_type 분석을 연령대 기준으로 나누어 보는 drill-down 분석입니다. 실제 연령대별 행동 차이를 주장하기 위한 것이 아니라, dimension table을 활용한 join 분석이 가능하다는 것을 보여주기 위한 목적입니다.

---

### 2. 저장·플레이리스트 참여

사용자가 단순히 음악을 듣는 것 외에 보관함이나 플레이리스트 기능을 얼마나 사용했는지 확인합니다.

#### Query 2-1. 참여 이벤트 전체 현황

다음 이벤트 타입별 발생 수를 집계합니다.

```text
track_liked
track_saved
playlist_created
track_added_to_playlist
playlist_play_started
```

이 분석은 전체 사용자 기준으로 어떤 참여 행동이 얼마나 발생했는지 확인하는 기본 분석입니다.

#### Query 2-2. 성별 참여도

`events`와 `users`를 join해 `gender`별 참여 이벤트 수를 계산합니다.

단순 count만 보면 그룹별 사용자 수나 재생 수 차이에 영향을 받을 수 있으므로, 다음 지표를 함께 계산합니다.

```text
engagement_event_count
engagement_per_user
engagement_rate
```

`engagement_event_count`는 좋아요, 저장, 플레이리스트 생성, 곡 추가, 플레이리스트 재생 시작 이벤트를 합산한 값입니다.

`engagement_per_user`는 사용자 1명당 평균 참여 이벤트 수이고, `engagement_rate`는 재생 수 대비 참여 이벤트 비율입니다.

---

### 3. 사용량·오류 흐름

시간과 네트워크 환경에 따라 이벤트 수와 오류율이 어떻게 나타나는지 확인합니다.

#### Query 3-1. 시간대별 사용량·오류

시간대별 전체 이벤트 수, 재생 수, 오류 수, 오류율을 집계합니다.

이전 버전에서는 특정 시간대 사용량이 많아지도록 가중치를 둘 수 있었지만, 개선 버전에서는 실제 서비스 분포를 임의로 가정하지 않기 위해 시간대 가중치를 제거했습니다. 따라서 이 분석은 실제 트래픽 패턴을 설명하기보다, 시간 기준 집계와 오류율 계산이 가능한지 확인하는 용도입니다.

#### Query 3-2. 네트워크별 오류율

`network_type`별 재생 수, 오류 수, 오류율을 계산합니다.

`playback_error`는 재생 품질과 관련된 이벤트이므로, 네트워크 환경별 오류율을 확인하는 분석을 포함했습니다. 다만 실제 네트워크별 장애율을 재현한 것이 아니라 synthetic data에서 네트워크 필드와 오류 이벤트를 함께 집계하는 예시입니다.

---

## 시각화

SQL 집계 결과는 CSV 파일로 저장하고, 각 결과를 PNG 차트로 시각화했습니다.

차트는 분석 결과를 빠르게 확인하기 위한 용도이며, 실제 서비스 인사이트를 주장하기 위한 결과는 아닙니다. 특히 synthetic data이므로 특정 연령대, 성별, 네트워크 환경이 실제로 더 좋은 반응을 보인다고 해석하지 않습니다.

---

## 구현하면서 고민한 점

### 1. 이벤트를 얼마나 현실적으로 만들 것인가

처음에는 각 이벤트에 고정 확률을 두고 생성했습니다. 예를 들어 재생 완료, 스킵, 오류의 비율을 정해두거나, 특정 시간대에 이벤트가 더 많이 발생하도록 가중치를 두는 방식입니다.

이 방식은 결과가 안정적으로 나오지만, 표본이 많아질수록 처음 정한 비율에 너무 가깝게 수렴합니다. 그러면 분석 결과가 실제로 관측된 결과라기보다 처음부터 의도한 결과처럼 보일 수 있습니다.

그래서 개선 버전에서는 강한 고정 가중치를 줄였습니다. 이벤트의 순서와 가능 여부는 hard rule로 유지하되, 재생 결과나 참여 행동은 실행 단위와 세션 단위의 랜덤 성향으로 생성하도록 바꿨습니다.

이렇게 하면 `autoplay`가 첫 재생에 나오거나, 재생하지 않은 곡에 좋아요를 누르는 것처럼 말이 안 되는 이벤트는 막으면서도, 결과가 특정 고정 비율에 과도하게 맞춰지는 문제를 줄일 수 있습니다.

### 2. events 단일 테이블로 충분한가

초기에는 `events` 단일 테이블만 사용했습니다. 이벤트 생성, 저장, 집계, 시각화라는 과제의 기본 요구사항을 검증하기에는 이 구조가 단순하고 안정적이었습니다.

하지만 `events` 테이블 안의 `user_id`, `track_id`, `playlist_id`만으로는 사용자 속성이나 곡/플레이리스트 정보를 활용한 분석이 어렵습니다.

그래서 개선 버전에서는 `users`, `tracks`, `playlists` 테이블을 추가했습니다. 이를 통해 이벤트 로그를 단순히 세는 것에서 나아가, 연령대별 재생 경로 반응이나 성별별 참여도처럼 join 기반의 세부 분석을 할 수 있도록 확장했습니다.

### 3. 어떤 테이블까지 만들 것인가

플레이리스트 안에 어떤 곡이 들어 있는지까지 표현하려면 `playlist_tracks` 같은 별도 테이블을 추가할 수 있습니다. 하지만 이번 과제의 중심은 음악 서비스 전체 DB를 완성하는 것이 아니라 이벤트 로그 파이프라인을 구현하는 것입니다.

따라서 이번 버전에서는 `playlist_tracks`는 제외하고, `playlists` 테이블은 플레이리스트 메타데이터를 저장하는 역할로 제한했습니다.

또한 `popularity_bucket`, `playlist_type`, `is_public`처럼 해석 기준이 모호하거나 현재 분석에 직접 쓰이지 않는 컬럼은 제외했습니다. 테이블을 실제 서비스처럼 보이게 만드는 것보다, 현재 분석 목적에 맞는 필드만 유지하는 것이 더 적절하다고 판단했습니다.

### 4. 분석 결과를 얼마나 해석할 것인가

이 프로젝트의 데이터는 실제 사용자 로그가 아니라 synthetic data입니다. 따라서 분석 결과를 실제 서비스 인사이트처럼 강하게 해석하지 않도록 주의했습니다.

예를 들어 특정 연령대의 완료율이 더 높게 나오거나, 특정 성별의 참여도가 높게 나오더라도 이는 실제 사용자 행동을 의미하지 않습니다. 이 프로젝트에서 중요한 것은 특정 결과 자체가 아니라, 이벤트를 생성하고 저장한 뒤 SQL로 집계하고 시각화하는 end-to-end 파이프라인이 동작한다는 점입니다.

---

## 구현하지 않은 부분과 향후 개선

이번 버전에서는 기존 이벤트와 쌍을 이루는 lifecycle event는 구현하지 않았습니다.

예를 들어 실제 서비스에서는 다음과 같은 이벤트가 추가될 수 있습니다.

| 현재 이벤트 | 추가할 수 있는 pair event | 확장 의미 |
|---|---|---|
| `track_liked` | `track_unliked` | 좋아요의 현재 상태와 순증가량 계산 |
| `track_saved` | `track_unsaved` | 보관함 저장 상태 변화 추적 |
| `playlist_created` | `playlist_deleted` | 현재 활성 플레이리스트 수 계산 |
| `track_added_to_playlist` | `track_removed_from_playlist` | 플레이리스트 내부 곡 구성 변화 추적 |
| `track_play_started` | `track_paused`, `track_resumed` | 재생 중단과 재개 흐름 분석 |

이 이벤트들을 추가하면 단순히 이벤트 발생 수를 세는 것에서 나아가, 현재 상태와 순변화를 계산할 수 있습니다. 예를 들어 `track_liked`와 `track_unliked`를 함께 사용하면 단순 좋아요 클릭 수가 아니라 현재 좋아요가 유지되고 있는 곡 수를 계산할 수 있습니다.

다만 이런 이벤트를 제대로 구현하려면 사용자별, 트랙별, 플레이리스트별 상태를 관리해야 합니다. 예를 들어 좋아요를 누르지 않은 곡에 `track_unliked`가 발생하면 안 되고, 이미 삭제된 플레이리스트에 곡을 추가하면 안 됩니다.

이번 과제에서는 이벤트 생성, 저장, join 기반 분석, 시각화까지의 작은 파이프라인을 안정적으로 완성하는 것을 우선했기 때문에, pair event는 향후 개선사항으로 남겼습니다.
