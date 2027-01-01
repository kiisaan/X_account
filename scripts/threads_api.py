"""Threads公式APIの最小クライアント（標準ライブラリのみ）。"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://graph.threads.com/v1.0"


class ThreadsError(Exception):
    pass


class Threads:
    def __init__(self, token, sleep=time.sleep):
        self.token = token
        self.sleep = sleep

    def _call(self, method, path, **params):
        # トークンをURLやエラー文に残さないよう、ヘッダーで渡す
        data = urllib.parse.urlencode(params)
        url = f"{BASE}/{path}" + (f"?{data}" if method == "GET" and data else "")
        req = urllib.request.Request(url, data=data.encode() if method == "POST" else None,
                                     method=method,
                                     headers={"Authorization": f"Bearer {self.token}"})
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.load(res)
        except urllib.error.HTTPError as e:
            try:
                err = json.load(e).get("error", {})
                detail = f"code={err.get('code')} {err.get('message')}"
            except (ValueError, AttributeError):
                detail = "詳細不明"
            raise ThreadsError(f"HTTP {e.code}: {detail}") from None
        except (OSError, ValueError) as e:
            raise ThreadsError(f"通信エラー: {type(e).__name__}") from None

    def create(self, text, reply_to=None):
        params = {"media_type": "TEXT", "text": text}
        if reply_to:
            params["reply_to_id"] = reply_to
        return self._call("POST", "me/threads", **params)["id"]

    def publish(self, creation_id):
        """準備完了を待って公開する。公開済みなら同じ投稿IDが返るため、再実行しても重複しない。"""
        for wait in (30, 30, 60, 60):
            self.sleep(wait)
            state = self._call("GET", creation_id, fields="status,error_message")
            if state.get("status") in ("FINISHED", "PUBLISHED"):
                return self._call("POST", "me/threads_publish", creation_id=creation_id)["id"]
            if state.get("status") in ("ERROR", "EXPIRED"):
                raise ContainerDead(f"{state['status']}: {state.get('error_message')}")
        raise ThreadsError("投稿の準備が終わらない")

    def recent(self):
        return self._call("GET", "me/threads", fields="id,text", limit=25)["data"]


class ContainerDead(ThreadsError):
    """作り直しが必要な下書き。"""
