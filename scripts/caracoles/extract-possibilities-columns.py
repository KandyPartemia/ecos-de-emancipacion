import json
import logging
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import pdfplumber
from pypdf import PdfReader

logging.getLogger("pypdf").setLevel(logging.ERROR)


ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = ROOT / "content" / "caracoles" / "source-pdfs"
OUTPUT = ROOT / "tmp" / "caracoles-possibilities-columns.json"
DATABASES = ROOT / "tmp" / "possibilities-databases"

GRADE_DIRS = {
    "primer-grado": "1",
    "segundo-grado": "2",
    "tercer-grado": "3",
}

TARGET_GRADE = str(__import__("os").environ.get("TARGET_GRADE", "")).strip()

FIELD_CODES = {
    "DHC": "De lo Humano y lo Comunitario",
    "ENS": "\u00c9tica, Naturaleza y Sociedades",
    "LEN": "Lenguajes",
    "SYPC": "Saberes y Pensamiento Cient\u00edfico",
}

INTRO_MARKERS = (
    "nombre del informático",
    "nombre del informatico",
    "correspondiente al proyecto académico",
    "correspondiente al proyecto academico",
    "estructura general",
)


def clean(value):
    return (
        str(value or "")
        .replace("ﬁ", "fi")
        .replace("ﬂ", "fl")
        .replace("´", "'")
        .replace("–", "-")
        .replace("—", "-")
    )


def compact(value):
    return re.sub(r"\s+", " ", clean(value)).strip()


def field_from_path(pdf_path):
    code_match = re.search(r"POS_([^_]+)_\d+", pdf_path.stem, re.I)
    code = code_match.group(1).upper() if code_match else ""
    return FIELD_CODES.get(code, code)


def is_real_start(plain_text):
    normalized = compact(plain_text).lower()
    if len(re.findall(r"Proyecto Acad[eé]mico\s+\d+", plain_text, re.I)) < 3:
        return False
    return not any(marker in normalized for marker in INTRO_MARKERS)


def header_positions(lines):
    for line in lines:
        matches = list(re.finditer(r"Proyecto Acad[eé]mico\s+(\d+)", line, re.I))
        if len(matches) == 3:
            return [(match.start(), int(match.group(1))) for match in matches]
    return []


def split_columns(pdf_page, top):
    width = float(pdf_page.width)
    boundaries = [width * 0.04, width * 0.35, width * 0.65, width * 0.96]
    columns = []
    for index in range(3):
        crop = pdf_page.crop((boundaries[index], top, boundaries[index + 1], float(pdf_page.height) * 0.93))
        columns.append(clean(crop.extract_text(x_tolerance=2, y_tolerance=3) or "").splitlines())
    return columns


def meaningful_blocks(lines):
    blocks = []
    current = []
    for raw_line in lines:
        line = compact(raw_line)
        if not line:
            if current:
                blocks.append(current)
                current = []
            continue
        if current and current[-1].endswith("-"):
            current[-1] = current[-1][:-1] + line
        else:
            current.append(line)
    if current:
        blocks.append(current)
    return blocks


def page_range(text):
    matches = list(re.finditer(r"\bpp?\.\s*(\d+)(?:\s*-\s*(\d+))?", text, re.I))
    if not matches:
        return None
    starts = [int(match.group(1)) for match in matches]
    ends = [int(match.group(2) or match.group(1)) for match in matches]
    return min(starts), max(ends)


