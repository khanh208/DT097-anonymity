"""Tải UCI Adult vào data/raw/ và kiểm tra checksum SHA-256."""
import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/2/adult.zip"
RAW = Path(__file__).parent / "data/raw"
SHA256 = {
    "adult.data": "5b00264637dbfec36bdeaab5676b0b309ff9eb788d63554ca0a249491c86603d",
    "adult.test": "a2a9044bc167a35b2361efbabec64e89d69ce82d9790d2980119aac5fd7e9c05",
}

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    if not all((RAW / f).exists() for f in SHA256):
        print(f"Downloading {URL} ...")
        with urllib.request.urlopen(URL) as r:
            zipfile.ZipFile(io.BytesIO(r.read())).extractall(RAW)
    for f, expected in SHA256.items():
        got = hashlib.sha256((RAW / f).read_bytes()).hexdigest()
        print(f"{f}: {'OK' if got == expected else 'CHECKSUM MISMATCH ' + got}")
