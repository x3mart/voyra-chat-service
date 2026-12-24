#!/usr/bin/env python3
"""
Собирает содержимое всех текстовых файлов проекта в один .txt.
Запуск: python collect_project.py
"""

import os
from pathlib import Path

# ---------------- НАСТРОЙКИ ----------------
ROOT = Path(__file__).resolve().parent      # папка, где лежит скрипт
OUTPUT = ROOT / "project_dump.txt"
MAX_FILE_SIZE = 500 * 1024                  # байт; больше — пропускаем (0 = без лимита)
INCLUDE_TREE = True                         # писать дерево проекта в начало

SKIP_DIRS = {
    ".git", ".hg", ".svn",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "venv", ".venv", "env", ".tox",
    "node_modules", ".next", "dist", "build", ".turbo",
    ".idea", ".vscode", "coverage", "htmlcov",
    "media", "staticfiles",
}

SKIP_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".zip", ".gz", ".tar", ".rar", ".7z",
    ".mp3", ".mp4", ".avi", ".mov", ".webm",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".pyc", ".pyo", ".so", ".dll", ".exe", ".bin",
    ".db", ".sqlite3", ".pkl",
}

SKIP_FILES = {
    Path(__file__).name,        # сам скрипт
    OUTPUT.name,                # файл результата
    ".env",                     # секреты (убери строку, если нужны)
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "poetry.lock", "Pipfile.lock",
}
# -------------------------------------------


def read_text(path: Path):
    """Возвращает текст или None, если файл бинарный/нечитаемый."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in data[:8192]:          # нулевой байт — почти наверняка бинарник
        return None
    for enc in ("utf-8", "cp1251"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    return data.decode("utf-8", errors="replace")


def iter_files(root: Path):
    """Обход с отсечением мусорных папок (не заходит внутрь них вообще)."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            yield Path(dirpath) / name


def build_tree(root: Path) -> str:
    lines = [root.name + "/"]

    def walk(folder: Path, prefix: str):
        entries = [
            p for p in folder.iterdir()
            if p.name not in SKIP_DIRS and p.name not in SKIP_FILES
        ]
        entries.sort(key=lambda p: (p.is_file(), p.name.lower()))
        for i, p in enumerate(entries):
            last = i == len(entries) - 1
            mark = "└── " if last else "├── "
            lines.append(f"{prefix}{mark}{p.name}{'/' if p.is_dir() else ''}")
            if p.is_dir():
                walk(p, prefix + ("    " if last else "│   "))

    walk(root, "")
    return "\n".join(lines)


def main():
    included = skipped = 0

    with OUTPUT.open("w", encoding="utf-8", newline="\n") as out:
        out.write(f"PROJECT: {ROOT.name}\nROOT: {ROOT}\n\n")
        if INCLUDE_TREE:
            out.write("STRUCTURE:\n" + build_tree(ROOT) + "\n\n")

        for path in iter_files(ROOT):
            rel = path.relative_to(ROOT).as_posix()

            if path.name in SKIP_FILES or path.suffix.lower() in SKIP_EXT:
                skipped += 1
                continue

            size = path.stat().st_size
            if MAX_FILE_SIZE and size > MAX_FILE_SIZE:
                out.write(f"\n===== FILE: {rel} =====\n[пропущен: {size} байт]\n")
                skipped += 1
                continue

            text = read_text(path)
            if text is None:
                skipped += 1
                continue

            out.write(f"\n{'=' * 80}\nFILE: {rel}\n{'=' * 80}\n")
            out.write(text)
            if not text.endswith("\n"):
                out.write("\n")
            included += 1

    print(f"Готово: {OUTPUT}")
    print(f"Добавлено файлов: {included}, пропущено: {skipped}")
    print(f"Размер: {OUTPUT.stat().st_size / 1024:.1f} КБ")


if __name__ == "__main__":
    main()
