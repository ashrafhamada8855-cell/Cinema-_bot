import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
TARGET_URL = os.environ.get("CHECK_URL", "https://api.github.com")
STATE_FILE = "last_status.json"


def send_telegram(text: str) -> None:
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": text}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
        resp.read()


def check_url(url: str) -> tuple[bool, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "GitHub-Action-Monitor/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            code = resp.status
            ok = 200 <= code < 400
            return ok, f"HTTP {code}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, f"Error: {e}"


def load_previous_state() -> dict:
    if not os.path.exists(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state: dict) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def main() -> None:
    ok, status = check_url(TARGET_URL)
    prev = load_previous_state()
    prev_ok = prev.get("ok")

    current_state = {"url": TARGET_URL, "ok": ok, "status": status}
    save_state(current_state)

    # إرسال رسالة فقط عند أول تشغيل، أو عند تغير الحالة (من شغال إلى متعطل والعكس)
    if prev_ok is None:
        icon = "✅" if ok else "🚨"
        send_telegram(f"{icon} بدء مراقبة: {TARGET_URL}\nالحالة الحالية: {status}")
    elif prev_ok != ok:
        if ok:
            send_telegram(f"✅ عاد للعمل: {TARGET_URL}\nالحالة: {status}")
        else:
            send_telegram(f"🚨 تنبيه! توقف أو فشل الفحص: {TARGET_URL}\nالحالة: {status}")
    else:
        print(f"No state change: {TARGET_URL} -> {status}")

    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
  
