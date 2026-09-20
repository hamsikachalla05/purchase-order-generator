import threading
import webbrowser

import uvicorn


def open_browser():
    webbrowser.open("http://127.0.0.1:8000")


if __name__ == "__main__":
    threading.Timer(0.9, open_browser).start()
    uvicorn.run("main_api:app", host="127.0.0.1", port=8000, reload=False)
