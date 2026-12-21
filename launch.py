"""Windows 双击 start.cmd 时使用。直接运行 app.py 也可以。"""

import json
import threading
import time
import webbrowser
from http.client import HTTPConnection


def ready():
    connection = HTTPConnection("127.0.0.1", 8765, timeout=4)
    try:
        connection.request("GET", "/api/status")
        response = connection.getresponse()
        return response.status == 200 and "embedding" in json.load(response)
    except (OSError, ValueError):
        return False
    finally:
        connection.close()


def open_when_ready():
    for _ in range(90):
        if ready():
            webbrowser.open("http://127.0.0.1:8765/")
            return
        time.sleep(1)


if __name__ == "__main__":
    print("正在启动知页。浏览器打开后，请保留此窗口。")
    if ready():
        webbrowser.open("http://127.0.0.1:8765/")
    else:
        import uvicorn
        from app import app

        threading.Thread(target=open_when_ready, daemon=True).start()
        uvicorn.run(app, host="127.0.0.1", port=8765, access_log=False)
