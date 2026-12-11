"""予定時刻を過ぎた未投稿の投稿を1件だけ、3枚のカルーセルとして Instagram に公開する（Instagram API with Instagram Login）。
GitHub Actions から1日3回呼ばれる。標準ライブラリだけで動く。

環境変数
  IG_ACCESS_TOKEN  : Instagram の長期アクセストークン（GitHub の Secret に入れる）
  IG_USER_ID       : 省略可。省略時は "me"
  IMAGE_BASE_URL   : 画像の公開URLの先頭。例 https://<ユーザー名>.github.io/<リポジトリ名>/img
  DRY_RUN          : "1" なら投稿せず、何を投稿するかだけ表示
  GRACE_HOURS      : 予定時刻から何時間までなら投稿するか（既定 3）。遅れすぎた投稿は飛ばす
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
JST = timezone(timedelta(hours=9))
API = "https://graph.instagram.com/" + os.environ.get("IG_API_VERSION", "v23.0")
STATE = ROOT / "state/posted.json"


def call(method, path, params):
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        url, data = f"{url}?{data.decode()}", None
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        body = body.replace(params.get("access_token", "") or "\0", "***")
        sys.exit(f"Instagram API error {e.code}: {body}")


def due_post(posts, posted, now, grace):
    for p in sorted(posts, key=lambda p: (p["date"], p["time"])):
        at = datetime.fromisoformat(f'{p["date"]}T{p["time"]}:00').replace(tzinfo=JST)
        if p["id"] in posted or at > now:
            continue
        if now - at > timedelta(hours=grace):
            print(f'skip (too late): {p["id"]} scheduled {at:%m/%d %H:%M}')
            continue
        return p
    return None


def main():
    posts = json.loads((ROOT / "content/posts.json").read_text(encoding="utf-8"))
    posted = json.loads(STATE.read_text()) if STATE.exists() else {}
    now = datetime.now(JST)
    if os.environ.get("NOW"):  # テスト用: NOW=2026-12-12T12:05
        now = datetime.fromisoformat(os.environ["NOW"]).replace(tzinfo=JST)
    p = due_post(posts, posted, now, float(os.environ.get("GRACE_HOURS", "3")))
    if not p:
        print(f"{now:%m/%d %H:%M} 投稿予定なし")
        return
    base = os.environ.get("IMAGE_BASE_URL", "").rstrip("/")
    urls = [f'{base}/{p["id"]}-{n}.jpg' for n in range(1, len(p.get("slides", [1, 2, 3])) + 1)]
    print(f'投稿: {p["id"]}（{len(urls)}枚）')
    for u in urls:
        print("  ", u)
    if os.environ.get("DRY_RUN") == "1":
        print("DRY_RUN のため投稿しません\n---\n" + p["caption"])
        return
    token = os.environ["IG_ACCESS_TOKEN"]
    user = os.environ.get("IG_USER_ID") or "me"
    if not base.startswith("https://"):
        sys.exit("IMAGE_BASE_URL が https:// で始まっていません")
    for u in urls:
        with urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=30) as r:
            if r.status != 200:
                sys.exit(f"画像が公開されていません: {u}")

    def wait_ready(cid):
        for _ in range(10):
            s = call("GET", cid, {"fields": "status_code", "access_token": token}).get("status_code")
            if s == "FINISHED":
                return
            if s in ("ERROR", "EXPIRED"):
                sys.exit(f"コンテナの準備に失敗: {s}")
            time.sleep(20)
        sys.exit("コンテナの準備が終わりませんでした")

    # 1枚ずつカルーセルの子コンテナを作る → まとめてカルーセルにする → 公開
    children = []
    for u in urls:
        cid = call("POST", f"{user}/media", {"image_url": u, "is_carousel_item": "true", "access_token": token})["id"]
        wait_ready(cid)
        children.append(cid)
    car = call("POST", f"{user}/media", {"media_type": "CAROUSEL", "children": ",".join(children),
                                         "caption": p["caption"], "access_token": token})["id"]
    wait_ready(car)
    r = call("POST", f"{user}/media_publish", {"creation_id": car, "access_token": token})
    posted[p["id"]] = {"media_id": r.get("id"), "at": now.isoformat(timespec="minutes")}
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(posted, ensure_ascii=False, indent=1))
    print("公開しました:", r.get("id"))


if __name__ == "__main__":
    main()
