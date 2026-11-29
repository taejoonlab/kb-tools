<!--
trigger:  리뷰 논문 PDF 1개를 Obsidian MD 노트로 변환할 때
          (파일명에 -review 접미사, 또는 제목/초록에 "Review Article" 명시)
input:    inbox의 PDF ($KB_INBOX/*-review.pdf, 기본 /mnt/d/pdf2md, vault 밖)
output:   (master vault kb-taejoon 기준)
          en/reviews/{Author}{Year}_{Journal}_{Keyword}.md      (기본, 영어; -review 접미사 제거)
          ko/reviews/{Author}{Year}_{Journal}_{Keyword}-ko.md   (요청 시에만, 한국어; -ko 접미사 필수)
          en/{Tag}.md 인덱스 항목, extract/YYYY-MM-DD_pNN.txt
          $KB_INBOX/notes/{stem}.md + {stem}.img/  (pdf2md 전문 노트, vault 밖)
script:   pdf2md/pdf2md.sh, pdf2md/rename_notes.py, pdf2md/archive_drive.py  (SKILL.md Step 1·1b·1c·5)
related:  SKILL.md (원저 연구), SKILL_PROTOCOL.md (방법 프로토콜), SKILL_CLASS.md (수업용),
          SKILL_MONTHLY.md (대량 처리), SKILL_RAWDATA.md (raw-data accession / RawDataAvailable 태그)
-->

# PDF → Obsidian Review MD Workflow

## 개요
리뷰 논문 PDF를 읽고 Obsidian용 MD 노트를 생성하는 워크플로우.
원저 연구 노트(`SKILL.md`)와 달리 전반적인 내용 종합 + 핵심 참고 문헌 링크를 포함한다.

- 원저 연구 노트 → `en/articles/` (`SKILL.md` 참조)
- **리뷰 노트 → `en/reviews/{stem}.md`** (이 스킬, 기본 영어). 한국어 리뷰 노트는 요청 시에만 `ko/reviews/{stem}-ko.md`
- 전체 흐름(inbox `$KB_INBOX` → master vault kb-taejoon → Drive 보관)은 `SKILL.md` "현재 흐름" 참조.
  2026-11-29 이전의 "리뷰는 ko만" 규칙은 폐지했다(이미 있는 ko-only 리뷰는 그대로 둔다).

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
python3 tools/pdf2md/rename_notes.py plan "$KB_INBOX"       # keyword 입력, type=review 확인
python3 tools/pdf2md/rename_notes.py apply "$KB_INBOX" --dry-run
python3 tools/pdf2md/rename_notes.py apply "$KB_INBOX" \
  --check-dir en/articles --check-dir en/reviews \
  --check-dir ko/articles --check-dir ko/reviews --check-dir ko/protocols
```

실행 결과:
- `$KB_INBOX/Author2024_Journal_Keyword-review.pdf` — 정리된 PDF
- `$KB_INBOX/notes/Author2024_Journal_Keyword-review.md` — PDF **전문** 노트(텍스트), 그림은 같은 이름의 `.img/`
- 노트 작성 전에 `KEYWORDS.md` 기준 주제 태그를 표로 제안하고 사용자 검토를 받는다(`SKILL.md` Step 1c).
- MD 스켈레톤은 만들지 않는다. Phase 2에서 LLM이 노트를 직접 작성하고, 작성 후 노트 전문을
  `extract/YYYY-MM-DD_pNN.txt`에 추가한다(`SKILL.md` "extract_file 필수" 참조).

> legacy `process_pdf.py`(30페이지·50,000자 잘림)는 새 작업에 쓰지 않는다.

### Phase 2 (LLM): 추출 텍스트 → 상세 MD 노트 생성

`$KB_INBOX/notes/{stem}.md` **전문**을 끝까지 읽고 LLM이 상세 요약을 작성한다(그림은 `[IMAGE:]` 파일을 필요할 때만 연다).
병렬 sub-agent로 나눠도 되지만 각 sub-agent가 맡은 노트 전체를 읽어야 한다.

**LLM 처리 지시**:
- `tags: [YYYY-MM, <Tag>...]` — 읽은 년월 태그 입력 필수 + 사용자 검토를 거친 주제 태그(`KEYWORDS.md`)
- `extract: {YYYY-MM-DD}` — 오늘 날짜
- `log:` — `"{YYYY-MM-DD} · create · {Model} ({Tool})"` 항목으로 시작 (이후 수정 시 append; 상세는 `SKILL.md` "log 필수" 참조)
- 읽은 추출 텍스트 기반으로 각 섹션의 TODO를 상세 요약으로 대체

### Phase 2: MD 내용 생성 (LLM에 요청)

`$KB_INBOX/notes/Author2024_Journal_Keyword-review.md` 를 읽고
아래 형식으로 `en/reviews/Author2024_Journal_Keyword.md` 를 작성한다(영어).
한국어 노트를 요청받았으면 같은 형식으로 `ko/reviews/Author2024_Journal_Keyword-ko.md`도 만든다
(frontmatter·Citation·`extract_file`은 en과 같게, 제목은 영어 원문 유지).

**리뷰 노트 형식 (원저와 다름)**:

```
---
tags: [YYYY-MM, <Tag>...]
extract: YYYY-MM-DD
extract_file: extract/YYYY-MM-DD_pNN.txt
log:
  - "YYYY-MM-DD · create · <Model> (<Tool>)"
---

# 논문 전체 제목

## Citation (NLM)
저자. 제목. 저널. 연도;권(호):쪽. doi:xxx

**DOI:** [URL](URL)

---

## Overview
(리뷰의 주제, 배경, 목적, 전체 범위를 2~4문단으로 상세 서술)

---

## Key Topics
(리뷰가 다루는 주요 주제를 소제목별로 정리.
 원저의 Key Experiment Methods보다 내용 위주로 서술)

---

## Key Findings
(리뷰의 핵심 결론, 중요 인사이트, 분야 현황 정리)

---

## Perspective
(의의, 한계, 향후 연구 방향)

---

## Key References
(리뷰에서 인용된 핵심 논문 목록.
 형식: - 저자 (연도) 제목. *저널* 권:쪽. [doi:xxx](URL)
 5~15개 선별, DOI 링크 필수)
```

**Data Availability (선택)**: 추출 텍스트에 raw-data accession이 있으면 `## Data Availability` /
`## 데이터 이용 가능성` 섹션을 **Key References 앞**에 추가한다. 리뷰는 대개 외부 데이터셋을 종합하므로
**cited-only**(인용 항목만, `RawDataAvailable` 태그·`raw_data:` frontmatter 없음)인 경우가 많다.
리뷰 자신이 새 데이터를 기탁했다면 self 항목과 태그를 부여한다. 형식·판정은 **`SKILL_RAWDATA.md`** 참조.

**각 섹션 작성 지침**:

| 섹션 | 원저와의 차이 | 작성 포인트 |
|------|------------|------------|
| Overview | 원저의 Background보다 넓고 깊게 | 분야 전체 맥락, 리뷰가 다루는 범위와 목적 |
| Key Topics | 원저의 Methods 대신 | 주제별 내용 정리, 소제목 활용 |
| Key Findings | 원저의 Results보다 광범위 | 분야 현황, 대표 사례, 방법론 비교 |
| Perspective | 동일 | 의의, 한계, 향후 방향 |
| Key References | 원저에 없는 섹션 | 리뷰에서 인용한 핵심 논문, DOI 링크 필수 |

### Step 3: LLM 처리 메타데이터 기록

Key References 섹션 뒤에 `---` 구분선과 함께 추가:

```
---

*Processed by **{LLM_MODEL}** ({TOOL}) on {YYYY-MM-DD}*
```

예시:
```
---

*Processed by **Claude Sonnet 4.6** (Claude Code) on 2026-06-20*
```

### Step 4: Commit & Push

```bash
# tools submodule (변경 있을 때)
cd tools && git add -A && git commit -m "..." && git push origin main && cd ..

# vault (kb-taejoon): 노트 + 인덱스(en/{Tag}.md) + extract
git add en/reviews/ ko/reviews/ en/*.md extract/ && git commit -m "add: review Author2024_Journal_Keyword"
git push origin main
```

commit 메시지 형식: vault의 `CLAUDE.md`를 따른다 (예: `add: review {Author}{Year}_{Journal}_{Keyword}`).
주제 인덱스 노트(`en/{Tag}.md`) 갱신 규칙은 `SKILL.md` Step 3b, 커밋 후 Drive 보관은 `SKILL.md` Step 5
(`archive_drive.py`의 `STEM`은 PDF stem `…-review`) 참조.

## 파일 구조

```
$KB_INBOX/                                    # vault 밖 inbox (기본 /mnt/d/pdf2md)
├── Author2024_Journal_Keyword-review.pdf     # rename_notes.py로 정리된 PDF
└── notes/
    ├── Author2024_Journal_Keyword-review.md      # pdf2md 전문 노트
    └── Author2024_Journal_Keyword-review.img/    # 그림
kb-taejoon/en/reviews/
└── Author2024_Journal_Keyword.md       # 최종 리뷰 노트 (기본, tracked)
kb-taejoon/ko/reviews/
└── Author2024_Journal_Keyword-ko.md    # 한국어 리뷰 노트 (요청 시, tracked)
kb-taejoon/extract/
└── (YYYY-MM-DD)_pNN.txt                # 통합 추출 텍스트, 앵커 ===== <note-stem> ===== (tracked)
Drive kb.pdf/YYYY/, kb.zip/YYYY/        # archive_drive.py (SKILL.md Step 5)
```

- frontmatter에 `extract_file`을 기록해 노트↔추출 텍스트를 연결한다(SKILL.md "extract_file 필수" 참조). ko 노트에도 같은 값.
- 노트 커밋 후 PDF·pdf2md 산출물은 `archive_drive.py`로 Drive에 보관한다
  (legacy: 예전에는 `{lang}/pdf/done/review/`로 옮겼다 — 새 작업에는 쓰지 않음).

**파일명**: MD 파일명에 `_(Keyword)` 주제 접미사는 **필수**다(여러 단어는 `+`로 연결, 예 `Correia2023_Biomaterials_Nanotechnology+HairFollicleRegeneration`). 원저(SKILL.md)와 동일한 규칙을 적용하며, PDF의 `-review` 접미사는 MD 파일명에는 포함하지 않는다. 한국어 노트에는 `-ko`를 붙인다.

최종 MD 파일 구조:
```
# Title
## Citation (NLM)
...
## Overview
...
## Key Topics
...
## Key Findings
...
## Perspective
...
## Key References
...
---
*Processed by **{LLM}** ({Tool}) on {date}*
```

## 원저 노트와의 비교

| 항목 | 원저 (`SKILL.md`) | 리뷰 (`SKILL_REVIEW.md`) |
|------|-----------------|------------------------|
| 출력 위치 | `en/articles/` (ko: `ko/articles/{stem}-ko.md`) | `en/reviews/` (ko: `ko/reviews/{stem}-ko.md`) |
| PDF 파일명 | `-review` 없음 | `-review` 접미사 |
| Phase 1 | pdf2md + `rename_notes.py` | 동일 (plan의 `type`=`review` 확인) |
| 섹션 구조 | Background / Key Experiment Methods / Results / Perspective | Overview / Key Topics / Key Findings / Perspective / Key References |
| 내용 깊이 | Methods·Results 중심 | 전체 내용 종합 + 참고 문헌 |
| 언어 | 영어 기본, 한국어 요청 시 | 영어 기본, 한국어 요청 시 |

## 주의사항

- **이름 정리는 `rename_notes.py`로**: plan의 `type` 추정(review)과 `check` 열을 반드시 확인 후 apply
- **`-review` 접미사**: 노트 파일명에는 `-review`를 붙이지 않음 (PDF만 붙임)
- **기본 영어**: 리뷰 노트는 `en/reviews/`에 생성. 한국어는 요청 시에만 `ko/reviews/{stem}-ko.md`(`-ko` 접미사 필수)
- **Key References DOI 링크 필수**: DOI 없는 참고 문헌은 제외하거나 저널 홈페이지 링크 대체
