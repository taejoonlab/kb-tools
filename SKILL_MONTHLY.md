<!--
trigger:  수십~수백 개의 PDF를 한 번에 일괄 처리할 때
input:    inbox의 PDF 파일들 ($KB_INBOX/*.pdf, 기본 /mnt/d/pdf2md, vault 밖)
output:   (master vault kb-taejoon 기준)
          en/articles/*.md, en/reviews/*.md (기본, 영어)
          ko/articles/*-ko.md, ko/reviews/*-ko.md (요청 시에만, 한국어)
          en/{Tag}.md (주제 인덱스 항목 추가)
          $KB_INBOX/notes/{stem}.md + {stem}.img/ (pdf2md 전문 노트, vault 밖)
          extract/YYYY-MM-DD_pNN.txt (날짜별 통합, ~2MB 분할, git tracked, 모니터링 필요)
          Drive kb.pdf/YYYY/, kb.zip/YYYY/ (archive_drive.py)
script:   pdf2md/pdf2md.sh, pdf2md/rename_notes.py, pdf2md/archive_drive.py
          (process_pdf.py, batch_process_pdfs.py는 legacy)
related:  SKILL.md (단일 원저, 전체 흐름), SKILL_REVIEW.md (단일 리뷰)
note:     명령은 master vault 루트에서 export KB_INBOX=/mnt/d/pdf2md 후 실행
-->

# Monthly Batch PDF → Obsidian MD Workflow

## 개요
많은 수(수십~수백)의 PDF를 한 번에 처리할 때의 워크플로우.
**① PDF 분류 → ② 파일명 정리 → ③ 태그 제안·검토 → ④ MD 내용 생성 → ⑤ 커밋 → ⑥ Drive 보관** 순서로 구성되며,
각 단계를 소단위(chunk)로 나누어 진행한다. PDF는 vault 밖 inbox(`$KB_INBOX`, 기본 `/mnt/d/pdf2md`)에 두고,
노트는 모두 master vault **kb-taejoon**에 먼저 쓴다(주제 vault 배분 매핑은 아직 미정). 전체 흐름은 `SKILL.md` "현재 흐름" 참조.

## 핵심 원칙
1. **한 번에 1 chunk씩**: 전체를 동시에 처리하지 않고 15-20개씩 chunk로 나눠 순차 처리
2. **chunk 단위 검증**: 각 chunk 완료 후 파일명·분류(article/review)가 올바른지 확인
3. **subagent는 1회 1개만**: 병렬 subagent는 최대 2개로 제한 (너무 많으면 에러 추적 불가)
4. **dry-run 필수**: 실제 rename 전에 `rename_notes.py apply --dry-run`으로 충돌·오류를 먼저 확인
5. **노트 전문 읽기**: MD 작성 시 `$KB_INBOX/notes/{stem}.md`를 끝까지 읽는다(일부만 읽고 쓰지 않음).
   병렬 sub-agent로 나눠도 되지만 각 sub-agent가 맡은 노트 전체를 읽어야 한다
6. **태그는 먼저 제안**: 노트를 쓰기 전에 논문별 주제 태그 표를 사용자에게 보여 주고 검토를 받는다(`KEYWORDS.md`)
7. **기본 영어**: `en/articles/`, `en/reviews/`. 한국어(`ko/…/{stem}-ko.md`)는 요청 시에만

## 작업 흐름 (2단계 파이프라인)

```
Phase 1 (Python + LLM 확인) — 전문 노트 + 이름 정리
  Step 0: PDF 목록 수집
  Step 1: pdf2md (전체 한 번에)        → $KB_INBOX/notes/{stem}.md + {stem}.img/
  Step 2: rename_notes.py plan → chunk 단위 keyword·type 확인 → apply

Phase 2 (LLM) — 노트 전문 → 상세 MD 노트 (지능적)
  Step 2b: 주제 태그 제안 표 → 사용자 검토
  Step 3: Chunk 단위 MD 내용 채우기
  → en/articles/, en/reviews/ (ko/…/{stem}-ko.md는 요청 시), en/{Tag}.md, extract/
  Step 4: 검증 및 commit
  Step 5: Drive 보관 (archive_drive.py)
```

---

## Step 0: PDF 목록 수집

```bash
export KB_INBOX=/mnt/d/pdf2md
ls "$KB_INBOX"/*.pdf > /tmp/all_pdfs.txt
wc -l /tmp/all_pdfs.txt
```

이미 올바른 형식의 파일명을 가진 PDF를 식별한다:
```bash
# 이미 Author2024_Journal_Keyword 형식인 파일 확인
ls "$KB_INBOX"/*[0-9][0-9][0-9][0-9]_*_*.pdf 2>/dev/null
# 이미 -review.pdf 형식 확인
ls "$KB_INBOX"/*-review.pdf 2>/dev/null
```

---

## Step 1: pdf2md (전체 한 번에)

```bash
bash tools/pdf2md/pdf2md.sh "$KB_INBOX" --lite     # Windows: tools\pdf2md\pdf2md.ps1 -Dir D:\pdf2md -Lite
```

- PDF **전체**를 `$KB_INBOX/notes/{stem}.md` + `{stem}.img/`로 변환한다. 이미 노트가 있는 PDF는 건너뛴다.
- 실패 목록이 끝에 출력된다(손상 PDF 등). 실패한 PDF는 별도로 확인한다.
- 대량이면 시간이 걸린다(스캔 PDF는 OCR). 중단돼도 다시 실행하면 이어서 진행된다.

---

## Step 2: 이름 정리 (`rename_notes.py`)

```bash
python3 tools/pdf2md/rename_notes.py plan "$KB_INBOX"   # -> $KB_INBOX/notes/rename_plan.tsv (DOI 검증 + 저자/연도/저널/유형)
```

`rename_plan.tsv`를 **15-20행씩 chunk로** LLM이 확인한다. 각 행마다 `notes/{stem}.md`의 제목·초록을 읽고:
- `keyword` 입력(주제 단어 `+` 연결), `type` 확인(article/review/protocol/sm/news)
- `check` 열 처리: `NO-VERIFIED-DOI`, `doi-from-title-search`, `group-or-no-author`, `journal-crossref-*`,
  `preprint-match`, `existing name changes`, `news`/`sm`(원 논문 값 사용) — 상세는 `SKILL.md` Step 1b
- 프로젝트 범위 밖 PDF는 `keyword`를 비워 둔다(apply가 건너뜀)

chunk마다 적용한다(apply는 keyword가 있는 행만 처리하므로 chunk 단위 진행이 자연스럽다):
```bash
python3 tools/pdf2md/rename_notes.py apply "$KB_INBOX" --dry-run
python3 tools/pdf2md/rename_notes.py apply "$KB_INBOX" \
  --check-dir en/articles --check-dir en/reviews \
  --check-dir ko/articles --check-dir ko/reviews --check-dir ko/protocols
python3 tools/pdf2md/rename_notes.py undo "$KB_INBOX"    # 마지막 apply 되돌리기
```
- `--check-dir`는 kb-taejoon 기준이며, ko 폴더의 `{stem}-ko.md`도 기존 노트로 인식한다.
- 오류(잘못된 토큰·`Unknown`·중복·기존 파일)가 하나라도 있으면 아무것도 바꾸지 않으므로 덮어쓰기 위험이 없다.
- 수동 `mv` 금지: PDF·노트·그림 stem이 어긋난다.

`doi_journal_map.json`에 없는 저널은 `check`에 표시된다 → 약어를 정해 map에 추가하고 다음 plan부터 반영.

### chunk 검증

```bash
echo "=== PDF without note ===" && for f in "$KB_INBOX"/*.pdf; do s=$(basename "$f" .pdf); [ -f "$KB_INBOX/notes/$s.md" ] || echo "$s"; done
echo "=== Unknown in filename ===" && ls "$KB_INBOX"/*Unknown* 2>/dev/null || echo "(none)"
echo "=== rows without keyword ===" && awk -F'\t' 'NR>1 && $6==""{print $1}' "$KB_INBOX/notes/rename_plan.tsv"
```

| 확인 사항 | 방법 |
|----------|------|
| PDF-노트 stem 일치 | 위 "PDF without note"가 비어 있음 |
| 리뷰/프로토콜 접미사 | `ls "$KB_INBOX"/*-review.pdf "$KB_INBOX"/*-protocol.pdf` |
| 중복 이름 없음 | apply가 검사 (대소문자 무시) |
| 올바른 연도 범위 | `ls "$KB_INBOX" \| grep -oP '[12][09]\d{2}' \| sort \| uniq -c` |

문제가 없으면 다음 chunk로 이동. 문제가 있으면 plan을 고친 뒤 apply(또는 undo 후 재적용).

---

## Step 2b: 주제 태그 제안 → 사용자 검토

chunk의 각 노트를 읽고 vault `KEYWORDS.md`의 태그로 표를 만들어 사용자에게 보여 준 뒤 **검토를 기다린다**
(형식·판단 기준은 `SKILL.md` Step 1c):

| 논문(stem) | 제안 태그 | 근거 (본문에서 확인한 내용) | 확신 |
|---|---|---|---|

- 확정된 태그는 frontmatter `tags: [YYYY-MM, <Tag>…]`, 인덱스 노트 `en/{Tag}.md`, Drive 파일명(주 태그만)에 쓰인다.
- 같은 주 태그끼리 묶어 두면 Step 5의 `archive_drive.py --tag` 실행이 편하다.

---

## Step 3: Chunk 단위 MD 내용 채우기

### 노트 확인

```bash
# 너무 작은 노트(추출 실패·스캔 PDF OCR 미설치 등) 확인
for f in "$KB_INBOX"/notes/*.md; do
  size=$(wc -c < "$f")
  [ "$size" -lt 2000 ] && echo "⚠️  Too small: $f ($size bytes)"
done
# 문제 PDF는 rapidocr 설치 후 재변환: bash tools/pdf2md/pdf2md.sh <폴더> --force (전체 재변환이므로 별도 폴더에서 권장)
```

### LLM 내용 생성 (subagent 사용)

MD 파일을 생성할 때는 **1회에 1개 subagent(최대 15-20개 파일)**로 제한:

```bash
# chunk당 15-20개 파일씩, subagent 1개만 실행
# chunk aa: 19 files (파일명 리스트)
# chunk ab: 19 files
# ...
```

**subagent 태스크 내용에 포함할 사항**:

```
1. 다음 19개 논문의 MD 노트를 작성해주세요 (파일명 = PDF stem에서 -review/-protocol 제거).
2. 각 논문은 $KB_INBOX/notes/{stem}.md 전문을 끝까지 읽으세요 (일부만 읽고 쓰지 말 것).
3. 그림은 노트의 [IMAGE: ...] 파일($KB_INBOX/notes/{stem}.img/)을 필요할 때만 여세요.
4. 기본은 영어로 작성합니다. (한국어를 요청받은 경우에만 ko/…/{stem}-ko.md를 추가로 작성)
5. 제목은 영어 원문을 유지합니다.
6. Citation은 NLM 형식을 사용합니다.
7. 다음 형식으로 작성 (kb-taejoon 기준):
   - en/articles/: Background → Key Experiment Methods → Results → Perspective
   - en/reviews/: Overview → Key Topics → Key Findings → Perspective → Key References
8. frontmatter: tags [YYYY-MM, <검토 완료된 주제 태그>…], extract, extract_file, (선택) raw_data, log.
9. footer 필수: *Processed by **{MODEL}** ({TOOL}) on {YYYY-MM-DD}*
```

**subagent 실행 전 체크리스트**:

- [ ] 대상 MD 파일의 개수가 15-20개 이내인가?
- [ ] 모든 PDF에 같은 stem의 `$KB_INBOX/notes/{stem}.md`가 있는가?
- [ ] 주제 태그를 사용자가 검토했는가?
- [ ] 리뷰 파일은 en/reviews/로 경로가 올바른가? (ko 노트는 `-ko` 접미사)
- [ ] PDF 파일명과 MD 파일명의 basename이 일치하는가?

### subagent 완료 후 검증

```bash
echo "=== TODO 남은 파일 ==="
grep -rl "TODO" en/articles/ en/reviews/ ko/articles/ ko/reviews/ | wc -l
grep -rl "TODO" en/articles/ en/reviews/ ko/articles/ ko/reviews/

echo "=== footer 없는 파일 ==="
grep -rL "Processed by" en/articles/ en/reviews/ ko/articles/ ko/reviews/
```

chunk의 노트를 다 쓴 뒤:
- pdf2md 전문을 `extract/YYYY-MM-DD_pNN.txt`에 `===== <stem> =====` 블록으로 append(companion은 블록 안 `[SM]`/`[NEWS]`, ~2MB에서 분할)
  하고 en/ko 노트 양쪽 `extract_file`을 맞춘다 — `SKILL.md` "extract_file 필수".
- 태그별 인덱스 노트 `en/{Tag}.md`에 항목(NLM citation, DOI, `[[{stem}|en]] · [[{stem}-ko|ko]]`)을 추가한다 — `SKILL.md` Step 3b.

**에러 발생 시 대응**:

| 에러 | 원인 | 대응 |
|------|------|------|
| subagent 응답 없음 | 타임아웃 | chunk를 더 작게 나누어 재시도 (10개 이하) |
| 노트 없음/너무 작음 | pdf2md 실패·스캔 PDF | rapidocr 설치 후 재변환 |
| 내용이 깔끔하지 않음 | 텍스트 추출 불량 | 해당 PDF 수동 처리 |
| 잘못된 분류 (article/review) | plan의 type 오판별 | plan 수정 후 apply, MD 파일 이동 |

---

## Step 4: 최종 검증 및 commit

### 통합 검증

```bash
# 1. 모든 MD에 TODO 없음
echo "TODO remaining: $(grep -rl 'TODO' en/articles/ en/reviews/ ko/articles/ ko/reviews/ | wc -l)"

# 2. 모든 MD에 footer 있음
echo "Without footer: $(grep -rL 'Processed by' en/articles/ en/reviews/ ko/articles/ ko/reviews/ | wc -l)"

# 3. inbox PDF ↔ en 노트 매칭 (아직 Drive 보관 전, companion 제외)
echo "=== PDF without en note ==="
for f in "$KB_INBOX"/*.pdf; do
  base=$(basename "$f" .pdf)
  [[ "$base" == *-sm || "$base" == *-news ]] && continue
  note=${base%-review}; note=${note%-protocol}
  [ ! -f "en/articles/$note.md" ] && [ ! -f "en/reviews/$note.md" ] && [ ! -f "en/protocols/$note.md" ] \
    && echo "  MISSING: $base"
done

# 4. ko 노트는 -ko 접미사 + en 짝 확인
echo "=== ko note without -ko suffix / en pair ==="
for f in ko/articles/*.md ko/reviews/*.md; do
  [ -e "$f" ] || continue
  b=$(basename "$f" .md)
  [[ "$b" != *-ko ]] && echo "  NO -ko: $f" && continue
  d=$(basename "$(dirname "$f")")
  [ ! -f "en/$d/${b%-ko}.md" ] && echo "  no en pair: $f"
done

# 5. extract 블록 확인
echo "=== en note without extract block ==="
for f in en/articles/*.md en/reviews/*.md; do
  b=$(basename "$f" .md)
  x=$(sed -n 's/^extract_file: *//p' "$f")
  grep -qxF "===== $b =====" "$x" 2>/dev/null || echo "  $b"
done

# 6. 중복 파일명 확인 (이름 위키링크이므로 vault 전체에서 유일해야 함)
echo "Duplicate filenames:"
find en ko -name '*.md' -printf '%f\n' | sort | uniq -d
```

### 최종 통계

```bash
echo "=== Final Stats ==="
echo "Inbox PDFs: $(ls "$KB_INBOX"/*.pdf | wc -l)"
echo "Articles (en/articles/): $(ls en/articles/*.md | wc -l)"
echo "Reviews (en/reviews/): $(ls en/reviews/*.md | wc -l)"
echo "Korean notes (-ko): $(ls ko/articles/*-ko.md ko/reviews/*-ko.md 2>/dev/null | wc -l)"
echo "Review PDFs (-review.pdf): $(ls "$KB_INBOX"/*-review.pdf | wc -l)"
```

### commit

```bash
# tools submodule 변경사항이 있으면 먼저 처리
cd tools
git add -A
git commit -m "update: monthly batch processing $(date +%Y-%m)"
git push origin main
cd ..

# main vault (kb-taejoon)
git add en/ ko/ extract/ tools
git commit -m "add: monthly batch $(date +%Y-%m) — N articles, N reviews"
git push origin main
```

commit 메시지 형식: `add: monthly batch {YYYY-MM} — {N} articles, {M} reviews`

---

## Step 5: Drive 보관 (`archive_drive.py`) — 커밋 후

노트가 커밋된 뒤, **주 태그별로** inbox의 PDF와 pdf2md 산출물을 Drive에 보관한다
(예전의 "PDF를 `ko/pdf/done/`으로 이동" 단계를 대체):

```bash
python3 tools/pdf2md/archive_drive.py "$KB_INBOX" --drive /mnt/d/GD-taejoon.kwon \
  --tag BrainOrganoid STEM1 STEM2 ... --dry-run          # 연도·대상 경로 미리보기
python3 tools/pdf2md/archive_drive.py "$KB_INBOX" --drive /mnt/d/GD-taejoon.kwon \
  --tag BrainOrganoid STEM1 STEM2 ... --delete-inbox     # 검증 후 inbox 사본 삭제
```

- PDF → `kb.pdf/YYYY/{stem}-{Tag}.pdf`, md+그림 → `kb.zip/YYYY/{stem}-{Tag}.zip`(companion 포함), `YYYY` = 출판연도.
- `STEM`은 PDF stem(`-review`/`-protocol` 포함). 하위 키워드는 파일명에 넣지 않고, 주제 태그가 없으면 `--tag` 생략.
- 해시·zip 무결성 검증 후에만 `--delete-inbox`가 inbox 사본을 지운다. 노트를 만들지 않은 PDF는 inbox에 남긴다.
- 상세는 `SKILL.md` Step 5, `pdf2md/README.md`.

---

## Chunk 분할 템플릿

대량 처리 시 사용할 chunk 분할 템플릿:

```bash
# 파일 목록 생성
ls "$KB_INBOX"/*.pdf > /tmp/all_pdfs.txt
TOTAL=$(wc -l < /tmp/all_pdfs.txt)
CHUNK_SIZE=18

echo "Total PDFs: $TOTAL"
echo "Split across $(( (TOTAL + CHUNK_SIZE - 1) / CHUNK_SIZE )) chunks"

# split 실행
split -l $CHUNK_SIZE /tmp/all_pdfs.txt /tmp/monthly_chunk_

# 각 chunk 상태 확인
for c in /tmp/monthly_chunk_*; do
  n=$(wc -l < "$c")
  echo "  $(basename $c): $n files"
done
```

## 알려진 오류 패턴

> 아래 1~6은 legacy `process_pdf.py`에서 관찰된 문제다. `rename_notes.py`는 Crossref 제목 대조로 DOI를 검증하고
> 충돌 시 전체 중단하지만, 저널 매핑(3)·리뷰 분류(4)는 여전히 plan 확인 단계에서 점검한다.

1. **process_pdf.py 연도 추출 실패**: 개발(Development) 저널의 `dev20xxxx.pdf` 파일명에서 연도 추출 오류 (예: `dev205125` → `Mengistu2051_Development`로 출력). 개발 저널의 경우DOI에서 연도를 직접 확인 후 보정.

2. **저자명 misidentification**: 첫 페이지에 있는 다른 정보(Name, Journal homepage 등)를 저자명으로 추출하는 경우가 있음. CrossRef API로 저자명을 직접 확인할 것.

3. **저널명 misidentification**: DOI prefix 기반 저널 매핑이 부족하여 예측 실패 (예: `s41587` → NatBiotechnol이 `doi_journal_map.json`에 없어 `Unknown` 처리됨). 이런 경우 `tools/doi_journal_map.json`에 새로운 prefix를 추가할 것.

4. **리뷰 오분류**: `process_pdf.py`의 review detection은 본문 키워드 기반이라 오류 있음. 제목에 "review"가 없어도 리뷰일 수 있고, 반대로 제목에 "review"가 있어도 원저일 수 있음. **반드시 직접 확인**.

5. **Name collision**: 서로 다른 PDF가 동일한 target name으로 추천되면 나중에 처리된 파일이 먼저 파일을 조용히 덮어씀. dry-run에서 반드시 중복 확인.

6. **extracted text 없음**: `process_pdf.py`가 텍스트 추출에 실패했지만 MD 파일은 생성한 경우. 추출 텍스트 파일이 없으면 직접 PDF에서 추출.

## Reference: 자주 사용되는 DOI prefix → 저널 매핑

| DOI prefix | 저널 약어 | `doi_journal_map.json` 등록 여부 |
|-----------|----------|-------------------------------|
| 10.1038/s41586 | Nature | ✅ |
| 10.1038/s41467 | NatCommun | ✅ |
| 10.1038/s41587 | NatBiotechnol | ❌ (추가 필요) |
| 10.1038/s41551 | NatBiomedEng | ❌ (추가 필요) |
| 10.1038/s41556 | NatCellBiol | ✅ |
| 10.1038/s41598 | SciRep | ✅ |
| 10.1038/s41584 | NatRevRheumatol | ✅ |
| 10.1038/s41572 | NatRevDisPrimers | ❌ (추가 필요) |
| 10.1038/s41574 | NatRevEndocrinol | ❌ (추가 필요) |
| 10.1038/s41593 | NatNeurosci | ❌ (추가 필요) |
| 10.1126/science | Science | ✅ |
| 10.1126/sciadv | SciAdv | ✅ |
| 10.1016/j.cub | CurrBiol | ❌ (추가 필요) |
| 10.1016/j.cell | Cell | ✅ |
| 10.1016/j.isci | iScience | ✅ |
| 10.1242/dev | Development | ✅ |
| 10.7554/eLife | eLife | ✅ |
| 10.1186/s13059 | GenomeBiol | ❌ (추가 필요) |
| 10.3389/fcell | FrontCellDevBiol | ✅ |
| 10.3389/fimmu | FrontImmunol | ❌ (추가 필요) |

새로운 매핑은 `tools/doi_journal_map.json`에 추가한 후 사용한다.
