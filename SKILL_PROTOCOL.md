<!--
trigger:  방법 프로토콜 논문 PDF 1개를 Obsidian MD 노트로 변환할 때
          (파일명에 -protocol 접미사, 또는 저널이 Nature Protocols / STAR Protocols /
           Methods in Molecular Biology / Current Protocols / Bio-protocol / JoVE 등 프로토콜 전문지)
input:    inbox의 PDF ($KB_INBOX/*-protocol.pdf 또는 프로토콜 전문지 PDF, 기본 /mnt/d/pdf2md, vault 밖)
output:   (master vault kb-taejoon 기준)
          en/protocols/{Author}{Year}_{Journal}_{Keyword}.md      (기본, 영어)
          ko/protocols/{Author}{Year}_{Journal}_{Keyword}-ko.md   (요청 시에만, 한국어; -ko 접미사 필수)
          en/{Tag}.md 인덱스 항목, extract/YYYY-MM-DD_pNN.txt
          $KB_INBOX/notes/{stem}.md + {stem}.img/  (pdf2md 전문 노트, vault 밖)
script:   pdf2md/pdf2md.sh, pdf2md/rename_notes.py, pdf2md/archive_drive.py  (SKILL.md Step 1·1b·1c·5)
related:  SKILL.md (원저 연구), SKILL_REVIEW.md (리뷰 논문), SKILL_CLASS.md (수업용),
          SKILL_MONTHLY.md (대량 처리), SKILL_RAWDATA.md (raw-data accession / RawDataAvailable 태그)
-->

# PDF → Obsidian Protocol MD Workflow

## 개요
**방법 프로토콜 논문** PDF를 읽고 Obsidian용 MD 노트를 생성하는 워크플로우.
원저 연구(`SKILL.md`)·리뷰(`SKILL_REVIEW.md`)와 달리, 새로운 발견이나 문헌 종합이 아니라
**재현 가능한 실험/분석 절차 자체**에 초점을 맞춘다.

- 원저 연구 노트 → `en/articles/` (`SKILL.md`)
- 리뷰 노트 → `en/reviews/` (`SKILL_REVIEW.md`)
- **프로토콜 노트 → `en/protocols/{stem}.md`** (이 스킬, 기본 영어). 한국어는 요청 시에만 `ko/protocols/{stem}-ko.md`
- 전체 흐름(inbox `$KB_INBOX` → master vault kb-taejoon → Drive 보관)은 `SKILL.md` "현재 흐름" 참조.

## 프로토콜 판별 기준
- **저널**: Nature Protocols, STAR Protocols, Methods in Molecular Biology, Current Protocols,
  Bio-protocol, JoVE 등 프로토콜 전문지
- **형식**: "Protocol", "Step-by-step", "Procedure", "Timing", "Troubleshooting", "Anticipated results"
  등 절차 중심 구성
- **계산 도구 논문**(소프트웨어 튜토리얼·분석 파이프라인)도 절차(how-to) 중심이면 프로토콜로 분류
  (예: CellChat·CellPhoneDB의 Nature Protocols 논문)
- **애매할 때**: 새 발견 중심이면 `articles/`, 방법 재현(how-to) 중심이면 `protocols/`.
  프로토콜 전문지 게재본은 기본적으로 `protocols/`.

## 1회 설정
```bash
pip install pymupdf
```

## 사용법 (2단계 파이프라인)

### Phase 1 (Python): pdf2md 전문 노트 + 이름 정리

`SKILL.md`의 Step 1·1b·1c와 같다(원저·리뷰·프로토콜 공통):

```bash
export KB_INBOX=/mnt/d/pdf2md
bash tools/pdf2md/pdf2md.sh "$KB_INBOX" --lite              # $KB_INBOX/notes/{stem}.md + {stem}.img/
python3 tools/pdf2md/rename_notes.py plan "$KB_INBOX"       # keyword 입력, type=protocol 확인
python3 tools/pdf2md/rename_notes.py apply "$KB_INBOX" --dry-run
python3 tools/pdf2md/rename_notes.py apply "$KB_INBOX" \
  --check-dir en/articles --check-dir en/reviews --check-dir en/protocols \
  --check-dir ko/articles --check-dir ko/reviews --check-dir ko/protocols
```

실행 결과:
- `$KB_INBOX/Author2024_Journal_Keyword-protocol.pdf` — 정리된 PDF
- `$KB_INBOX/notes/Author2024_Journal_Keyword-protocol.md` — PDF **전문** 노트(텍스트), 그림은 같은 이름의 `.img/`
- 노트 작성 전에 `KEYWORDS.md` 기준 주제 태그를 표로 제안하고 사용자 검토를 받는다(`SKILL.md` Step 1c).
- MD 스켈레톤은 만들지 않는다. Phase 2에서 LLM이 노트를 직접 작성하고, 작성 후 노트 전문을
  `extract/YYYY-MM-DD_pNN.txt`에 추가한다(`SKILL.md` "extract_file 필수" 참조).

> legacy `process_pdf.py`(30페이지·50,000자 잘림)는 새 작업에 쓰지 않는다.

### Phase 2 (LLM): 추출 텍스트 → 상세 프로토콜 노트

`$KB_INBOX/notes/Author2024_Journal_Keyword-protocol.md` **전문**을 끝까지 읽고(그림은 `[IMAGE:]` 파일을 필요할 때만 연다)
아래 형식으로 `en/protocols/Author2024_Journal_Keyword.md` 를 작성한다(영어; 한국어 요청 시
`ko/protocols/Author2024_Journal_Keyword-ko.md`도). 병렬 sub-agent도 되지만 각자 노트 전체를 읽어야 한다.

**LLM 처리 지시** (프론트매터 규칙은 `SKILL.md`의 "Tag 입력 필수 / extract_file 필수 / log 필수" 참조):

**프로토콜 노트 형식 (원저·리뷰와 다름)**:

```
---
tags: [YYYY-MM, <Tag>...]                # 주제 태그(KEYWORDS.md); raw data 자가 기탁 시 RawDataAvailable 추가
extract: YYYY-MM-DD
extract_file: extract/YYYY-MM-DD_pNN.txt
raw_data:                                # (선택) self-deposited accession만, 없으면 생략
  - "GEO: GSE######"
log:
  - "YYYY-MM-DD · create · <Model> (<Tool>)"
---

# 프로토콜 전체 제목

## Citation (NLM)
저자. 제목. 저널. 연도;권(호):쪽. doi:xxx

**DOI:** [URL](URL)

---

## Overview
(프로토콜의 목적·배경·해결하는 문제·적용 범위를 2~4문단으로 상세히)

---

## Materials & Setup
(핵심 시약·세포·장비 등 준비물. 계산 프로토콜이면 필요한 입력 데이터·소프트웨어 의존성·실행 환경)

---

## Procedure
(단계별 절차를 stage 단위로 번호 매겨 정리. 각 stage의 핵심 파라미터·소요 시간(Timing)·핵심 조작을 구체적으로)

---

## Applications & Expected Results
(이 프로토콜이 적용되는 실험/분석 유형과 대표 출력·예상 결과·검증 지표)

---

## Notes & Troubleshooting
(흔한 실패 지점, 한계, 최적화 팁, 대안 방법과의 비교)

---

## Perspective
(프로토콜의 의의, 분야에서의 위치, 향후 발전 방향)

## Data Availability          # raw-data accession이 있을 때만 (SKILL_RAWDATA.md)
```

**각 섹션 작성 지침**:

| 섹션 | 작성 포인트 |
|------|------------|
| Overview | 프로토콜의 목적·적용 범위·해결하는 문제 |
| Materials & Setup | 시약/세포/장비, 또는 계산 프로토콜이면 입력 데이터·의존성·실행 환경 |
| Procedure | stage별 절차, 핵심 파라미터, 소요 시간(Timing), 핵심 조작 |
| Applications & Expected Results | 활용 사례, 대표 출력, 예상 결과, 검증 지표 |
| Notes & Troubleshooting | 흔한 실패 지점, 한계, 최적화 팁, 대안 비교 |
| Perspective | 의의, 분야에서의 위치, 향후 |

**Data Availability (선택)**: 추출 텍스트에 raw-data accession이 있으면 `## Data Availability` 섹션을
**Perspective 뒤**에 추가한다. 프로토콜이 예시 데이터를 직접 기탁했다면 self 항목과 `RawDataAvailable`
태그·`raw_data:` frontmatter를 부여하고, 인용·재사용(cited)만 있으면 섹션에만 구분해 넣는다.
형식·판정은 **`SKILL_RAWDATA.md`** 참조.

### Step 3: LLM 처리 메타데이터 기록

Perspective(또는 Data Availability) 섹션 뒤에 `---` 구분선과 함께 추가:

```
---

*Processed by **{LLM_MODEL}** ({TOOL}) on {YYYY-MM-DD}*
```

### Step 4: Commit & Push

```bash
# tools submodule (변경 있을 때)
cd tools && git add -A && git commit -m "..." && git push origin main && cd ..

# vault (kb-taejoon): 노트 + 인덱스(en/{Tag}.md) + extract
git add en/protocols/ ko/protocols/ en/*.md extract/ && git commit -m "add: protocol Author2024_Journal_Keyword"
git push origin main
```

commit 메시지 형식: vault의 `CLAUDE.md`를 따른다 (예: `add: protocol {Author}{Year}_{Journal}_{Keyword}`).
인덱스 노트 갱신은 `SKILL.md` Step 3b, 커밋 후 Drive 보관은 `SKILL.md` Step 5(`STEM`은 PDF stem `…-protocol`) 참조.

## 파일 구조

```
$KB_INBOX/                                      # vault 밖 inbox (기본 /mnt/d/pdf2md)
├── Author2024_Journal_Keyword-protocol.pdf     # rename_notes.py로 정리된 PDF
└── notes/
    ├── Author2024_Journal_Keyword-protocol.md      # pdf2md 전문 노트
    └── Author2024_Journal_Keyword-protocol.img/    # 그림
kb-taejoon/en/protocols/
└── Author2024_Journal_Keyword.md          # 최종 프로토콜 노트 (기본, tracked)
kb-taejoon/ko/protocols/
└── Author2024_Journal_Keyword-ko.md       # 한국어 노트 (요청 시, tracked)
kb-taejoon/extract/
└── (YYYY-MM-DD)_pNN.txt                    # 통합 추출 텍스트, 앵커 ===== <note-stem> ===== (tracked)
Drive kb.pdf/YYYY/, kb.zip/YYYY/            # archive_drive.py (SKILL.md Step 5)
```

- frontmatter에 `extract_file`을 기록해 노트↔추출 텍스트를 연결한다(`SKILL.md` "extract_file 필수" 참조).
- 노트 커밋 후 PDF·pdf2md 산출물은 `archive_drive.py`로 Drive에 보관한다
  (legacy: 예전에는 `{lang}/pdf/done/protocol/`로 옮겼다 — 새 작업에는 쓰지 않음).

**파일명**: MD 파일명에 `_(Keyword)` 주제 접미사는 **필수**다(여러 단어는 `+`로 연결,
예 `Jin2025_NatProtoc_CellChat+Protocol+CellCommunication`). 원저(`SKILL.md`)와 동일한 규칙을
적용하며, PDF의 `-protocol` 접미사는 MD 파일명에는 포함하지 않는다. 한국어 노트에는 `-ko`를 붙인다.

최종 MD 파일 구조:
```
# Title
## Citation (NLM)
...
## Overview
...
## Materials & Setup
...
## Procedure
...
## Applications & Expected Results
...
## Notes & Troubleshooting
...
## Perspective
...
## Data Availability          # raw-data accession이 있을 때만 (SKILL_RAWDATA.md)
...
---
*Processed by **{LLM}** ({Tool}) on {date}*
```

## 원저·리뷰 노트와의 비교

| 항목 | 원저 (`SKILL.md`) | 리뷰 (`SKILL_REVIEW.md`) | 프로토콜 (이 스킬) |
|------|-----------------|------------------------|------------------|
| 출력 위치 | `en/articles/` | `en/reviews/` | `en/protocols/` |
| PDF 파일명 접미사 | 없음 | `-review` | `-protocol` |
| Phase 1 | pdf2md + `rename_notes.py` | 동일 (`type`=`review`) | 동일 (`type`=`protocol`) |
| 섹션 구조 | Background / Key Experiment Methods / Results / Perspective | Overview / Key Topics / Key Findings / Perspective / Key References | Overview / Materials & Setup / Procedure / Applications & Expected Results / Notes & Troubleshooting / Perspective |
| 내용 초점 | 발견·결과 중심 | 분야 종합 + 참고 문헌 | 재현 가능한 절차(how-to) 중심 |
| 언어 | 영어 기본, `ko/…/{stem}-ko.md`는 요청 시 | 동일 | 동일 |

## 주의사항

- **판별 애매 시**: 새 발견 중심이면 article, 방법 재현(how-to) 중심이면 protocol
- **계산 프로토콜**: Materials & Setup에 소프트웨어 버전·의존성·입력 데이터·실행 환경을 명시
- **`-protocol` 접미사**: 노트 파일명에는 붙이지 않음 (PDF만 붙임)
- **기본 영어**: 프로토콜 노트는 `en/protocols/`에 생성. 한국어는 요청 시에만 `ko/protocols/{stem}-ko.md`
- **이름 정리는 `rename_notes.py`로**: plan은 프로토콜 전문지 DOI·저널명으로 `protocol`을 추정하지만, 일반 저널·프리프린트의 how-to 논문은 `type`을 직접 `protocol`로 고친다
