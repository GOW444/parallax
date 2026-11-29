"""Submission package (STEPS 197): assemble submission/ and a zip, and say what is missing.

Why: the brief assesses a report, an images folder and a video demo. Building the package
by script means it can be rebuilt after the report and video are finished, and the script
refuses to call it complete while a required item is absent, stale or still a placeholder.
"""

import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

from src import config

# (source relative to the repo root, folder inside submission/)
INCLUDE = [
    ("report/A3_report.docx", "report"),
    ("report/A3_report.pdf", "report"),
    ("report/A3_report.md", "report"),
    ("report/latex/A3_report.tex", "report/latex"),
    ("report/workflow.png", "report"),
    ("images", "images"),
    ("notebooks/A3_workflow.ipynb", "notebooks"),
    ("src", "src"),
    ("tests", "tests"),
    ("results", "results"),
    ("data/raw", "data/raw"),
    ("video/A3_slides.pptx", "video"),
    ("video/script.md", "video"),
    ("requirements.txt", "."),
    ("pyproject.toml", "."),
    ("README.md", "."),
]
VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".ipynb_checkpoints")


def find_problems(root: Path) -> list[str]:
    """Items that stop the package from being final (empty list = ready to submit)."""
    problems = []
    if not any(p.suffix.lower() in VIDEO_SUFFIXES for p in (root / "video").glob("*")):
        problems.append("video: no recording found in video/ (mp4, mov, mkv, webm or avi)")
    if not (root / "report" / "A3_report.pdf").exists():
        problems.append(
            "report: report/A3_report.pdf is missing (compile report/latex/A3_report.tex; "
            "the .tex appends the A1 report itself)"
        )
    for name in (
        "README.md",
        "video/A3_slides.pptx",
        "report/A3_report.docx",
        "report/latex/A3_report.tex",
    ):
        path = root / name
        if path.exists() and b"TODO(team)" in _text_bytes(path):
            problems.append(f"{name}: still contains TODO(team) (member names / contributions)")
    problems += _stale(root)
    return problems


def _text_bytes(path: Path) -> bytes:
    """README text, or the text XML of a pptx / docx (both are zips)."""
    if path.suffix not in (".pptx", ".docx"):
        return path.read_bytes()
    try:
        with zipfile.ZipFile(path) as z:
            wanted = (
                (lambda n: n.startswith("ppt/slides/slide"))
                if path.suffix == ".pptx"
                else (lambda n: n == "word/document.xml")
            )
            return b"".join(z.read(n) for n in z.namelist() if wanted(n))
    except zipfile.BadZipFile:  # not a real file: search the raw bytes instead
        return path.read_bytes()


# Generated deliverables, and how to rebuild each one.
DERIVED = {
    "report/A3_report.docx": "python -m src.report && python -m src.export_docx",
    "report/latex/A3_report.tex": "python -m src.report && python -m src.export_latex",
    "video/A3_slides.pptx": "python -m src.slides",
    "report/A3_report.pdf": (
        "compile report/latex/A3_report.tex, then python -m src.package --stamp "
        "report/A3_report.pdf"
    ),
}
STAMPS = "report/build_stamps.json"
PDF, TEX = "report/A3_report.pdf", "report/latex/A3_report.tex"
# Written by the audits, not read by any generator: they must not make outputs look stale.
NOT_INPUTS = {"number_audit.json", "figure_audit.json"}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def results_fingerprint(root: Path) -> str:
    """One hash of every result file the generators read (json and csv in results/).

    Why a hash and not file times: a git clone or checkout sets file times in no particular
    order, so "older than results/" used to flag up-to-date files in a fresh clone.
    """
    digest = hashlib.sha256()
    for path in sorted((root / "results").glob("*")):
        if path.suffix in (".json", ".csv") and path.name not in NOT_INPUTS:
            digest.update(path.name.encode())
            digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def _text_hash(path: Path) -> str:
    return _sha(path.read_bytes().replace(b"\r\n", b"\n"))


def stamp(root: Path, *names: str) -> dict:
    """Record what each generated file was built from (results; for the PDF, the .tex).

    Run right after (re)building a file. The PDF needs its own call after compiling, because
    the compile runs outside Python: python -m src.package --stamp report/A3_report.pdf
    """
    path = root / STAMPS
    stamps = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    fingerprint = results_fingerprint(root)
    for name in names:
        if name not in DERIVED:
            raise ValueError(f"{name} is not a generated deliverable ({', '.join(DERIVED)})")
        entry = {"results": fingerprint}
        if name == PDF and (root / TEX).exists():
            entry["tex"] = _text_hash(root / TEX)
        stamps[name] = entry
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(stamps, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return stamps


def _stale(root: Path) -> list[str]:
    """Generated deliverables built from other results (or, for the PDF, another .tex)."""
    path = root / STAMPS
    stamps = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    fingerprint = results_fingerprint(root)
    out = []
    for name, command in DERIVED.items():
        if not (root / name).exists():
            continue
        entry = stamps.get(name)
        if entry is None:
            out.append(f"{name}: no build stamp, so it may be stale (rebuild with: {command})")
        elif entry["results"] != fingerprint:
            out.append(f"{name}: built from other results/ (rebuild with: {command})")
        elif name == PDF and (root / TEX).exists() and entry.get("tex") != _text_hash(root / TEX):
            out.append(f"{name}: compiled from another .tex (rebuild with: {command})")
    return out


def build(root: Path = config.ROOT) -> dict:
    """Copy the deliverables into submission/, zip them, and return what is still missing."""
    out_dir = root / "submission"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    copied, absent = [], []
    for source, folder in INCLUDE:
        src = root / source
        if not src.exists():
            absent.append(source)
            continue
        if src.is_dir():  # the folder entry names the destination folder itself
            shutil.copytree(src, out_dir / folder, ignore=IGNORE)
        else:
            (out_dir / folder).mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, out_dir / folder / src.name)
        copied.append(source)
    for video in (root / "video").glob("*"):
        if video.suffix.lower() in VIDEO_SUFFIXES:
            (out_dir / "video").mkdir(parents=True, exist_ok=True)
            shutil.copy2(video, out_dir / "video" / video.name)
            copied.append(f"video/{video.name}")
    zip_path = root / "submission.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(out_dir.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(out_dir))
    problems = find_problems(root)
    manifest = {
        "copied": copied,
        "not_in_repo": absent,
        "zip": zip_path.name,
        "zip_mb": round(zip_path.stat().st_size / 1e6, 1),
        "problems": problems,
        "ready_to_submit": not problems,
    }
    (out_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    if sys.argv[1:2] == ["--stamp"]:  # python -m src.package --stamp report/A3_report.pdf ...
        print(json.dumps(stamp(config.ROOT, *sys.argv[2:]), indent=2))
        raise SystemExit(0)
    result = build()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["ready_to_submit"] else 1)
