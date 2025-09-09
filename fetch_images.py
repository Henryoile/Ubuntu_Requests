#!/usr/bin/env python3
"""
Ubuntu-Inspired Image Fetcher
Saves downloaded images to ./Fetched_Images, prevents duplicates, checks headers.
"""
import os
import sys
import hashlib
import tempfile
import shutil
from pathlib import Path
from urllib.parse import urlparse, unquote
import mimetypes
import requests

# Constants
OUT_DIR = Path("Fetched_Images")
HEADERS = {
    "User-Agent": "UbuntuImageFetcher/1.0 (+https://github.com/yourusername/Ubuntu_Requests)",
    "Accept": "image/*,application/octet-stream;q=0.8,*/*;q=0.1"
}
TIMEOUT = 10
MAX_BYTES = 10 * 1024 * 1024   # 10 MB default safety limit

def clean_filename_from_url(url):
    parsed = urlparse(url)
    name = Path(unquote(parsed.path)).name
    if not name or name.endswith('/'):
        return ""
    # strip query fragments like "image.jpg?v=1"
    if "?" in name:
        name = name.split("?", 1)[0]
    return name

def ext_from_content_type(content_type):
    if not content_type:
        return None
    c = content_type.split(";", 1)[0].strip().lower()
    ext = mimetypes.guess_extension(c)
    # common fixups
    if ext == ".jpe":
        ext = ".jpg"
    return ext

def sha256_of_file(path, chunk_size=8192):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()

def existing_hashes(directory):
    hashes = {}
    for p in directory.iterdir():
        if p.is_file():
            try:
                hashes[sha256_of_file(p)] = p
            except Exception:
                continue
    return hashes

def unique_filename(target_dir: Path, candidate_name: str):
    base = Path(candidate_name).stem
    ext = Path(candidate_name).suffix
    if not ext:
        ext = ""
    candidate = (base + ext)
    i = 1
    while (target_dir / candidate).exists():
        candidate = f"{base}-{i}{ext}"
        i += 1
    return candidate

def download_image(url, out_dir: Path, max_bytes=MAX_BYTES):
    out_dir.mkdir(parents=True, exist_ok=True)
    # First try a HEAD request to inspect headers (some servers block HEAD)
    try:
        head = requests.head(url, allow_redirects=True, timeout=TIMEOUT, headers=HEADERS)
        head.raise_for_status()
        content_type = head.headers.get("Content-Type", "")
        content_length = head.headers.get("Content-Length")
    except requests.RequestException:
        head = None
        content_type = ""
        content_length = None

    # Quick checks
    if content_type and not content_type.lower().startswith("image/"):
        print(f"✗ Skipping: URL does not look like an image (Content-Type: {content_type}) — {url}")
        return

    if content_length:
        try:
            if int(content_length) > max_bytes:
                print(f"✗ Skipping: Content-Length {content_length} exceeds limit ({max_bytes} bytes) — {url}")
                return
        except ValueError:
            pass  # ignore invalid header value

    # Perform streaming GET
    try:
        with requests.get(url, stream=True, timeout=TIMEOUT, headers=HEADERS) as r:
            r.raise_for_status()
            ct = r.headers.get("Content-Type", content_type)
            cl = r.headers.get("Content-Length", content_length)
            # Re-check content-type if server didn't provide in HEAD
            if ct and not ct.lower().startswith("image/"):
                print(f"✗ Skipping: Response Content-Type not image ({ct}) — {url}")
                return

            # Decide extension and filename
            filename = clean_filename_from_url(url)
            ext = Path(filename).suffix if filename else ""
            if not ext:  # try to infer from content-type
                infer = ext_from_content_type(ct)
                if infer:
                    ext = infer
                else:
                    ext = ".jpg"

            if not filename:
                filename = "downloaded_image" + ext
            elif not Path(filename).suffix:
                filename = filename + ext

            # Download to temp file, compute hash on the fly, and limit size
            with tempfile.NamedTemporaryFile(delete=False) as tmpf:
                tmp_path = Path(tmpf.name)
                sha = hashlib.sha256()
                total = 0
                for chunk in r.iter_content(chunk_size=8192):
                    if not chunk:
                        continue
                    tmpf.write(chunk)
                    sha.update(chunk)
                    total += len(chunk)
                    if total > max_bytes:
                        tmpf.close()
                        tmp_path.unlink(missing_ok=True)
                        print(f"✗ Aborted: Download exceeded max size ({max_bytes} bytes) — {url}")
                        return
                tmpf.flush()

            file_hash = sha.hexdigest()

            # Check for duplicates
            hashes = existing_hashes(out_dir)
            if file_hash in hashes:
                tmp_path.unlink(missing_ok=True)
                existing_file = hashes[file_hash]
                print(f"✓ Duplicate detected — file already exists as {existing_file.name}")
                return

            # Make filename unique on disk
            final_name = unique_filename(out_dir, filename)
            final_path = out_dir / final_name
            shutil.move(str(tmp_path), final_path)

            print(f"✓ Successfully fetched: {final_name}")
            print(f"✓ Image saved to {final_path}")
            return

    except requests.exceptions.Timeout:
        print(f"✗ Connection timed out: {url}")
    except requests.exceptions.HTTPError as he:
        print(f"✗ HTTP error ({he.response.status_code}): {url}")
    except requests.exceptions.RequestException as e:
        print(f"✗ Connection error: {e} — {url}")
    except Exception as e:
        print(f"✗ An error occurred: {e} — {url}")

def main():
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web\n")

    raw = input("Please enter the image URL(s). For multiple URLs separate by commas: ").strip()
    if not raw:
        print("No URL entered. Exiting.")
        return

    urls = [u.strip() for u in raw.split(",") if u.strip()]
    if not urls:
        print("No valid URLs found. Exiting.")
        return

    for url in urls:
        download_image(url, OUT_DIR)

    print("\nConnection strengthened. Community enriched.")

if __name__ == "__main__":
    main()
