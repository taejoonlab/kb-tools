# KB-Tools Skills Index

어떤 SKILL 파일을 사용할지 결정하는 진입점.
각 SKILL 파일 상단의 `<!-- trigger / input / output -->` 헤더에서 상세 조건을 확인한다.

> **2026-11-29~ 기본 흐름** (참조 구현: kb-taejoon vault, 상세는 [SKILL.md](SKILL.md) "현재 흐름")
> - PDF는 vault 밖 inbox `$KB_INBOX`(기본 `/mnt/d/pdf2md`)에 둔다. vault의 `ko/pdf/`는 쓰지 않는다.
> - 모든 노트는 master vault **kb-taejoon**에 먼저 쓴다. 주제 vault로의 배분 매핑은 **아직 미정**.
> - 기본 노트 언어는 **영어**(`en/articles/`, `en/reviews/`). 한국어는 요청 시에만 `ko/…/{stem}-ko.md`.
> - 주제 태그(`KEYWORDS.md`)는 노트를 쓰기 전에 표로 제안하고 사용자 검토를 받는다. 태그별 인덱스는 `en/{Tag}.md`.
> - 노트 커밋 후 `pdf2md/archive_drive.py`로 PDF·pdf2md 산출물을 Google Drive(`kb.pdf/YYYY/`, `kb.zip/YYYY/`)에 보관한다.

## 태스크별 SKILL 선택

| 상황 | SKILL 파일 | 스크립트 |
|------|-----------|---------|
| 원저 연구 PDF 처리 | [SKILL.md](SKILL.md) | `pdf2md/pdf2md.sh` + `pdf2md/rename_notes.py` |
| 리뷰 논문 PDF 처리 | [SKILL_REVIEW.md](SKILL_REVIEW.md) | `pdf2md/pdf2md.sh` + `pdf2md/rename_notes.py` |
| 방법 프로토콜 PDF 처리 | [SKILL_PROTOCOL.md](SKILL_PROTOCOL.md) | `pdf2md/pdf2md.sh` + `pdf2md/rename_notes.py` |
| 수업 참고 논문 PDF 처리 | [SKILL_CLASS.md](SKILL_CLASS.md) | 권장 `pdf2md` + `rename_notes.py` (legacy `process_pdf_class.py` 허용, 전환 중) |
| PDF 수십~수백 개 일괄 처리 | [SKILL_MONTHLY.md](SKILL_MONTHLY.md) | `pdf2md/pdf2md.sh` + `pdf2md/rename_notes.py` (legacy `batch_process_pdfs.py`) |
| 노트 커밋 후 PDF·pdf2md 산출물 Drive 보관 | [SKILL.md](SKILL.md) Step 5 | `pdf2md/archive_drive.py` |
| 완성된 노트를 GitHub Wiki에 게시 | [SKILL_WIKI.md](SKILL_WIKI.md) | (git 수동) |
| raw-data accession 기록 + RawDataAvailable 태그 (모든 노트 타입 공통) | [SKILL_RAWDATA.md](SKILL_RAWDATA.md) | `scan_accessions.py` |

## 노트 타입별 MD 섹션 비교

| 섹션 | ARTICLE | REVIEW | CLASS | NEWS |
|------|:-------:|:------:|:-----:|:----:|
| Background | ✅ | — | — | — |
| Key Experiment Methods | ✅ | — | — | — |
| Results | ✅ | — | — | — |
| Overview | — | ✅ | — | — |
| Key Topics | — | ✅ | — | — |
| Key Findings | — | ✅ | — | — |
| Summary | — | — | ✅ | — |
| Key Points | — | — | — | ✅ |
| Significance in Intro Context | — | — | ✅ | — |
| Perspective | ✅ | ✅ | — | — |
| Data Availability (raw-data accession) | ⬚ | ⬚ | — | — |
| Significance | — | — | — | ✅ |
| Key References (DOI 링크) | — | ✅ | ✅ | — |
| Future Research Directions | — | — | ✅ | — |
| Related Research | — | — | — | ✅ |

> ⬚ = raw-data accession이 본문에 있을 때만 추가하는 선택 섹션. 자가 기탁(self) 데이터가 있으면
> `RawDataAvailable` 태그 + `raw_data:` frontmatter도 부여. 규약: [SKILL_RAWDATA.md](SKILL_RAWDATA.md).

## 파일명 형식

| 타입 | PDF 파일명 | MD 파일명 | 출력 위치 |
|------|----------|---------|---------|
| ARTICLE | `Author2024_Journal_Keyword.pdf` | `Author2024_Journal_Keyword.md` (ko: `…-ko.md`) | `en/articles/` (ko: `ko/articles/`) |
| REVIEW | `Author2024_Journal_Keyword-review.pdf` | `Author2024_Journal_Keyword.md` (ko: `…-ko.md`) | `en/reviews/` (ko: `ko/reviews/`) |
| PROTOCOL | `Author2024_Journal_Keyword-protocol.pdf` | `Author2024_Journal_Keyword.md` (ko: `…-ko.md`) | `en/protocols/` (ko: `ko/protocols/`) |
| CLASS | `Author2024_Journal_Keyword.pdf` | `Author2024_Journal_Keyword.md` | `{lang}/{category}/` |
| NEWS | `Journal2024-news-Keyword.pdf` | `Journal2024-news-Keyword.md` | `{lang}/news/` |
| Supplement | `{MainStem}-sm.pdf` | — (extract만 병합) | — |
| Companion | `{MainStem}-news.pdf` | — (extract만 병합) | — |

