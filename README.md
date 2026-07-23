# K-pop Stars Static Site Generator

한국어 기반 K-pop 아티스트 정적 사이트 생성기입니다. Wikipedia 요약, Google News RSS, 안전한 외부 미디어 링크, 자동 리뷰 요약 및 단일 배포용 HTML 생성을 지원합니다.

## 주요 기능

- 아티스트별 정적 페이지 생성
- `site_output/main_html/kpop_stars.html` 단일 배포용 메인 페이지 생성
- Wikipedia 요약 자동 수집 (`ko`, `en`)
- Google News RSS 기반 최신 뉴스 링크 수집 및 정렬
- 저작권 안전성 강화: 이미지/영상은 직접 호스팅하지 않고 외부 공식 경로로 연결
- 원본 기반 리뷰 텍스트 생성 및 페이지 내 표시
- 페이지 HTML/CSS 자동 최소화(minify)
- robust 날짜 파싱(`dateutil`)으로 뉴스 정렬
- AdSense/광고 슬롯을 위한 템플릿 자리 표시자 제공

## 폴더 구조

- `src/` - Python 실행 코드
  - `extractor.py` - 아티스트 데이터를 추출하여 `stars/<artist>/data.json` 생성
  - `builder.py` - 템플릿과 데이터를 조합해 정적 사이트 생성
  - `summarizer.py` - 외부 기사 요약 생성 도우미
  - `http_utils.py` - HTTP 요청 재시도 및 간단한 rate limiting
  - `crawler.py` - Google News RSS 크롤러
  - `build_site.py` - 전체 사이트 빌드 및 `--new`/`--update` CLI
  - `watch_and_build.py`, `watch_and_build_inotify.py` - 자동 빌드 워처
- `templates/` - Jinja2 HTML 템플릿
- `static/` - CSS 및 정적 자산
- `site_output/` - 생성된 정적 출력물

## 설치 및 의존성

```bash
cd /home/kwlsrua/ad_revenue/k-pop_star
make install
```

`requirements.txt`에는 다음이 포함되어야 합니다:

- requests
- beautifulsoup4
- jinja2
- watchdog
- python-dateutil
- htmlmin
- csscompressor

## 사용 방법

### 1. Make로 아티스트 데이터 추출

```bash
make extract ARTIST="소녀시대"
```

`stars/소녀시대/data.json` 파일이 생성되고, Wikipedia 요약 및 뉴스 링크가 저장됩니다.

### 2. Make로 사이트 빌드

```bash
make build
```

이 명령은 다음을 생성합니다:

- `site_output/main_html/kpop_stars.html`
- `site_output/<artist>/index.html`
- `site_output/static/styles.css`

### 3. Make로 새 아티스트 추가 및 빌드

```bash
make new ARTIST="아티스트 이름"
```

### 4. Make로 전체 업데이트 실행

```bash
make update
```

### 5. Make로 워치 모드 실행

폴링 방식:

```bash
make watch
```

inotify 방식:

```bash
make watch-inotify
```

## 저작권 및 AdSense 안전성

이 프로젝트는 저작권 문제를 최소화하도록 설계되었습니다:

- 이미지/영상 파일을 프로젝트에 직접 포함하지 않음
- `templates/artist.html` 및 기타 페이지에서 외부 공식 검색 링크만 제공
- 뉴스 콘텐츠는 제목, 링크, 출처 및 발행일 메타데이터만 저장
- 자동 요약은 본문을 그대로 복사하지 않고 짧은 변환 요약 형태로 생성
- 아티스트 페이지에 저작권 안전 정책 설명을 명시적으로 표시

광고를 포함하려면 템플릿 내 `<!-- Ad placeholder -->` 또는 `ad_*` 변수 자리에 실제 AdSense/광고 스크립트를 추가하세요.

## 템플릿 및 스타일

- `templates/index.html` - 넷플릭스 스타일 메인 랜딩 페이지
- `templates/artist.html` - 아티스트 정보, 미디어 링크, 뉴스 탭 구조
- `templates/media.html` - 외부 미디어 검색 링크 전용 페이지
- `static/styles.css` - 반응형 다크 UI 디자인

## 자동 빌드 (옵션)

새 아티스트가 `stars/` 폴더에 추가되면 자동으로 빌드하려면 다음 파일을 사용하세요:

- `src/watch_and_build.py`
- `src/watch_and_build_inotify.py` (requires `watchdog`)

### 예시: 시스템 서비스로 실행

```ini
[Unit]
Description=Kpop site watcher

[Service]
WorkingDirectory=/home/kwlsrua/ad_revenue/k-pop_star
ExecStart=/usr/bin/python3 /home/kwlsrua/ad_revenue/k-pop_star/src/watch_and_build_inotify.py
Restart=always

[Install]
WantedBy=multi-user.target
```

## 개발자 노트

- `src/extractor.py`는 Wikipedia 요약과 Google News RSS를 이용해 아티스트별 JSON 데이터를 생성합니다.
- `src/summarizer.py`는 외부 기사 URL에서 본문을 추출한 뒤 짧은 요약을 만듭니다.
- `src/builder.py`는 템플릿 렌더링, HTML/CSS 압축, 뉴스 정렬, 단일 파일 배포를 담당합니다.
- `src/build_site.py`는 전체 빌드 플로우와 `--new` / `--update` CLI를 관리합니다.

## 기여

- 새로운 아티스트 추가 지원
- 외부 링크 안정성 개선
- 추가 언어 지원
- 광고 및 배너 슬롯 확장
- 뉴스 요약/기사 출처 검수 강화

## 라이선스

프로젝트에 명시된 라이선스를 적용하거나, 필요한 경우 별도 라이선스를 추가하세요.
