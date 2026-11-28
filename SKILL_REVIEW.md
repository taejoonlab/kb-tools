<!--
trigger:  리뷰 논문 PDF 1개를 Obsidian MD 노트로 변환할 때
          (파일명에 -review 접미사, 또는 제목/초록에 "Review Article" 명시)
input:    PDF 파일 경로 ({lang}/pdf/*-review.pdf)
output:   {lang}/reviews/{Author}{Year}_{Journal}_{Keyword}.md  (-review 접미사 제거)
          {lang}/pdf/notes/{stem}.md + {stem}.img/  (pdf2md 전문 노트, gitignore)
script:   pdf2md/pdf2md.sh, pdf2md/rename_notes.py  (SKILL.md Step 1·1b)
related:  SKILL.md (원저 연구), SKILL_PROTOCOL.md (방법 프로토콜), SKILL_CLASS.md (수업용),
          SKILL_MONTHLY.md (대량 처리), SKILL_RAWDATA.md (raw-data accession / RawDataAvailable 태그)
-->

# PDF → Obsidian Review MD Workflow

## 개요
리뷰 논문 PDF를 읽고 Obsidian용 MD 노트를 생성하는 워크플로우.
원저 연구 노트(`SKILL.md`)와 달리 전반적인 내용 종합 + 핵심 참고 문헌 링크를 포함한다.

- 원저 연구 노트 → `ko/articles/` (`SKILL.md` 참조)
- **리뷰 노트 → `ko/reviews/`** (이 스킬)

## 1회 설정
```bash
pip install pymupdf
```

## 사용법 (2단계 파이프라인)

### Phase 1 (Python): pdf2md 전문 노트 + 이름 정리

`SKILL.md`의 Step 1·1b와 같다(원저·리뷰·프로토콜 공통):

```bash
bash tools/pdf2md/pdf2md.sh ko/pdf --lite                 # ko/pdf/notes/{stem}.md + {stem}.img/
python3 tools/pdf2md/rename_notes.py plan ko/pdf          # keyword 입력, type=review 확인
python3 tools/pdf2md/rename_notes.py apply ko/pdf --dry-run
python3 tools/pdf2md/rename_notes.py apply ko/pdf --check-dir ko/reviews
```

실행 결과:
- `ko/pdf/Author2024_Journal_Keyword-review.pdf` — 정리된 PDF
- `ko/pdf/notes/Author2024_Journal_Keyword-review.md` — PDF **전문** 노트(텍스트), 그림은 같은 이름의 `.img/`
- MD 스켈레톤은 만들지 않는다. Phase 2에서 LLM이 노트를 직접 작성하고, 작성 후 노트 전문을
  `extract/YYYY-MM-DD.txt`에 추가한다(`SKILL.md` "extract_file 필수" 참조).

> legacy `process_pdf.py`(30페이지·50,000자 잘림)는 새 작업에 쓰지 않는다.

### Phase 2 (LLM): 추출 텍스트 → 상세 MD 노트 생성

`ko/pdf/notes/{stem}.md` **전문**을 끝까지 읽고 LLM이 상세 요약을 작성한다(그림은 `[IMAGE:]` 파일을 필요할 때만 연다).

**LLM 처리 지시**:
- `tags: [{태그}]` — 태그 입력 필수 (예: `2026-07-CINDELA`)
- `extract: {YYYY-MM-DD}` — 오늘 날짜
- `log:` — `"{YYYY-MM-DD} · create · {Model} ({Tool})"` 항목으로 시작 (이후 수정 시 append; 상세는 `SKILL.md` "log 필수" 참조)
- 읽은 추출 텍스트 기반으로 각 섹션의 TODO를 상세 요약으로 대체

### Phase 2: MD 내용 생성 (LLM에 요청)

`ko/pdf/notes/Author2024_Journal_Keyword-review.md` 를 읽고
아래 형식으로 `ko/reviews/Author2024_Journal_Keyword.md` 를 작성한다.

**리뷰 노트 형식 (원저와 다름)**:

```
---
tags: [YYYY-MM]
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

# vault
git add ko/reviews/ && git commit -m "add: ko review Author2024_Journal"
git push origin main
```

commit 메시지 형식: `add: ko review {Author}{Year}_{Journal}_{Keyword}`

## 파일 구조

```
ko/pdf/
└── Author2024_Journal_Keyword-review.pdf   # rename_notes.py로 정리된 PDF (gitignore)
ko/pdf/done/review/
└── Author2024_Journal_Keyword.pdf      # 노트 완료 후 이동 (노트 stem 이름, gitignore)
ko/pdf/notes/
├── Author2024_Journal_Keyword-review.md      # pdf2md 전문 노트 (gitignore)
└── Author2024_Journal_Keyword-review.img/    # 그림 (gitignore)
ko/reviews/
└── Author2024_Journal_Keyword.md       # 최종 리뷰 노트 (tracked)
extract/
└── (YYYY-MM-DD)_pNN.txt                # 통합 추출 텍스트, 앵커 ===== <note-stem> ===== (tracked)
```

- frontmatter에 `extract_file`을 기록해 노트↔추출 텍스트를 연결한다(SKILL.md "extract_file 필수" 참조).
- 노트 작성 후 리뷰 PDF는 `{lang}/pdf/done/review/`로 옮기고 노트 stem 이름으로 rename한다.

**파일명**: MD 파일명에 `_(Keyword)` 주제 접미사는 **필수**다(여러 단어는 `+`로 연결, 예 `Correia2023_Biomaterials_Nanotechnology+HairFollicleRegeneration`). 원저(SKILL.md)와 동일한 규칙을 적용하며, PDF의 `-review` 접미사는 MD 파일명에는 포함하지 않는다.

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
| 출력 위치 | `ko/articles/` | `ko/reviews/` |
| PDF 파일명 | `-review` 없음 | `-review` 접미사 |
| Phase 1 | pdf2md + `rename_notes.py` | 동일 (plan의 `type`=`review` 확인) |
| 섹션 구조 | Background / Key Experiment Methods / Results / Perspective | Overview / Key Topics / Key Findings / Perspective / Key References |
| 내용 깊이 | Methods·Results 중심 | 전체 내용 종합 + 참고 문헌 |
| bilingual mirror | 필수 (`en/articles/` 쌍) | 없음 (ko만) |

## 주의사항

- **이름 정리는 `rename_notes.py`로**: plan의 `type` 추정(review)과 `check` 열을 반드시 확인 후 apply
- **`-review` 접미사**: 노트 파일명에는 `-review`를 붙이지 않음 (PDF만 붙임)
- **bilingual mirror 불필요**: 리뷰 노트는 `ko/reviews/`만 생성, `en/reviews/` 없음
- **Key References DOI 링크 필수**: DOI 없는 참고 문헌은 제외하거나 저널 홈페이지 링크 대체
