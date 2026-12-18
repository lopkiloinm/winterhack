"""Build a portable studio ZIP without seeds, uploads, API credentials or reference ads."""

import json
from zipfile import ZipFile

from northstar import ASSETS, ROOT, ROLES, STORE


def package():
    STORE.mkdir(mode=0o700, exist_ok=True)
    output = STORE / "Northstar.zip"
    sources = [
        "northstar.py",
        *(f"agents/{name}/README.md" for name in ROLES),
        "renderer.py",
        "frost.py",
        "test_renderer.py",
        "test_frost.py",
        "test_northstar.py",
        "studio.html",
        "requirements.txt",
        ".gitignore",
        "film/public/Instrumental.mp3",
    ]
    media = [
        "Holly.mp4",
        "Workshop.mp4",
        "clips/02.mp4",
        "clips/11.mp4",
        "11-04.jpg",
        "overview.jpg",
        *(f"elves/{name}.jpg" for name in ROLES),
    ]
    with ZipFile(output, "w") as bundle:
        for name in sources:
            bundle.write(ROOT / name, name)
        for name in media:
            source = ASSETS / ("Workshop-web.mp4" if name == "Workshop.mp4" else name)
            bundle.write(source, "film/out/factory/" + name)
        bundle.writestr(
            "START.txt",
            """NORTHSTAR / The Christmas Ad Workshop
Python 3.12, FFmpeg and ffprobe on PATH. On Linux install DejaVu fonts.
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python northstar.py
Open http://127.0.0.1:8064 and send the sample brief. No API keys needed.
Run tests: .venv/bin/python -m unittest discover
Local agent identities are generated on first run. Never share .northstar/.
The bundled films use previously generated footage. Live edits run locally.
Agent chat accepts demo or a JSON brief and returns previews, not public renders.
""",
        )
    with ZipFile(output) as bundle:
        if bad := bundle.testzip():
            raise ValueError(bad)
    print(output, output.stat().st_size)


def export_job(key):
    if not (len(key) == 32 and all(c in "0123456789abcdef" for c in key)):
        raise ValueError("Expected a run ID")
    folder = STORE / key
    receipt = json.loads((folder / "receipt.json").read_text())
    if receipt["status"] != "ready":
        raise ValueError("Run not ready")
    output = folder / "Campaign.zip"
    with ZipFile(output, "w") as bundle:
        for name in [
            "receipt.json",
            "draft.mp4",
            "revised.mp4",
            "product.png",
            "stage.glb",
        ]:
            if (folder / name).is_file():
                bundle.write(folder / name, name)
    print(output)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        export_job(sys.argv[1])
    else:
        package()
