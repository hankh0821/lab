"""고유 ID 검사의 공통 로직: 매핑(notes/FEATURE_MAP.md)과 테스트 주석이 서로 맞는지 본다."""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_PATH = APP / "notes" / "FEATURE_MAP.md"
TEST_DIRS = [APP / "catalog" / "tests", APP / "reservations" / "tests"]

DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
FEATURE_ID = re.compile(rf"F-({DOMAINS})-(\d{{3}})")
TEST_ID = re.compile(rf"T-({DOMAINS})-(\d{{3}})-(FUNC|REG|INT|PERF)-(\d{{3}})")
ENTRY = re.compile(r"(\S+)\s*→\s*(test_\w+)")
CODE_FILE = re.compile(r"`([\w/]+\.(?:py|html))")
TEST_DEF = re.compile(r"\s*def (test_\w+)\(")
NEEDS_ID = re.compile(r"test_[23]_(features|problem)\.py")  # 문제 1의 테스트는 베이스라인 뒤라 주석 ID가 없다


def map_rows():
    """매핑의 기능 행 → [칸 목록]."""
    lines = MAP_PATH.read_text(encoding="utf-8").splitlines()
    return [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines if line.startswith("| F-")]


def entries(row):
    """테스트 칸 → [(테스트 ID, 테스트 이름)]. 형식이 틀린 항목은 (원문, None)."""
    found = []
    for text in filter(None, (part.strip() for part in row[3].split("<br>"))):
        match = ENTRY.fullmatch(text)
        found.append((match.group(1), match.group(2)) if match else (text, None))
    return found


def test_functions():
    """테스트 함수마다 (파일 이름, 함수 이름, 바로 위 주석의 테스트 ID 목록)."""
    for folder in TEST_DIRS:
        for file in sorted(folder.glob("test_*.py")):
            if file.name.endswith("_ids.py"):
                continue
            lines = file.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                match = TEST_DEF.match(line)
                if not match:
                    continue
                above, comments = index - 1, []
                while above >= 0 and lines[above].strip().startswith(("#", "@")):
                    comments.append(lines[above])
                    above -= 1
                ids = [found.group(0) for found in TEST_ID.finditer(" ".join(comments))]
                yield file.name, match.group(1), ids


def format_errors():
    errors = []
    rows = map_rows()
    if not rows:
        return ["매핑에 기능 행이 없다"]
    for row in rows:
        if len(row) != 5:
            errors.append(f"{row[0]}: 칸이 5개가 아니라 {len(row)}개다")
            continue
        feature = FEATURE_ID.fullmatch(row[0])
        if not feature:
            errors.append(f"{row[0]}: 기능 ID 형식이 아니다")
            continue
        for test_id, name in entries(row):
            test = TEST_ID.fullmatch(test_id)
            if not test or name is None:
                errors.append(f"{row[0]}: 「테스트 ID → 이름」 형식이 아니다: {test_id}")
            elif test.group(1, 2) != feature.group(1, 2):
                errors.append(f"{row[0]}: 테스트 ID {test_id}의 영역 · 번호가 기능 ID와 다르다")
    return errors


def duplicate_errors():
    features = [row[0] for row in map_rows()]
    tests = [test_id for row in map_rows() if len(row) == 5 for test_id, _ in entries(row)]
    return [f"중복 ID: {value}" for ids in (features, tests) for value in sorted(set(ids)) if ids.count(value) > 1]


def link_errors():
    """끊어진 참조(없는 파일 · 테스트)와, 매핑과 테스트 주석이 어긋나는 곳."""
    errors = []
    functions = list(test_functions())
    mapped = set()
    for row in (row for row in map_rows() if len(row) == 5):
        errors += [f"{row[0]}: 코드 칸의 파일이 없다: {path}" for path in CODE_FILE.findall(row[2]) if not (APP / path).is_file()]
        for test_id, name in entries(row):
            if name is None:
                continue
            mapped.add((test_id, name))
            found = [ids for _, function, ids in functions if function == name]
            if not found:
                errors.append(f"{row[0]}: 매핑의 테스트가 없다: {name}")
            elif any(found) and not any(test_id in ids for ids in found):
                errors.append(f"{row[0]}: {name}의 주석 ID가 매핑의 {test_id}와 다르다")
    for file, name, ids in functions:
        if not ids and NEEDS_ID.fullmatch(file):
            errors.append(f"{file}: {name} 위 주석에 테스트 ID가 없다")
        errors += [f"{file}: {name}의 {test_id}가 매핑에 없다" for test_id in ids if (test_id, name) not in mapped]
    return errors


class IdChecks:
    """SimpleTestCase와 함께 상속해 쓴다."""

    # 기능 · 테스트 ID가 정한 형식이다
    def test_ids_format(self):
        self.assertEqual(format_errors(), [])

    # 같은 ID를 두 번 쓰지 않는다
    def test_ids_unique(self):
        self.assertEqual(duplicate_errors(), [])

    # 매핑과 코드 · 테스트 주석이 서로 맞는다
    def test_ids_links(self):
        self.assertEqual(link_errors(), [])
