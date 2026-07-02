# Synthetic Event Generation Randomization Notes

이 문서는 현재 `Music Streaming Event Log Pipeline`의 synthetic event generator가 어떤 방식으로 랜덤성을 부여하는지 정리한 자료입니다.

## 핵심 요약

현재 generator는 특정 분석 결과를 만들기 위한 고정 분포를 최대한 줄이고, hard rule과 session-level random behavior를 조합합니다.

유지하는 hard rule:

- 모든 session은 `app_opened`로 시작합니다.
- 모든 session은 최소 1개 이상의 playback flow를 가집니다.
- 각 playback flow는 `track_play_started` 이후 하나의 terminal event로 종료됩니다.
- terminal event는 `track_completed`, `track_skipped`, `playback_error` 중 하나입니다.
- terminal event는 같은 `play_id`, `track_id`, `source_type`을 공유합니다.
- `autoplay`는 첫 play에서 나오지 않습니다.
- `playlist` source_type은 같은 session에서 `playlist_play_started` 이후에만 나옵니다.
- `track_liked`, `track_saved`는 같은 session에서 이전에 재생된 track에 대해서만 나옵니다.
- `playback_error`로 끝난 현재 track에는 liked/saved를 생성하지 않습니다.

## RANDOM_SEED 정책

현재 기본 실행에서는 `RANDOM_SEED`를 고정하지 않습니다.

따라서 `.env` 또는 실행 환경에 `RANDOM_SEED`가 없으면 generator는 `random.Random(None)`으로 초기화되며, `docker compose up --build`를 실행할 때마다 synthetic data가 달라질 수 있습니다.

재현 가능한 결과가 필요하면 `.env.example`을 참고해 `.env` 파일에 다음과 같이 seed를 지정할 수 있습니다.

```text
RANDOM_SEED=42
```

이 경우 같은 설정과 같은 seed에서는 동일한 synthetic event generation 결과를 재현할 수 있습니다. 기본값을 고정하지 않은 이유는 제출용 기본 실행에서 특정 seed의 결과에만 과도하게 묶이지 않도록 하기 위해서입니다.

## 1. 시간 생성

이전 버전은 특정 시간대에 가중치를 두었습니다. 현재 버전은 시간대별 실제 트래픽 패턴을 가정하지 않기 위해 이 가중치를 제거했습니다.

현재 방식:

```python
latest_start = DATE_END - timedelta(hours=2)
total_seconds = int((latest_start - DATE_START).total_seconds())
return DATE_START + timedelta(seconds=rng.randrange(total_seconds + 1))
```

의미:

- session 시작 시간은 날짜 범위 안에서 균등 랜덤으로 생성합니다.
- session 내부 이벤트 순서를 보장하기 위해 종료 시각 직전 2시간은 session 시작 후보에서 제외합니다.
- 모든 event_time은 `2026-01-01 00:00:00` ~ `2026-01-07 23:59:59` 범위 안에 남습니다.

영향:

- `hourly_usage_error_rate.csv`와 시간대 차트는 실제 서비스 peak를 주장하는 것이 아니라 synthetic log의 시간 분포를 확인하는 용도입니다.

## 2. device_type / network_type 생성

device_type:

```python
device_type = rng.choice(["mobile", "desktop", "tablet"])
```

network_type:

```python
mobile  -> wifi 또는 cellular 중 균등 랜덤
desktop -> wifi 또는 ethernet 중 균등 랜덤
tablet  -> wifi 또는 cellular 중 균등 랜덤
```

의미:

- 특정 device-network 실제 비율을 가정하지 않습니다.
- device별 가능한 network 후보만 제한합니다.
- 가능한 후보 안에서는 균등 랜덤으로 선택합니다.

## 3. playback terminal outcome 생성

이전 버전은 `track_completed`, `track_skipped`, `playback_error`에 고정 비율을 사용했습니다. 현재 버전은 실행 단위 base와 session-level 흔들림을 사용합니다.

run-level base:

```python
run_error_base = uniform(0.03, 0.12)
run_skip_base = uniform(0.18, 0.40)
run_completion_base = 1 - run_error_base - run_skip_base
```

session-level probabilities:

```python
session_error_prob = clamp(run_error_base + uniform(-0.03, 0.03), 0.01, 0.18)
session_skip_prob = clamp(run_skip_base + uniform(-0.10, 0.10), 0.10, 0.55)
session_completion_prob = 1 - session_error_prob - session_skip_prob
```

보정:

- `session_completion_prob`이 0.30보다 낮으면 skip probability를 줄여 completion이 최소 0.30 이상이 되도록 합니다.

의미:

- source_type별 outcome 확률을 다르게 두지 않습니다.
- error가 completed/skipped와 같은 수준으로 발생하는 비현실적인 상황을 막기 위한 최소 제약은 둡니다.
- 특정 분석 결과를 만들기 위한 고정 outcome 비율은 사용하지 않습니다.

## 4. library action 생성

각 session마다 engagement 성향을 랜덤하게 샘플링합니다.

