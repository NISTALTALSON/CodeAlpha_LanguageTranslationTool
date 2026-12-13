"""Language Translation Tool. Run: python app.py  (standard library only)

Uses Microsoft Translator when MS_TRANSLATOR_KEY is set, otherwise the free MyMemory API.
"""
import json
import os
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8000
MAX_CHARS = 2000
KEY = os.getenv("MS_TRANSLATOR_KEY")
REGION = os.getenv("MS_TRANSLATOR_REGION", "")
INDEX = Path(__file__).with_name("index.html")
MS_CODES = {"zh-CN": "zh-Hans"}


def fetch_json(request):
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)


def microsoft(text, source, target):
    params = {"api-version": "3.0", "to": MS_CODES.get(target, target)}
    if source != "auto":
        params["from"] = MS_CODES.get(source, source)
    headers = {"Ocp-Apim-Subscription-Key": KEY, "Content-Type": "application/json"}
    if REGION:
        headers["Ocp-Apim-Subscription-Region"] = REGION
    url = "https://api.cognitive.microsofttranslator.com/translate?" + urllib.parse.urlencode(params)
    body = json.dumps([{"Text": text}]).encode()
    data = fetch_json(urllib.request.Request(url, data=body, headers=headers))
    return data[0]["translations"][0]["text"]


def chunks(line, limit=450):
    """MyMemory accepts about 500 bytes per request, so split long lines on spaces."""
    part = ""
    for word in line.split(" "):
        candidate = f"{part} {word}" if part else word
        if len(candidate.encode()) <= limit:
            part = candidate
            continue
        if part:
            yield part
        part = ""
        for char in word:  # scripts without spaces
            if len((part + char).encode()) > limit:
                yield part
                part = ""
            part += char
    if part:
        yield part


def mymemory(text, source, target):
    pair = f"{'Autodetect' if source == 'auto' else source}|{target}"

    def one(piece):
        query = urllib.parse.urlencode({"q": piece, "langpair": pair})
        data = fetch_json("https://api.mymemory.translated.net/get?" + query)
        if str(data.get("responseStatus")) != "200":
            raise RuntimeError(data.get("responseDetails") or "Translation failed")
        return data["responseData"]["translatedText"]

    return "\n".join(" ".join(one(c) for c in chunks(line)) if line.strip() else ""
                     for line in text.split("\n"))


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind="application/json"):
        payload = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path != "/":
            return self.send(404, {"error": "Not found"})
        self.send(200, INDEX.read_bytes(), "text/html")

    def do_POST(self):
        if self.path != "/translate" or "application/json" not in self.headers.get("Content-Type", ""):
            return self.send(404, {"error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 20000:
                raise ValueError("Text is empty or too long")
            data = json.loads(self.rfile.read(length))
            text, source, target = data["text"].strip(), data["source"], data["target"]
            if not text or len(text) > MAX_CHARS:
                raise ValueError(f"Enter 1 to {MAX_CHARS} characters")
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            return self.send(400, {"error": str(error)})
        try:
            engine = microsoft if KEY else mymemory
            result = text if source == target else engine(text, source, target)
            self.send(200, {"translation": result})
        except Exception as error:
            self.send(502, {"error": f"Translation service error: {error}"})


if __name__ == "__main__":
    print(f"Open http://127.0.0.1:{PORT}  (engine: {'Microsoft' if KEY else 'MyMemory'})")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
