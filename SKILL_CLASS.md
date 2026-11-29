<!--
trigger:  수업 참고 논문 PDF 1개를 CLASS 형식 Obsidian MD 노트로 변환할 때
input:    inbox의 PDF ($KB_INBOX/*.pdf, 기본 /mnt/d/pdf2md, vault 밖)
output:   {lang}/others/{Author}{Year}_{Journal}_{Keyword}.md  (분류 전 임시)
          → 리뷰 후 {lang}/{population|forward|reverse}/로 이동
          $KB_INBOX/notes/{stem}.md + {stem}.img/  (pdf2md 전문 노트, vault 밖)
          extract/YYYY-MM-DD_pNN.txt  (추출 텍스트 통합 보관, tracked)
script:   권장 pdf2md/pdf2md.sh + pdf2md/rename_notes.py  |  legacy process_pdf_class.py (허용, 전환 중)
related:  SKILL.md (원저), SKILL_REVIEW.md (리뷰), SKILLS.md (전체 인덱스), AGENT.md (운영 노트)
-->

# PDF → Obsidian CLASS MD Workflow (수업용 노트)

## 개요
수업 참고용 논문 PDF를 읽고 Obsidian MD 노트를 생성하는 워크플로우.
ARTICLE/REVIEW 스킬과 달리 수업 맥락 중심의 상세 요약, 핵심 참고문헌 DOI 링크, 후속 연구 아이디어를 포함한다.

| 스킬 | 대상 | 파일명 형식 | 출력 위치 |
|------|------|------------|---------|
| `SKILL.md` | 원저 연구 | `Author2024_Journal_Keyword.pdf` | `ko/articles/` |
| `SKILL_REVIEW.md` | 리뷰 논문 | `Author2024_Journal_Keyword-review.pdf` | `ko/reviews/` |
| **`SKILL_CLASS.md`** | **수업 참고 논문** | **`Author2024_Journal_Keyword.pdf`** | **`ko/{category}/`** |

카테고리: `population` / `forward` / `reverse`

> **경로 (2026-11-29~)**: PDF와 pdf2md 산출물은 vault 밖 inbox `$KB_INBOX`(기본 `/mnt/d/pdf2md`)에 둔다
> (`ko/pdf/`는 더 이상 쓰지 않음). 노트 커밋 후 PDF·pdf2md 산출물은 `archive_drive.py`로 Drive에 보관한다
> (`SKILL.md` Step 5; 수업 논문은 주제 태그 `GeneticsClass`). 원저·리뷰의 영어 기본/`-ko` 규칙과 kb-taejoon 우선 작성은
> `SKILL.md` "현재 흐름" 참조 — CLASS 노트의 언어·카테고리 폴더 규칙은 아래 그대로 둔다(권장 사항, 강제 아님).

## 전환 상태 (pdf2md 흐름) — 강제 아님, 작업할 때 점진 적용

legacy `process_pdf_class.py`는 앞 30페이지만 읽고 추출본을 50,000자에서 잘라 후반부가 노트에 빠질 수 있다.
그래서 CLASS도 원저·리뷰와 같은 **pdf2md 흐름(아래 "권장")** 으로 옮겨 간다. 단 지금 일괄 전환하지는 않는다:

- **새 CLASS 노트**: 권장 흐름을 쓴다. legacy 스크립트도 계속 쓸 수 있다(예: pdf2md 환경이 없을 때).
- **기존 CLASS 노트**: 일괄 재생성하지 않는다. 그 노트를 **다시 다룰 때**(수정·보완·번역·재분류 등)
  1. 원 PDF로 pdf2md 노트를 만들고(PDF를 `$KB_INBOX`에 복사해 실행; legacy 위치 `ko/pdf/done/`이나 Drive `kb.pdf/`에 있을 수 있음) 전문을 읽는다.
  2. 잘린 추출본 때문에 빠진 내용(후반부 결과, Key References, Figure 해석 등)을 보완한다.
  3. frontmatter `log`에 `"YYYY-MM-DD · edit · <Model> (<Tool>) · pdf2md 전문으로 보완"`을 append한다
     (`log`가 없는 기존 노트는 이 항목으로 새로 만든다; 형식은 `SKILL.md` "log 필수" 참조).
     en mirror도 같이 보완한다.
- 전환이 끝나면(새 작업이 모두 권장 흐름이고 legacy를 쓰지 않게 되면) legacy 절을 이 문서에서 제거한다.

## 1회 설정
```bash
pip install pymupdf4llm      # 권장 흐름 (pdf2md; pymupdf 포함)
pip install rapidocr         # 선택: 스캔 PDF OCR (오래된 고전 논문에 유용)
# legacy만 쓸 때: pip install pymupdf
```

## 파일명 형식

```
{FirstAuthor}{Year}_{Journal}_{Keyword1}[-{Keyword2}].pdf
```

| 예시 | 설명 |
|------|------|
| `Lewontin1972_Genetics_GeneticVariation.pdf` | 키워드 1개 |
| `Nielsen2005_NatRevGenet_NaturalSelection-Adaptation.pdf` | 키워드 2개 (하이픈 구분) |

- 키워드는 CamelCase, 하이픈으로 최대 2개 연결 (CLASS 고유 규칙 — 원저·리뷰의 `+` 연결과 다름)
- 내용의 핵심 개념을 반영 (저자/저널로 구분 안 되는 주제 식별용)
- CLASS PDF에는 `-review` 등 유형 접미사를 붙이지 않는다(리뷰 논문이라도 CLASS로 다루면 접미사 없음)

## 사용법

### Step 1 (권장): pdf2md 전문 노트 + 이름 정리

```bash
export KB_INBOX=/mnt/d/pdf2md
bash tools/pdf2md/pdf2md.sh "$KB_INBOX" --lite            # $KB_INBOX/notes/{stem}.md + {stem}.img/
python3 tools/pdf2md/rename_notes.py plan "$KB_INBOX"     # $KB_INBOX/notes/rename_plan.tsv
```

`rename_plan.tsv`에서 CLASS로 다룰 행을 LLM이 확인한다(`notes/{stem}.md`의 제목·초록을 읽고):
- `keyword`: CamelCase 1~2개, 하이픈 연결 (예 `NaturalSelection-Adaptation`)
- `type`: **`article`로 둔다** (접미사 없음 — plan이 review로 추정해도 CLASS는 `article`)
- `check` 열 확인: 고전 논문은 DOI가 없거나(`NO-VERIFIED-DOI`) Crossref 메타데이터가 부실한 경우가 많다 → 노트의 저자·연도·저널로 직접 입력
- 같은 폴더에 CLASS가 아닌 PDF가 섞여 있으면 그 행은 해당 스킬 기준으로 처리하거나 `keyword`를 비워 둔다

```bash
python3 tools/pdf2md/rename_notes.py apply "$KB_INBOX" --dry-run
python3 tools/pdf2md/rename_notes.py apply "$KB_INBOX" \
  --check-dir ko/others --check-dir ko/population --check-dir ko/forward --check-dir ko/reverse
python3 tools/pdf2md/rename_notes.py undo "$KB_INBOX"     # 마지막 apply 되돌리기
```

- apply는 PDF·노트·그림을 같은 stem으로 바꾼다. 수동 `mv`는 하지 않는다(노트·그림과 어긋남).
- `$KB_INBOX/notes/{stem}.md`는 **pdf2md 전문 노트(작업 자료)** 다. CLASS 노트가 아니므로 옮기거나 덮어쓰지 않는다.

### Step 1 (legacy, 허용): `process_pdf_class.py`

```bash
python3 tools/process_pdf_class.py "$KB_INBOX/paper.pdf" --dry-run   # 제안 이름 확인
python3 tools/process_pdf_class.py "$KB_INBOX/paper.pdf"             # 파일명 변경 + 스켈레톤 생성
```

- 키워드는 제목에서 자동 추출, 카테고리는 항상 `others`로 시작
- 자동 추출 결과가 맞지 않으면 수동 rename:
  `mv "$KB_INBOX/Unknown2024_Unknown_KEYWORD.pdf" "$KB_INBOX/Lewontin1972_Genetics_GeneticVariation.pdf"`
- ⚠️ 추출본은 30페이지·50,000자에서 잘린다. 긴 논문은 권장 흐름을 쓴다.

## 2단계 파이프라인

모든 노트 생성은 다음 2단계로 진행한다:

```
Phase 1 (Python): PDF → 노트 + 파일명 정리
  권장: pdf2md.sh + rename_notes.py → $KB_INBOX/notes/{stem}.md (전문) + {stem}.img/
  legacy: process_pdf_class.py      → $KB_INBOX/notes/{stem}_extracted.txt (잘린 추출본) + 스켈레톤

Phase 2 (LLM): 노트 → 상세 CLASS MD 노트
  권장: $KB_INBOX/notes/{stem}.md 전문을 끝까지 읽고 작성 (그림은 [IMAGE:] 파일을 필요할 때만)
  legacy: $KB_INBOX/notes/{stem}_extracted.txt 를 읽고 스켈레톤을 채움
  → ko/others/Author2024_Journal_Keyword.md (분류 전) → 리뷰 후 ko/{category}/
  → 작성 후 노트 전문(또는 추출본)을 extract/YYYY-MM-DD_pNN.txt 에 ===== <note-stem> ===== 앵커로 추가
```

### Phase 2 (LLM): MD 내용 생성

권장 흐름은 `$KB_INBOX/notes/{stem}.md` **전문**을, legacy는 `$KB_INBOX/notes/{stem}_extracted.txt`를 읽고
아래 형식으로 노트를 작성한다. 권장 흐름에서는 스켈레톤이 없으므로 `ko/others/{stem}.md`를 새로 만든다.
Key References는 노트 끝의 참고문헌 목록에서 고른다(전문 노트에는 참고문헌이 모두 들어 있다).

```
---
tags: [genetics, class, {category}, ko]
date: YYYY-MM-DD
type: class
---

# 논문 전체 제목

## Citation (NLM)
저자. 제목. 저널. 연도;권(호):쪽. doi:xxx

**DOI:** [https://doi.org/...](https://doi.org/...)

---

## Summary

핵심 주장, 주요 데이터, 결론을 수업 이해에 초점을 맞춰 상세하게 서술.
ARTICLE의 Background/Methods/Results를 하나의 흐름으로 통합.

---

## Significance in Introduction Context

이 논문이 해당 분야의 도입부에서 갖는 의미:
- 어떤 배경 지식/전제를 제공하는가
- 어떤 논쟁 또는 패러다임 전환에 위치하는가
- 수업에서 이 논문을 읽어야 하는 이유

---

## Key References

본문에서 인용된 핵심 참고문헌 (DOI URL 포함, 5~10개 선별):

1. **AuthorA et al. (Year)** — [https://doi.org/...](https://doi.org/...) — 한 줄 설명
2. **AuthorB et al. (Year)** — [https://doi.org/...](https://doi.org/...) — 한 줄 설명

---

## Future Research Directions

이 논문에서 제기된 미해결 질문과 향후 연구 아이디어:

- 아이디어 1
- 아이디어 2

---

*Processed by **{LLM_MODEL}** ({TOOL}) on {YYYY-MM-DD}*
```

**각 섹션 작성 지침**:

| 섹션 | ARTICLE/REVIEW와의 차이 | 작성 포인트 |
|------|----------------------|------------|
| Summary | ARTICLE보다 길고 통합적 | 배경·방법·결과를 수업 맥락에서 연결, 핵심 수치/데이터 포함 |
| Significance in Introduction Context | CLASS 전용 섹션 | 분야 도입부에서의 위치, 수업 필요성 명시 |
| Key References | REVIEW의 Key References와 동일 형식 | DOI 링크 필수, 설명 1줄 |
| Future Research Directions | CLASS 전용 섹션 | 논문이 남긴 질문, 새 실험 아이디어, 기술 적용 가능성 |

### Step 3: 파일 이동 + 카테고리 분류

노트는 `others/`에 먼저 두고, 내용 리뷰 후 최종 카테고리로 옮긴다:

```bash
# 1단계: others 에 배치
#   권장 흐름: Phase 2에서 ko/others/ 에 직접 작성했으므로 이동 불필요
#             ($KB_INBOX/notes/{stem}.md 는 pdf2md 전문 노트 — 옮기지 않는다)
#   legacy:   스켈레톤을 채운 경우에만 이동
mv "$KB_INBOX/notes/Author2024_Journal_Keyword.md" ko/others/Author2024_Journal_Keyword.md   # legacy only

# 2단계: 노트 내용 리뷰 후 카테고리 결정 → frontmatter 수정 + 파일 이동
#   frontmatter: tags: [genetics, class, others, ko] → [genetics, class, population, ko]
mv ko/others/Author2024_Journal_Keyword.md ko/population/Author2024_Journal_Keyword.md

# en 노트 (bilingual mirror — 동시에 처리)
cp ko/population/Author2024_Journal_Keyword.md en/population/Author2024_Journal_Keyword.md
# tags 의 ko → en 으로 변경
```

**카테고리 판단 기준**:

| 카테고리 | 해당하는 내용 |
|---------|-------------|
| `population` | 집단유전학, 대립유전자 빈도, Hardy-Weinberg, 유전적 부동, 자연선택, 계통발생 |
| `forward` | 표현형 우선 접근, 돌연변이 선별, positional cloning, EMS/ENU 처리 |
| `reverse` | 유전자 우선 접근, knockout, RNAi, CRISPR 스크린, 형질전환 모델 |
| `others` | 위 셋에 명확히 속하지 않는 논문 (분류 보류) |

### Step 4: LLM 처리 메타데이터 기록

Future Research Directions 뒤 `---` 구분선 + 처리 정보:

```
---

*Processed by **{LLM_MODEL}** ({TOOL}) on {YYYY-MM-DD}*
```

### Step 5: Commit & Push

```bash
# tools submodule (변경 있을 때)
cd tools && git add -A && git commit -m "add: SKILL_CLASS, process_pdf_class" && git push origin main && cd ..

# vault
git add ko/{category}/ en/{category}/
git commit -m "add: ko/{category} Author2024_Journal_Keyword"
git push origin main
```

commit 메시지 형식: `{action}: {lang}/{category} {Author}{Year}_{Journal}_{Keyword}`

커밋 후 PDF·pdf2md 산출물은 `archive_drive.py`로 Drive에 보관한다(`SKILL.md` Step 5, 예 `--tag GeneticsClass`).

## 파일 구조

```
$KB_INBOX/   (기본 /mnt/d/pdf2md, vault 밖)
└── Author2024_Journal_Keyword.pdf              # 원본 PDF
$KB_INBOX/notes/                                # 작업 자료
├── Author2024_Journal_Keyword.md               # 권장: pdf2md 전문 노트
├── Author2024_Journal_Keyword.img/             # 권장: 그림
├── rename_plan.tsv / rename_log.tsv            # 권장: rename_notes.py
├── Author2024_Journal_Keyword_extracted.txt    # legacy: 잘린 추출본
└── 00_processing_log.md                        # legacy
extract/
└── YYYY-MM-DD_pNN.txt                          # 날짜별 추출 텍스트 통합본 (tracked)
ko/others/
└── Author2024_Journal_Keyword.md               # 초기 배치 (분류 전)
ko/population/                                  # 분류 후 이동
└── Author2024_Journal_Keyword.md
en/population/
└── Author2024_Journal_Keyword.md               # bilingual mirror
```

## SKILL 비교

| 항목 | ARTICLE | REVIEW | CLASS |
|------|---------|--------|-------|
| 스크립트 | pdf2md + `rename_notes.py` | pdf2md + `rename_notes.py` | 권장 pdf2md + `rename_notes.py` / legacy `process_pdf_class.py` |
| PDF 파일명 | `Author2024_Journal_Keyword` | `Author2024_Journal_Keyword-review` | `Author2024_Journal_Keyword` (접미사 없음) |
| 출력 위치 | `ko/articles/` | `ko/reviews/` | `ko/{population\|forward\|reverse}/` |
| bilingual | 필수 | 없음 | 필수 |
| 추가 섹션 | — | Key References | Significance in Intro + Key References + Future Directions |
| YAML type | (없음) | (없음) | `type: class` |

## 주의사항

- **노트는 전문을 읽고 작성**(권장 흐름): `$KB_INBOX/notes/{stem}.md`를 일부만 읽고 쓰지 않는다
- **`$KB_INBOX/notes/{stem}.md`를 CLASS 노트로 옮기지 않기**: 권장 흐름에서 이 파일은 pdf2md 전문 노트다
- **type은 article**: rename_notes plan이 review로 추정해도 CLASS PDF에는 접미사를 붙이지 않는다
- **키워드 자동 추출 한계**(legacy): 제목에서 의미없는 단어가 나올 수 있음 → `_KEYWORD` 플레이스홀더가 남으면 수동 rename
- **카테고리는 others에서 시작**: 노트를 `ko/others/`에 먼저 두고 리뷰 후 분류
- **분류는 노트 리뷰 후**: frontmatter의 tag 수정 + `mv` 명령으로 최종 카테고리로 이동
- **Key References DOI 링크 필수**: DOI 없는 문헌은 제외하거나 저널 홈페이지 링크 대체
- **bilingual mirror 필수**: ko/en 쌍으로 생성, en 버전 tags의 `ko` → `en` 변경 잊지 말 것
- **dry-run 먼저**: `rename_notes.py apply --dry-run`(권장) 또는 `process_pdf_class.py --dry-run`(legacy) 확인 후 실행
- **기존 노트 보완은 다룰 때만**: 위 "전환 상태" 절차대로 하고 `log`에 기록