def parse_sources(lines):
    concepts = []
    multiples = []
    in_multiples = False
    buffer = []
    bullet_buffer = False
    current_parent = None

    for raw_line in lines:
        line = compact(raw_line)
        if not line:
            continue
        if re.search(r"Múltiples Lenguajes", line, re.I):
            in_multiples = True
            current_parent = None
            line = re.sub(r"^.*?Múltiples Lenguajes\s*:\s*", "", line, flags=re.I)
            buffer = []
            bullet_buffer = False
            if not line:
                continue

        if re.fullmatch(r"(?:\d+|\d+\s+de\s+\d+)", line, re.I):
            continue
        if re.search(r"Proyecto Acad[eé]mico|Video PPA:|\bPPA\s*\d+", line, re.I):
            buffer = []
            bullet_buffer = False
            continue

        is_bullet = line.startswith(("•", "·", "�", "-"))
        if is_bullet:
            buffer = [re.sub(r"^[•·�\-\s]+", "", line)]
            bullet_buffer = True
        elif buffer and buffer[-1].endswith("-"):
            buffer[-1] = buffer[-1][:-1] + line
        else:
            buffer.append(line)

        joined = compact(" ".join(buffer))
        pages = page_range(joined)
        if not pages:
            continue

        target = multiples if in_multiples else concepts
        prefix = re.split(r"\bpp?\.\s*\d+", joined, maxsplit=1, flags=re.I)[0]
        prefix = re.sub(r"^[•·�\-\s]+", "", prefix).strip(" ,.;:")
        if bullet_buffer:
            if current_parent is not None and current_parent < len(target):
                target[current_parent]["endPage"] = max(target[current_parent]["endPage"], pages[1])
                target[current_parent]["pagesLabel"] = (
                    f"p. {target[current_parent]['startPage']}"
                    if target[current_parent]["startPage"] == target[current_parent]["endPage"]
                    else f"pp. {target[current_parent]['startPage']}-{target[current_parent]['endPage']}"
                )
        elif prefix:
            target.append(
                {
                    "title": prefix,
                    "startPage": pages[0],
                    "endPage": pages[1],
                    "pagesLabel": f"p. {pages[0]}" if pages[0] == pages[1] else f"pp. {pages[0]}-{pages[1]}",
                }
            )
            current_parent = len(target) - 1
        buffer = []
        bullet_buffer = False

    return concepts, multiples


def fuzzy_key(value):
    normalized = unicodedata.normalize("NFD", clean(value).replace("�", ""))
    return re.sub(r"[^a-z0-9]+", " ", normalized.encode("ascii", "ignore").decode("ascii").lower()).strip()


def restore_titles(records, candidates):
    restored = []
    for record in records:
        same_pages = [
            candidate
            for candidate in candidates
            if candidate["startPage"] == record["startPage"]
            and candidate["endPage"] == record["endPage"]
        ]
        if not same_pages:
            same_pages = [candidate for candidate in candidates if candidate["startPage"] == record["startPage"]]
        if same_pages:
            target = fuzzy_key(record["title"])
            best = max(
                same_pages,
                key=lambda candidate: SequenceMatcher(None, target, fuzzy_key(candidate["title"])).ratio(),
            )
            restored.append({**record, "title": best["title"]})
        else:
            restored.append(record)
    return restored


def parse_title_and_product(lines, project_number):
    blocks = meaningful_blocks(lines)
    flat = [compact(" ".join(block)) for block in blocks]
    marker = re.compile(rf"Proyecto Acad[eé]mico\s+{project_number}\b", re.I)
    marker_index = next((index for index, text in enumerate(flat) if marker.search(text)), -1)
    if marker_index < 0:
        return "", ""

    candidates = []
    for text in flat[marker_index + 1 :]:
        if re.search(r"Video PPA:|\bpp?\.\s*\d+|Múltiples Lenguajes", text, re.I):
            break
        text = re.sub(r"\b1 de [12]\b", "", text).strip()
        if text:
            candidates.append(text)
        if len(candidates) >= 2:
            break
    return (candidates + ["", ""])[:2]


records = []
warnings = []