> `_Keyword`(MD 파일명) 접미사는 **모든 타입 필수**(여러 단어는 `+`로 연결). 상세 규칙은 [SKILL.md](SKILL.md) 참조.
> 출력 위치는 master vault kb-taejoon 기준. 한국어 노트는 요청 시에만 만들고 `-ko` 접미사가 필수다
> (링크가 이름 위키링크 `[[{stem}|en]] · [[{stem}-ko|ko]]`라서 vault 안의 노트 이름이 모두 유일해야 함).
> CLASS·NEWS의 `{lang}/…` 위치는 기존 규칙 그대로다.

## 논문 타입 판단 기준

```
리뷰 논문 (SKILL_REVIEW.md)
  → 제목·초록에 "Review Article", "VIEWPOINT", "Minireview" 명시
  → 기존 문헌을 종합·분석하는 논문

방법 프로토콜 (SKILL_PROTOCOL.md)
  → 프로토콜 전문지(Nature Protocols·STAR Protocols·Methods in Molecular Biology·
    Current Protocols·Bio-protocol·JoVE 등) 또는 절차(step-by-step / Timing / Troubleshooting) 중심 how-to 논문

수업 참고 논문 (SKILL_CLASS.md)
  → 수업(BME333/BIO333 등)에서 직접 읽히는 논문
  → 교과서적 중요도를 가진 seminal paper

뉴스 (news)
  → d41573/d41586/d43747 등 Nature 출판사의 독립형 뉴스
  → Research Highlights, News & Analysis, News in Brief
  → 포맷: (Journal)(Year)-news-(Keyword)

원저 연구 (SKILL.md)
  → 위 경우에 해당하지 않는 실험 연구 논문
```

## 공통 워크플로우 (2단계 파이프라인)

```
[Phase 1 - Python] 전문 노트 + 이름 정리   (inbox: $KB_INBOX, 기본 /mnt/d/pdf2md)
   pdf2md/pdf2md.sh "$KB_INBOX" --lite
   → PDF 전체 → $KB_INBOX/notes/{stem}.md (텍스트) + {stem}.img/ (그림)
   pdf2md/rename_notes.py plan "$KB_INBOX" → (LLM이 노트 읽고 keyword·type 확인)
   → apply "$KB_INBOX" --check-dir en/articles --check-dir en/reviews --check-dir ko/articles ...
   → PDF·노트 → Author2024_Journal_Keyword[-review|-protocol|-sm|-news] (같은 stem)

[Phase 2 - LLM] 노트 전문 → 상세 MD 노트 생성   (master vault: kb-taejoon)
   주제 태그 제안 표 (논문 / 제안 태그 / 근거 / 확신) → 사용자 검토
   $KB_INBOX/notes/{stem}.md 를 끝까지 읽고 (그림은 필요할 때만; 병렬 sub-agent도 각자 전문을 읽음)
   → en/articles/ (또는 en/reviews/, en/protocols/)에 MD 작성; 한국어는 요청 시 ko/…/{stem}-ko.md
   → tags [YYYY-MM, <Tag>…], extract_file 포함, 노트 전문을 extract/YYYY-MM-DD_pNN.txt에 추가
   → en/{Tag}.md 인덱스에 항목 추가 → 커밋

[Phase 3 - Python] Drive 보관
   pdf2md/archive_drive.py "$KB_INBOX" --drive /mnt/d/GD-taejoon.kwon --tag <MainTag> STEM... [--dry-run|--delete-inbox]
   → kb.pdf/YYYY/{stem}-{Tag}.pdf, kb.zip/YYYY/{stem}-{Tag}.zip (YYYY = 출판연도)

(주제 vault로의 배분: 매핑·스크립트 미정)

(legacy: process_pdf.py / batch_process_pdfs.py — 30페이지·50,000자 잘림, 새 작업에 쓰지 않음)
```

## 스크립트 의존성

```bash
pip install pymupdf4llm   # pdf2md (Phase 1)
pip install rapidocr      # 선택: 스캔 PDF OCR
```

인터넷 연결 필요: `rename_notes.py`의 CrossRef API (DOI 검증, 저자·연도·저널 조회).

## `extract/` 디렉토리 관리

- `extract/YYYY-MM-DD_pNN.txt`는 노트를 쓴 논문의 pdf2md 전문이 `===== <stem> =====` 블록으로 누적되는 파일
  (stem에 `-ko`/`-review`/`-protocol` 없음, companion은 블록 안 `===== [SM] <stem>-sm =====`/`[NEWS]`, ~2MB에서 분할)
- **git에 포함됨** (`.gitignore` 제외 대상 아님) — 이후 grep 등 검색용으로 보존
- **모니터링 기준**: 200MB 초과 시 조치 고려
  - 옵션 1: extract 파일을 날짜별로 분할 유지 (현재 방식 유지)
  - 옵션 2: `extract/`를 별도 submodule로 분리
  - 옵션 3: `git gc --aggressive`로 pack 최적화
- **체크 명령어**: `du -sh extract/ && find extract/ -name "*.txt" -exec wc -c {} + | tail -1`
