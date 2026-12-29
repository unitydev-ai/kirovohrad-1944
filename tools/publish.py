#!/usr/bin/env python3
"""Turn a Unity web build into a site for GitHub Pages.

    python tools/publish.py path/to/Builds/Web site

The build may be uncompressed or gzipped (with or without Unity's decompression fallback).
The large files are gzipped, cut into parts and joined again by tools/parts.js in the browser.
"""
import argparse
import gzip
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

PART = 20 * 1024 * 1024
SITE_LIMIT = 1_000_000_000      # GitHub Pages: at most 1 GB
FILE_LIMIT = 100 * 1024 * 1024  # GitHub: at most 100 MiB
TRAFFIC = 100_000_000_000       # GitHub Pages: about 100 GB a month
KINDS = {
    "dataUrl": (".data", "application/octet-stream"),
    "frameworkUrl": (".framework.js", "application/javascript"),
    "codeUrl": (".wasm", "application/wasm"),
}


def find(build, ending):
    found = [p for p in build.iterdir() if p.name.removesuffix(".unityweb").removesuffix(".gz").endswith(ending)]
    if len(found) != 1:
        sys.exit(f"Expected one *{ending} file in {build}, found {len(found)}")
    return found[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=Path)
    parser.add_argument("site", type=Path, help="a folder that does not exist yet")
    args = parser.parse_args()

    source = args.build / "Build"
    packed = {key: find(source, ending) for key, (ending, _) in KINDS.items()}
    loader = find(source, ".loader.js")

    skip = set(packed.values())
    shutil.copytree(args.build, args.site, ignore=lambda folder, names: [n for n in names if Path(folder) / n in skip])
    target = args.site / "Build"

    files = {}
    for key, path in packed.items():
        data = path.read_bytes()
        if data[:2] != b"\x1f\x8b":
            if path.suffix in (".unityweb", ".br"):
                sys.exit(f"{path.name} is not gzip: build with Gzip or without compression")
            data = gzip.compress(data, 9, mtime=0)
        parts = []
        for start in range(0, len(data), PART):
            piece = data[start:start + PART]
            name = hashlib.sha256(piece).hexdigest()[:16] + ".part"
            (target / name).write_bytes(piece)
            parts.append({"name": name, "size": len(piece)})
        files[key] = {"type": KINDS[key][1], "parts": parts}

    joiner = (Path(__file__).parent / "parts.js").read_text(encoding="utf-8")
    text = loader.read_text(encoding="utf-8")
    (target / loader.name).write_text(text + "\n" + joiner.replace("__FILES__", json.dumps(files)),
                                      encoding="utf-8", newline="\n")
    shutil.copytree(Path(__file__).parent.parent / "pages", args.site, dirs_exist_ok=True)
    icons = (Path(__file__).parent / "icons.html").read_text(encoding="utf-8")
    # The card that messengers show for a link. They keep it for long, so a new picture gets a new address.
    version = hashlib.sha256((args.site / "card.jpg").read_bytes()).hexdigest()[:8]
    preview = (Path(__file__).parent / "preview.html").read_text(encoding="utf-8").replace("card.jpg", f"card.jpg?{version}")
    for name in ("index.html", "photos.html"):
        page = args.site / name
        text = re.sub(r"[ \t]*<link[^>]*rel=[\"'](?:shortcut )?icon[\"'][^>]*>\n?", "", page.read_text(encoding="utf-8"))
        page.write_text(text.replace("</head>", icons + preview + "</head>", 1), encoding="utf-8", newline="\n")

    # The browser keeps files for ten minutes: with their content in the address, a new page never meets an old loader.
    page = args.site / "index.html"
    text = page.read_text(encoding="utf-8")
    for name in (f"Build/{loader.name}", "texts.json"):
        if (args.site / name).exists():
            version = hashlib.sha256((args.site / name).read_bytes()).hexdigest()[:8]
            text = text.replace(f'"{name}"', f'"{name}?{version}"')
    page.write_text(text, encoding="utf-8", newline="\n")
    (args.site / ".nojekyll").touch()

    sizes = {p: p.stat().st_size for p in args.site.rglob("*") if p.is_file()}
    total = sum(sizes.values())
    for path, size in sizes.items():
        if size > FILE_LIMIT:
            sys.exit(f"{path} is over GitHub's 100 MiB limit")
    if total > SITE_LIMIT:
        sys.exit(f"The site is {total / 1e6:.0f} MB, over the 1 GB limit of GitHub Pages")
    print(f"{total / 1e6:.1f} MB in {len(sizes)} files; about {TRAFFIC // total} first visits a month fit into 100 GB of traffic")


if __name__ == "__main__":
    main()