for grade_dir, grade in GRADE_DIRS.items():
    if TARGET_GRADE and grade != TARGET_GRADE:
        continue
    possibility_dir = SOURCE_ROOT / grade_dir / "posibilidades"
    for pdf_path in sorted(possibility_dir.glob("POS_*.pdf")):
        reader = PdfReader(str(pdf_path))
        layout_reader = pdfplumber.open(str(pdf_path))
        field = field_from_path(pdf_path)
        file_start = len(records)
        warning_start = len(warnings)
        pages = [clean(page.extract_text() or "") for page in reader.pages]
        starts = [i for i, page in enumerate(pages) if is_real_start(page)]
        next_start = dict(zip(starts, starts[1:] + [len(pages)]))
        seen_project_numbers = set()
        page_index = 0
        while page_index < len(reader.pages):
            page = reader.pages[page_index]
            plain = pages[page_index]
            if not is_real_start(plain):
                page_index += 1
                continue

            layout = clean(page.extract_text(extraction_mode="layout") or "")
            positions = header_positions(layout.splitlines())
            if len(positions) != 3:
                warnings.append(f"{pdf_path.name} p. {page_index + 1}: no se localizaron tres columnas")
                page_index += 1
                continue

            detected_numbers = [number for _, number in positions]
            if any(number in seen_project_numbers for number in detected_numbers):
                next_number = max(seen_project_numbers, default=0) + 1
                positions = [
                    (position, next_number + index)
                    for index, (position, _) in enumerate(positions)
                ]
            seen_project_numbers.update(number for _, number in positions)

            # The source lists begin below the product row. Starting here prevents
            # project titles, products and the shared PPA video from contaminating
            # the first curricular reference in each column.
            columns = split_columns(layout_reader.pages[page_index], float(layout_reader.pages[page_index].height) * 0.39)
            page_count_match = re.search(r"\b1 de (\d+)\b", plain)
            declared = int(page_count_match.group(1)) if page_count_match else None
            boundary = next_start[page_index]
            boundary = next((
                i for i in range(page_index + 1, boundary)
                if re.search(r"Videos\s+acad[eé]micos\s*\|\s*Trimestre", pages[i], re.I)
            ), boundary)
            table_page_count = boundary - page_index
            if boundary == len(pages):
                table_page_count = min(table_page_count, declared or 1)
                while page_index + table_page_count < boundary and re.search(
                    r"\bpp?\.\s*\d+|Múltiples Lenguajes",
                    pages[page_index + table_page_count], re.I,
                ):
                    table_page_count += 1
            if declared is not None and declared != table_page_count:
                warnings.append(f"{pdf_path.name} p. {page_index + 1}: {declared} declared, {table_page_count} scanned")
            reviewed_pages = [page_index + 1]
            column_evidence = [[{"page": page_index + 1, "lines": lines.copy()}] for lines in columns]

            for continuation_offset in range(1, table_page_count):
                continuation_index = page_index + continuation_offset
                if continuation_index >= len(reader.pages):
                    warnings.append(
                        f"{pdf_path.name} p. {page_index + 1}: "
                        f"faltó la continuación {continuation_offset + 1} de {table_page_count}"
                    )
                    break
                pdf_page = layout_reader.pages[continuation_index]
                continuation = split_columns(pdf_page, float(pdf_page.height) * 0.03)
                for index, lines in enumerate(continuation):
                    columns[index].extend(lines)
                    column_evidence[index].append({"page": continuation_index + 1, "lines": lines})
                reviewed_pages.append(continuation_index + 1)

            unicode_source = plain
            for continuation_offset in range(1, table_page_count):
                continuation_index = page_index + continuation_offset
                if continuation_index >= len(reader.pages):
                    break
                unicode_source += "\n\n" + clean(reader.pages[continuation_index].extract_text() or "")
            unicode_concepts, unicode_multiples = parse_sources(unicode_source.splitlines())

            volume_match = re.search(r"Tomo\s+(I{1,3})", plain, re.I)
            ppa_match = re.search(r"PPA\s*(\d+)\s*:\s*([^\n\r]+)", plain, re.I)

            for column_index, (_, project_number) in enumerate(positions):
                title, product = parse_title_and_product(columns[column_index], project_number)
                concepts, multiples = parse_sources(columns[column_index])
                concepts = restore_titles(concepts, unicode_concepts)
                multiples = restore_titles(multiples, unicode_multiples)
                records.append(
                    {
                        "grade": grade,
                        "field": field,
                        "bookVolume": volume_match.group(1).upper() if volume_match else "",
                        "ppaNumber": int(ppa_match.group(1)) if ppa_match else None,
                        "ppaTitle": compact(ppa_match.group(2)) if ppa_match else "",
                        "academicProjectNumber": project_number,
                        "academicProjectTitle": title,
                        "product": product,
                        "column": column_index + 1,
                        "possibilitiesPages": reviewed_pages,
                        "declaredTablePages": declared,
                        "columnEvidence": column_evidence[column_index],
                        "conceptBook": concepts,
                        "multiplesLenguajes": multiples,
                        "sourcePdf": str(pdf_path.relative_to(ROOT)).replace("\\", "/"),
                    }
                )

            page_index += table_page_count
        layout_reader.close()
        DATABASES.mkdir(parents=True, exist_ok=True)
        (DATABASES / f"{pdf_path.stem}.json").write_text(
            json.dumps({
                "grade": grade,
                "field": field,
                "status": "extracted-needs-textbook-validation",
                "records": records[file_start:],
                "warnings": warnings[warning_start:],
            }, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(
    json.dumps(
        {
            "records": records,
            "warnings": warnings,
            "summary": {
                "records": len(records),
                "onePageProjects": sum(len(record["possibilitiesPages"]) == 1 for record in records),
                "twoPageProjects": sum(len(record["possibilitiesPages"]) == 2 for record in records),
                "withConcepts": sum(bool(record["conceptBook"]) for record in records),
                "withMultiples": sum(bool(record["multiplesLenguajes"]) for record in records),
            },
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)

print(OUTPUT)
