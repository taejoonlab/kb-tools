<!--
trigger:  원저 연구 논문 PDF 1개를 Obsidian MD 노트로 변환할 때
input:    PDF 파일 경로 ({lang}/pdf/*.pdf, -review 접미사 없는 것)
output:   {lang}/articles/{Author}{Year}_{Journal}_{Keyword}.md
          {lang}/pdf/notes/{stem}.md + {stem}.img/   (pdf2md 전문 노트 + 그림, gitignore)
script:   pdf2md/pdf2md.sh (또는 pdf2md.ps1), pdf2md/rename_notes.py   (process_pdf.py는 legacy)
related:  SKILL_REVIEW.md (리뷰 논문), SKILL_PROTOCOL.md (방법 프로토콜), SKILL_CLASS.md (수업용),
          SKILL_MONTHLY.md (대량 처리), SKILL_RAWDATA.md (raw-data accession / RawDataAvailable 태그)
-->

# PDF → Obsidian MD Workflow

## 개요
PDF 논문을 읽고 Obsidian용 MD 노트를 생성하는 자동화 워크플로우

## 1회 설정
```bash
pip install pymupdf4llm          # pdf2md (pymupdf 포함)
pip install rapidocr             # 선택: 스캔 PDF OCR
```
Ubuntu/WSL2에서 system pip가 막혀 있으면 venv 사용 — `pdf2md/README.md` 참조.

## 사용법

### Step 0: PDF 분류 (연구 vs 리뷰 vs 프로토콜)
PDF를 **원저 연구**·**리뷰 논문**·**방법 프로토콜**로 분류한다.

| 구분 | 파일명 접미사 | MD 노트 위치 | 스킬 |
|------|-------------|-------------|------|
| 원저 연구 | `(FirstAuthor)(Year)_(Journal).pdf` | `ko/articles/` | `SKILL.md` |
| 리뷰 논문 | `(FirstAuthor)(Year)_(Journal)**-review**.pdf` | `ko/reviews/` | `SKILL_REVIEW.md` |
| 방법 프로토콜 | `(FirstAuthor)(Year)_(Journal)**-protocol**.pdf` | `ko/protocols/` | `SKILL_PROTOCOL.md` |

**리뷰 판별 기준**: 제목·초록에 "review" 명시, "VIEWPOINT" 등 opinion 형식, 기존 문헌 종합·분석 논문
**프로토콜 판별 기준**: 프로토콜 전문지(Nature Protocols·STAR Protocols·Methods in Molecular Biology·
Current Protocols·Bio-protocol·JoVE 등) 게재본, 또는 절차(step-by-step / Timing / Troubleshooting) 중심 how-to 논문

> 리뷰 논문 처리는 **`SKILL_REVIEW.md`**, 방법 프로토콜 처리는 **`SKILL_PROTOCOL.md`** 참조

### Companion Files: Supplement (-sm) / News (-news)

일부 PDF는 원저 연구의 **추가 자료(Supplement)** 또는 **소개 글(Brief/News/News & Views/Comment)** 이다.
이런 경우 다음 규칙으로 처리한다:

| 유형 | 접미사 | 예시 | 설명 |
|------|--------|------|------|
| Supplement | `-sm` | `Gillmore2021_NEJM_ATTR-Intellia-sm.pdf` | Supplementary Appendix, Supporting Information 등 원 논문의 부속 자료 |
| News/Comment | `-news` | `Conti2018_GenomeMedicine-news.pdf` | 특정 논문을 소개/해설하는 Brief, News & Views, Comment, Editorial |

**식별 기준**:
- `-sm`: 첫 페이지에 "Supplementary Appendix", "Supporting Information", "This appendix has been provided…" 명시
- `-news`: 첫 페이지에 "COMMENT", "News & Views", "Editorial summary" 등의 라벨

**Extract 병합 규칙**:
- Companion 파일의 추출 텍스트는 **원 논문의 extract에 추가(append)** 한다.
- 최종 extract는 원 논문을 기준으로 하나의 파일로 통합된다.
- `extract/`의 원 논문 블록(`===== <note-stem> =====`) 안에 companion 노트(`notes/{MainStem}-sm.md` 등) 전문을
  `===== [SM] ... =====` 또는 `===== [NEWS] ... =====` 구분자와 함께 이어 붙인다.
- `rename_notes.py plan`은 해설 기사 자체의 DOI를 찾으므로, `-sm`/`-news` 행은 **원 논문**의 author/year/journal/keyword로 고친다.

**파일명 규칙**:
- Supplement: 원 논문의 파일명에 `-sm`을 추가 (`{MainStem}-sm.pdf`)
- News/Comment: 원 논문의 파일명에 `-news`를 추가 (`{MainStem}-news.pdf`)
- 여러 논문을 참조하는 Comment의 경우, 가장 관련된 논문의 extract에 병합

### Step 1: pdf2md로 전문 노트 + 그림 생성
```bash
bash tools/pdf2md/pdf2md.sh ko/pdf --lite                                        # Linux / WSL2
powershell -ExecutionPolicy Bypass -File tools\pdf2md\pdf2md.ps1 -Dir ko\pdf -Lite   # Windows
```
- PDF **전체**를 `ko/pdf/notes/{stem}.md`(텍스트 전용)와 `ko/pdf/notes/{stem}.img/`(그림)로 변환한다.
  그림은 md 안에 `[IMAGE: {stem}.img/{stem}.pdf-0003-02.jpg]` 텍스트 줄로 남는다(파일명에 페이지 번호).
- 이미 `notes/{stem}.md`가 있는 PDF는 건너뛰므로 여러 번 실행해도 된다. 실패한 PDF는 끝에 목록으로 출력된다.
- 스캔 PDF는 rapidocr가 설치돼 있으면 자동 OCR된다.

> **왜 바꿨나**: legacy `process_pdf.py`는 앞 30페이지만 읽고 추출본도 50,000자에서 잘라,
> 후반부(Methods·Results·Data Availability)가 빠진 채 노트가 작성됐다. pdf2md 노트는 전문이고 PDF보다
> 토큰이 훨씬 적으며, 그림은 필요한 것만 열어 볼 수 있다.

### Step 1b: 노트를 읽고 PDF·노트 이름 정리 (`rename_notes.py`)
```bash
python3 tools/pdf2md/rename_notes.py plan ko/pdf          # -> ko/pdf/notes/rename_plan.tsv
```
- 노트 앞부분과 Crossref 제목을 대조해 DOI를 **검증**한 뒤(첫 DOI가 참고문헌인 경우가 많음) 저자(제1저자 성)·
  연도(인쇄본)·저널(`doi_journal_map.json`)·유형(article/review/protocol/sm/news)을 채운다.
- **LLM이 할 일**: `rename_plan.tsv`의 각 행에 대해 `notes/{stem}.md`의 제목·초록을 읽고
  1. `keyword`를 채운다(주제 단어를 `+`로 연결, 예 `scRNAseq+Chondrocyte+OA`).
  2. `type`이 Step 0 기준에 맞는지 확인한다(예: "Step-by-step protocol" → `protocol`).
  3. `check` 열의 항목을 확인·수정한다:
     `NO-VERIFIED-DOI`(모든 필드 직접 입력), `doi-from-title-search`, `group-or-no-author`(컨소시엄 등),
     `journal-crossref-*`(약어 확인 후 `doi_journal_map.json`에 추가), `preprint-match`(DOI 없는 저널의 프리프린트가
     잡힘 → 실제 저널로 수정), `existing name changes`, `news`/`sm`(**원 논문**의 author/year/journal/keyword 사용 →
     `{MainStem}-news`, `{MainStem}-sm`).
- 확인 후 적용:
```bash
python3 tools/pdf2md/rename_notes.py apply ko/pdf --dry-run
python3 tools/pdf2md/rename_notes.py apply ko/pdf \
  --check-dir ko/articles --check-dir en/articles --check-dir ko/reviews --check-dir ko/protocols
python3 tools/pdf2md/rename_notes.py undo ko/pdf          # 마지막 apply 되돌리기
```
- apply는 PDF·`{stem}.md`·`{stem}.img/`·그림 파일·md 안 `[IMAGE:]` 경로를 **같은 stem**으로 바꾼다
  (pdf2md는 `notes/{stem}.md` 존재로 skip을 판단하므로 PDF와 노트 stem이 같아야 한다).
- 잘못된 토큰·`Unknown`/`XXXX`·중복 대상(대소문자 무시)·기존 파일·`--check-dir`의 기존 노트가 하나라도 있으면
  **아무것도 바꾸지 않는다**. 따라서 여러 PDF를 한 번에 정리해도 덮어쓰기가 생기지 않는다.
- `keyword`가 빈 행은 건너뛴다(프로젝트 범위 밖 PDF는 비워 두면 그대로 남음).
- **`mv`로 수동 rename 하지 말 것** — 노트·그림과 이름이 어긋난다. 수정은 plan을 고친 뒤 apply로 한다.

### Step 2: MD 내용 생성 (LLM에 요청)
**원저 연구 논문만** 이 스킬로 처리한다. 리뷰 논문은 `SKILL_REVIEW.md`를 사용한다.

- 입력은 `ko/pdf/notes/{stem}.md` **전체**다. 일부만 읽고(앞부분·`head`·길이 제한) 노트를 쓰지 않는다.
  파일이 커서 한 번에 못 읽으면 나눠서 끝까지 읽는다(Methods·Results·Data Availability·Figure legend 포함).
- 그림은 `[IMAGE: ...]` 줄의 파일(`ko/pdf/notes/{stem}.img/...`)을 **필요할 때만** 열어 본다
  (Figure legend만으로 부족한 결과 해석 등).
- 노트 파일명은 PDF stem에서 `-review`/`-protocol`을 뺀 것이다(`{Author}{Year}_{Journal}_{Keyword}.md`).

### Tag 입력 필수
MD 파일 생성 전, **반드시 태그(읽은 년월, YYYY-MM 형식)를 입력**받는다.
- LLM이 사용자에게 묻는다. 답이 없거나 "기본"이면 오늘 날짜 기준 태그(`YYYY-MM`)를 쓴다.
- YAML frontmatter에 `tags: [YYYY-MM]` 형식으로 포함된다.

추출된 텍스트를 읽고 아래 형식으로 `ko/articles/` 에 Obsidian markdown 파일을 생성:

```
---
tags: [YYYY-MM]                          # raw data 자가 기탁 시 RawDataAvailable 추가
extract: YYYY-MM-DD
extract_file: extract/YYYY-MM-DD_pNN.txt
raw_data:                                # (선택) self-deposited accession만, 없으면 생략
  - "GEO: GSE######"
log:
  - "YYYY-MM-DD · create · <Model> (<Tool>)"
---

# 논문 제목

## Citation (NLM)
저자. 제목. 저널. 연도;권(호):쪽. doi:xxx

**DOI:** [URL](URL)

---

## Background
(연구 배경, 문제 제기)

---

## Key Experiment Methods
(주요 실험 방법)

---

## Results
(주요 결과)

---

## Perspective
(의의, 한계, 향후 과제)

---

## Data Availability
(본문에 raw-data accession이 있을 때만. self/cited 구분해 기재 — SKILL_RAWDATA.md 참조)

참고 텍스트 파일: `extract_file` frontmatter가 가리키는 파일 (아래 "추출 텍스트 통합·분할" 참조)
```

### extract_file 필수
frontmatter에 `extract_file`을 기록하여 노트↔원문 추출 텍스트를 연결한다.
- 값은 통합 추출본(분할 시 해당 part 파일)의 경로: `extract/YYYY-MM-DD_pNN.txt`
- 해당 파일 안에서 `===== <note-stem> =====` 앵커로 이 논문 블록을 찾을 수 있다.
- 블록 내용은 pdf2md 노트 전문이다. 노트를 작성한 뒤 추가한다(앵커는 `-review`/`-protocol`을 뺀 노트 stem):
```bash
pdf=Liu2021_FrontCellDevBiol_EIImbalance+Schizophrenia-review      # ko/pdf/notes/ 의 stem
note=${pdf%-review}; note=${note%-protocol}                          # 노트 stem
{ printf '===== %s =====\n\n' "$note"; cat "ko/pdf/notes/$pdf.md"; printf '\n\n=====\n\n'; } \
  >> "extract/$(date +%F).txt"
```

### log 필수 (에이전트 변경 이력)
frontmatter의 `log`는 **에이전트가 노트를 생성/수정할 때마다 한 줄씩 append**하는 변경 이력이다.
- 형식: `"<YYYY-MM-DD> · <action> · <Model> (<Tool>)[ · <변경내용>]"` (예: `create`, `edit`, `rename`, `retag`)
- 구분자는 `·` 사용(`:` 은 YAML 오파싱 유발하므로 피함), 오래된 순으로 아래에 추가, 기존 항목은 절대 수정하지 않음
- 최초 생성 시 `create` 항목 1개로 시작한다. 사람용 provenance footer(`*Processed by …*`)와 별개로, `log`는 기계 판독용 변경 이력이다.

### Raw-data accession (RawDataAvailable) — 권장
추출 텍스트에 GEO/SRA/ENA/DDBJ/PRIDE-ProteomeXchange/ArrayExpress/MassIVE accession이 있으면
노트에 기록한다. **이 논문이 직접 기탁한(self-deposited) 데이터**만 `raw_data:` frontmatter와
`RawDataAvailable` 태그로 표시하고, **인용·재사용(cited) accession**은 본문 `## Data Availability`
섹션에만 구분해 넣는다. 판정 신호구·형식·`scan_accessions.py` 사용법은 **`SKILL_RAWDATA.md`** 참조.
en/ko 미러 양쪽에 동일하게 반영하고 `log`에 edit 항목을 append한다.

여러 노트를 처리할 때 원저만 고르려면(리뷰·프로토콜·companion은 각 스킬로):
```bash
for f in ko/pdf/notes/*.md; do
  base=$(basename "$f" .md)
  [[ "$base" == *-review || "$base" == *-protocol || "$base" == *-sm || "$base" == *-news ]] \
    && echo "SKIP: $base" && continue
  echo "PROCESS: $base"
done
```

### 여러 PDF 처리
pdf2md와 `rename_notes.py`는 폴더 단위로 동작하고 충돌 검사가 내장돼 있어 여러 PDF를 한 번에 정리해도 된다.
노트 내용(Step 2)은 논문마다 노트 전문을 읽고 1개씩 작성한다. 대량 처리 절차는 `SKILL_MONTHLY.md` 참조.

> legacy `process_pdf.py`(텍스트 30페이지·50,000자 제한, 이름 자동 추천 부정확)는 새 작업에 쓰지 않는다.

### Step 3: LLM 처리 메타데이터 기록

모든 MD 파일 하단에 LLM 처리 정보를 기록한다. Perspective 섹션 뒤에 `---`로 구분하여 추가:

```
---

*Processed by **{LLM_MODEL}** ({TOOL}) on {YYYY-MM-DD}*
```

예시:
```
---

*Processed by **Qwen3.6 Plus** (opencode-go) on 2026-06-20*
```

- `{LLM_MODEL}`: 사용한 LLM 모델명 (예: `Qwen3.6 Plus`, `Claude Sonnet 4`, `GPT-4o`) — 도구명과 구분하여 정확한 모델명 기재
- `{TOOL}`: 사용한 도구 (예: `opencode-go`, `Claude Code`)
- `{YYYY-MM-DD}`: 처리 완료일

목적: (1) 노트 생성에 사용된 LLM 추적, (2) 향후 업데이트 시 동일 모델로 일관성 유지, (3) vault의 provenance 기록.

```bash
# 개별 파일
printf '\n---\n\n*Processed by **Qwen3.6 Plus** (opencode-go) on 2026-06-20*\n' >> articles/filename.md

# 배치 추가
for f in {ko,en}/articles/*.md; do
  printf '\n---\n\n*Processed by **%s** (%s) on %s*\n' "$MODEL" "$TOOL" "$DATE" >> "$f"
done
```

### Step 4: Commit & Push

```bash
# tools submodule (변경 있을 때)
cd tools && git add -A && git commit -m "..." && git push origin main && cd ..

# vault
git add -A && git commit -m "{action}: {lang} {description}" && git push origin main
```

commit 메시지 형식: `{action}: {lang} {description}` (예: `add: en Wu2021_NatComm`, `edit: ko Haseeb2021_PNAS`)

## 파일 구조
```
ko/pdf/                                              # 미처리 PDF (gitignore)
├── (FirstAuthor)(Year)_(Journal)_(Keyword).pdf           # 원저 연구 (rename_notes.py가 정리)
├── (FirstAuthor)(Year)_(Journal)_(Keyword)-review.pdf    # 리뷰 논문
├── (FirstAuthor)(Year)_(Journal)_(Keyword)-protocol.pdf  # 방법 프로토콜
├── (MainStem)-sm.pdf                                     # Supplement (부속 자료)
├── (MainStem)-news.pdf                                   # News/Comment (소개 글)
├── done/                                            # 노트 완료된 PDF (노트 stem 이름으로)
│   ├── (FirstAuthor)(Year)_(Journal)_(Keyword).pdf  # 원저·뉴스
│   └── review/(FirstAuthor)(Year)_(Journal)_(Keyword).pdf  # 리뷰
└── notes/                                           # 작업 아티팩트 (gitignore)
    ├── {stem}.md                                    # pdf2md 전문 노트 (PDF와 같은 stem)
    ├── {stem}.img/                                  # 그림 ({stem}.pdf-PPPP-NN.jpg)
    ├── rename_plan.tsv                              # rename_notes.py plan 결과 (keyword 입력)
    └── rename_log.tsv                               # apply 기록 (undo용)
ko/articles/
└── (FirstAuthor)(Year)_(Journal)_(Keyword).md       # 원저 연구 노트 (이 스킬)
ko/reviews/
└── (FirstAuthor)(Year)_(Journal)_(Keyword).md       # 리뷰 노트 (SKILL_REVIEW.md)
en/articles/
└── (FirstAuthor)(Year)_(Journal)_(Keyword).md       # 영어 번역 (원저만)
extract/                                             # 통합 추출 텍스트 (git tracked)
└── (YYYY-MM-DD)_pNN.txt                             # 날짜별, ~2MB 단위 분할
```

**파일명**: `_(Keyword)` 주제 접미사는 **필수**다(여러 단어는 `+`로 연결, 예 `Anderson2016_Nature_SCI+Mouse+Astrocytes`). 원저·리뷰·수업·뉴스 모든 타입의 MD 파일명에 동일하게 적용한다. 저널은 표준 약어 사용.

**추출 텍스트 통합·분할**:
- 노트를 작성한 논문들의 추출 텍스트를 날짜별 `extract/YYYY-MM-DD.txt` 하나로 통합한다(git tracked).
- 파일이 커지면(수 MB) `extract/YYYY-MM-DD_pNN.txt`로 분할한다.
- 각 논문 블록의 앵커는 **노트 stem**으로 한다: `===== <note-stem> =====` (노트의 `extract_file`이 가리키는 part에서 이 앵커로 검색).

**PDF 정리(done)**:
- 노트를 작성한 PDF는 `{lang}/pdf/done/`으로 옮기고 노트 stem 이름으로 rename한다(리뷰는 `done/review/`).
- 프로젝트 범위 밖이라 노트를 만들지 않은 PDF는 `{lang}/pdf/`에 남겨 별도 검토한다.

**Companion 파일 처리 요약**:
- Supplement(`-sm`)와 News/Comment(`-news`)는 PDF 파일명에 접미사를 추가하여 표시
- Extract 텍스트는 `extract/`의 원 논문 블록에 companion 노트 전문을 병합
- 독립형 뉴스(News Highlights, Market Reports 등)는 `(Journal)(Year)-news-(Keyword).pdf` 형식으로 별도 관리

각 MD 파일의 최종 구조:
```
# Title
## Citation (NLM)
...
## Background
...
## Key Experiment Methods
...
## Results
...
## Perspective
...
## Data Availability          # raw-data accession이 있을 때만 (SKILL_RAWDATA.md)
...
---
*Processed by **{LLM}** ({Tool}) on {date}*
```

## 주의사항 (Batch Processing Lessons)
- **노트는 전문을 읽고 작성**: `notes/{stem}.md`를 일부만 읽고 쓰지 않는다(legacy 추출본의 30페이지·50,000자 잘림 문제의 재발 방지)
- **이름 정리는 `rename_notes.py`로만**: 수동 `mv`는 노트·그림과 stem이 어긋나고 덮어쓰기 위험이 있다. apply는 충돌 시 전체 중단
- **리뷰 구분**: 리뷰 논문은 `-review.pdf` 접미사, `ko/reviews/`에 별도 생성 (`SKILL_REVIEW.md` 참조). plan의 `type` 추정은 반드시 확인
- **저자**: Crossref 제1저자 성. 컨소시엄(`group-or-no-author`)·DOI 미검증 행은 노트의 저자 목록으로 직접 확인
- **저널 매핑**: `doi_journal_map.json`에 없는 저널은 Crossref 약어로 채워지고 `check`에 표시됨 → 약어 확인 후 map에 추가
- **DOI 없는 저널**: 같은 제목의 프리프린트가 잡힐 수 있음(`preprint-match`) → 실제 게재 저널로 수정
- **2개 언어 디렉토리**: MD 노트는 `{lang}/articles/`에 생성 (en/ko bilingual mirror)
- **bilingual mirror 필수**: 원저 연구는 항상 `ko/articles/`와 `en/articles/` 쌍으로 생성

## 품질 검증 (Metadata/Content QA) — 2026-07 kb-taejoon 감사에서 도출

파이프라인(예: GLM-5.1/opencode-go)이 생성한 노트에서 반복적으로 발견되는 메타데이터·본문 오류. 배치 처리 후 반드시 아래를 점검한다.

- **파일명 저자 = given name 오기**: citation의 `## Citation (NLM)` 제1저자 **성(surname)**이 정답. 예) "Lu Chih-Hao"인데 파일명 `Chih...`, "van de Kooij Bert"인데 `Bert...`. 복합 성은 소문자 결합(`vandeKooij`, `diLillo`, `deMenezes`).
- **placeholder 저자**: `ATCC`, `Unknown`, `Authors`, `This`, 저널명(`Nature`), 국가명 등 → citation에서 실제 저자로 rename.
- **연도 오류**: citation 연도가 정답이며 DOI 슬러그(`10.1038/s41586-026`=2026)로 교차 확인. 단 DOI가 오추출일 수 있으니 citation과 충돌 시 보류.
- **BROKEN_CIT**: citation이 `AUTHORS_PLACEHOLDER`거나 제목이 PDF 헤더 잡음("SCIE N C E A D V A NCES") → Crossref(`api.crossref.org/works/<DOI>` 또는 `?query.bibliographic=`)로 제목·citation·DOI 복구.
- **BODY_CORRUPT**: 제목/citation과 본문(Methods/Results)이 서로 다른 논문. **"citation=정답" 가정 금지** — 파일명+키워드+본문 다수결로 어느 쪽이 오염인지 판단(citation이 오염인 경우도 있음).
- **DOI가 다른 논문을 가리킴**: 중복/오염 노트에서 DOI가 실제와 다른 논문으로 연결될 수 있음 → 제목으로 Crossref 재조회해 실제 DOI 확정.
- **저널 토큰 정리(DOI 기준)**: DOI 접두사 → 표준 토큰 매핑(`doi_journal_map.json`)으로 파일명 저널 토큰 대조. 주의: coarse 접두사가 자매지를 병합함(`10.1093/nar`가 NAR Cancer=`narcan`/NAR Genom Bioinform=`nargab`까지, `10.1016/j.stem`이 Stem Cell Reports=`j.stemcr`까지). longest-prefix 우선 + 자매지 override 필요. 동일 저널 약어 변형만 자동 수정, 교차 저널은 citation로 개별 확인, 프리프린트(bioRxiv)·의도적 접미사(`Nature-Cas12a2`)는 제외.
- 참조 구현: kb-taejoon 리포의 `scripts/fix_journal_tokens.py`(+`scripts/journal_overrides.json`), `scripts/tag_needreview.py`. 자동 해결 불가 노트는 `Need4Review` 태그로 검토 큐 관리.