```python
engagement_bias = uniform(0.3, 1.7)
like_prob = clamp(uniform(0.03, 0.16) * engagement_bias, 0.01, 0.25)
save_prob = clamp(uniform(0.02, 0.14) * engagement_bias, 0.01, 0.22)
add_to_playlist_prob = clamp(uniform(0.01, 0.10) * engagement_bias, 0.00, 0.18)
```

의미:

- 모든 session이 같은 library action 확률을 공유하지 않습니다.
- 좋아요/저장/플레이리스트 추가는 session마다 다른 성향을 가집니다.
- `track_liked`, `track_saved`는 이전에 재생된 track에 대해서만 생성됩니다.
- 현재 playback flow가 `playback_error`로 끝났다면 그 track에는 liked/saved를 생성하지 않습니다.

## 5. playlist action 생성

각 session마다 playlist intent를 먼저 샘플링합니다.

```python
playlist_intent = rng.random() < uniform(0.05, 0.25)
```

playlist intent가 있는 session에서만:

```python
create_playlist_prob = uniform(0.05, 0.30)
playlist_start_prob = uniform(0.10, 0.45)
```

의미:

- playlist intent가 없는 session에서는 `playlist_created`, `playlist_play_started`를 생성하지 않습니다.
- playlist intent가 있어도 playlist action을 반드시 생성하지는 않습니다.
- `source_type=playlist`는 `playlist_play_started` 이후에만 가능합니다.
- `track_added_to_playlist`는 이미 생성된 playlist가 있을 때만 가능합니다.

## 6. source_type 선택

source_type 후보 규칙은 hard rule로 유지합니다.

```python
allowed = ["search", "recommendation"]
if flow_index > 0:
    allowed.append("autoplay")
if playlist_context_started:
    allowed.append("playlist")
return rng.choice(allowed)
```

의미:

- 첫 play는 `search` 또는 `recommendation`만 가능합니다.
- 두 번째 이후 play는 `autoplay`도 가능합니다.
- `playlist_play_started` 이후에는 `playlist`도 가능합니다.
- 가능한 후보 안에서는 균등 랜덤으로 선택합니다.
- source_type별 outcome 확률은 다르게 두지 않습니다.

## 7. coverage check

coverage check는 유지합니다.

목적:

- 모든 주요 event_type이 0건이 되는 상황을 막기 위한 최소 보정

하지 않는 것:

- 특정 event_type count를 맞추지 않습니다.
- 특정 source_type별 rate를 맞추지 않습니다.
- 특정 device/network/error 분포를 맞추지 않습니다.

coverage 보정이 필요한 경우에도 flow rule을 지키는 valid event만 추가합니다.

## 8. dimension metadata 생성

v2에서는 `users`, `tracks`, `playlists` dimension table을 생성합니다.

users:

```text
user_id: user_0001 형식
email: user_0001@example.com 형식
age_group: 18-24, 25-34, 35-44, 45+ 중 균등 랜덤
gender: male, female, non_binary, prefer_not_to_say 중 균등 랜덤
country: KR, US, JP, FR 중 균등 랜덤
subscription_type: free, premium 중 균등 랜덤
signup_date: 이벤트 기간 시작 전 날짜 중 랜덤
```

tracks:

```text
track_id: track_0001 형식
track_title: Track 0001 형식
artist_id: artist_0001~artist_0050 중 균등 랜덤
artist_name: artist_id 번호와 일치
genre: pop, hiphop, rock, jazz, classical, electronic, indie 중 균등 랜덤
duration_sec: 90~420 사이 정수 랜덤
```

playlists:

```text
playlist_created 이벤트가 발생할 때 playlists row를 함께 생성
owner_user_id: 해당 session user
playlist_name: Playlist 000001 형식
primary_genre: genre 목록 중 균등 랜덤
created_at: playlist_created event_time과 동일
```

초기 playlist seed는 별도로 만들지 않습니다. `playlist_tracks` 테이블도 만들지 않습니다. 현재 목적은 event FK 무결성과 기본 join 분석을 위한 최소 dimension 확장입니다.

## 현재 설계의 정확한 설명

다음 문장이 현재 구현을 가장 정확히 설명합니다.

> 본 프로젝트는 실제 Spotify 데이터나 실제 사용자 로그를 사용하지 않는 synthetic event log pipeline이다. 따라서 특정 device-network 비율이나 시간대별 트래픽 패턴을 실제 서비스 분포처럼 가정하지 않았다. 이벤트의 순서와 가능 여부는 hard rule로 제한하되, 발생 빈도와 결과는 session-level random behavior로 생성했다. 특히 playback outcome, library action, playlist action은 고정 비율이 아니라 실행 단위와 세션 단위의 랜덤 성향을 통해 생성되며, 이는 분석 결과가 사전에 정한 비율에 과도하게 수렴하는 것을 줄이기 위한 설계다.

## 한계

- 여전히 synthetic data이므로 실제 음악 서비스의 행동 분포를 대표하지 않습니다.
- run-level과 session-level 확률 범위는 "말이 안 되는 이벤트 분포를 피하기 위한 생성기 내부 제약"입니다.
- 실제 운영 데이터 분석이라면 이 generator 대신 실제 event ingestion, raw log storage, warehouse 적재, 품질 모니터링이 필요합니다.
