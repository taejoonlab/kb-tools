# KB-Tools Skills Index

어떤 SKILL 파일을 사용할지 결정하는 진입점.
각 SKILL 파일 상단의 `<!-- trigger / input / output -->` 헤더에서 상세 조건을 확인한다.

## 태스크별 SKILL 선택

| 상황 | SKILL 파일 | 스크립트 |
|------|-----------|---------|
| 원저 연구 PDF 처리 | [SKILL.md](SKILL.md) | `pdf2md/pdf2md.sh` + `pdf2md/rename_notes.py` |
| 리뷰 논문 PDF 처리 | [SKILL_REVIEW.md](SKILL_REVIEW.md) | `pdf2md/pdf2md.sh` + `pdf2md/rename_notes.py` |
| 방법 프로토콜 PDF 처리 | [SKILL_PROTOCOL.md](SKILL_PROTOCOL.md) | `pdf2md/pdf2md.sh` + `pdf2md/rename_notes.py` |
| 수업 참고 논문 PDF 처리 | [SKILL_CLASS.md](SKILL_CLASS.md) | 권장 `pdf2md` + `rename_notes.py` (legacy `process_pdf_class.py` 허용, 전환 중) |
| PDF 수십~수백 개 일괄 처리 | [SKILL_MONTHLY.md](SKILL_MONTHLY.md) | `batch_process_pdfs.py` |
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
| ARTICLE | `Author2024_Journal_Keyword.pdf` | `Author2024_Journal_Keyword.md` | `{lang}/articles/` |
| REVIEW | `Author2024_Journal_Keyword-review.pdf` | `Author2024_Journal_Keyword.md` | `{lang}/reviews/` |
| PROTOCOL | `Author2024_Journal_Keyword-protocol.pdf` | `Author2024_Journal_Keyword.md` | `{lang}/protocols/` |
| CLASS | `Author2024_Journal_Keyword.pdf` | `Author2024_Journal_Keyword.md` | `{lang}/{category}/` |
| NEWS | `Journal2024-news-Keyword.pdf` | `Journal2024-news-Keyword.md` | `{lang}/news/` |
| Supplement | `{MainStem}-sm.pdf` | — (extract만 병합) | — |
| Companion | `{MainStem}-news.pdf` | — (extract만 병합) | — |

> `_Keyword`(MD 파일명) 접미사는 **모든 타입 필수**(여러 단어는 `+`로 연결). 상세 규칙은 [SKILL.md](SKILL.md) 참조.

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
[Phase 1 - Python] 전문 노트 + 이름 정리
   pdf2md/pdf2md.sh ko/pdf
   → PDF 전체 → ko/pdf/notes/{stem}.md (텍스트) + {stem}.img/ (그림)
   pdf2md/rename_notes.py plan → (LLM이 노트 읽고 keyword·type 확인) → apply
   → PDF·노트 → Author2024_Journal_Keyword[-review|-protocol|-sm|-news] (같은 stem)

[Phase 2 - LLM] 노트 전문 → 상세 MD 노트 생성
   ko/pdf/notes/{stem}.md 를 끝까지 읽고 (그림은 필요할 때만)
   → ko/articles/ (또는 reviews/, protocols/, news/)에 MD 작성
   → tags, extract date 포함, 노트 전문을 extract/에 추가

(legacy: process_pdf.py / batch_process_pdfs.py — 30페이지·50,000자 잘림, 새 작업에 쓰지 않음)
```

## 스크립트 의존성

```bash
pip install pymupdf4llm   # pdf2md (Phase 1)
pip install rapidocr      # 선택: 스캔 PDF OCR
```

인터넷 연결 필요: `rename_notes.py`의 CrossRef API (DOI 검증, 저자·연도·저널 조회).

## `extract/` 디렉토리 관리

- `extract/YY-MM-DD.txt`는 모든 PDF의 원시 추출 텍스트가 누적되는 파일
- **git에 포함됨** (`.gitignore` 제외 대상 아님) — 이후 grep 등 검색용으로 보존
- **모니터링 기준**: 200MB 초과 시 조치 고려
  - 옵션 1: extract 파일을 날짜별로 분할 유지 (현재 방식 유지)
  - 옵션 2: `extract/`를 별도 submodule로 분리
  - 옵션 3: `git gc --aggressive`로 pack 최적화
- **체크 명령어**: `du -sh extract/ && find extract/ -name "*.txt" -exec wc -c {} + | tail -1`
