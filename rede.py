"""Requisições: uma por vez, com nova tentativa em falha passageira."""
import json, time, urllib.error, urllib.request

from config import UA

def get(url, headers=None, corpo=None):
    h = {"User-Agent": UA, "Accept": "application/json", **(headers or {})}
    for tentativa in range(3):
        try:
            req = urllib.request.Request(url, data=corpo, headers=h)
            with urllib.request.urlopen(req, timeout=25) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500: raise
            if tentativa == 2: raise
            espera = e.headers.get("Retry-After", "")
            time.sleep(min(int(espera), 120) if espera.isdigit() else 5 * 2 ** tentativa)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if tentativa == 2 or (corpo and not isinstance(e, urllib.error.URLError)): raise   # o card pode já ter sido criado
            time.sleep(5 * 2 ** tentativa)
