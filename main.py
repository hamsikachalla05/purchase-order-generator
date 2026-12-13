import errno
import socket
import webbrowser

import uvicorn


class LocalServer(uvicorn.Server):
    async def startup(self, sockets=None):
        await super().startup(sockets=sockets)
        if self.started:
            webbrowser.open(f"http://127.0.0.1:{self.config.port}/")


if __name__ == "__main__":
    host = "127.0.0.1"
    with socket.socket() as listener:
        for port in (8000, 8001, 0):
            try:
                listener.bind((host, port))
                break
            except OSError as error:
                if port == 0 or error.errno not in (errno.EADDRINUSE, errno.EACCES):
                    raise
        config = uvicorn.Config("main_api:app", host=host, port=listener.getsockname()[1])
        LocalServer(config).run(sockets=[listener])
