"""Download helper. Files are kept in ./data."""
from pathlib import Path
import time
import urllib.request

DATA = Path(__file__).parent / "data"


def fetch(name, url):
    DATA.mkdir(exist_ok=True)
    path = DATA / name
    if not path.exists():
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (first check; Tokens4Humanity)"})
        with urllib.request.urlopen(request, timeout=600) as answer, open(path, "wb") as out:
            while block := answer.read(1 << 20):
                out.write(block)
        time.sleep(3)
    return path
