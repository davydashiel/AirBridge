import os
import socket
import webbrowser
import uvicorn
from .server import create_app


def address():
    if os.getenv("AIRBRIDGE_IP"):
        return socket.inet_ntoa(socket.inet_aton(os.environ["AIRBRIDGE_IP"]))
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(("192.0.2.1", 80))  # route lookup, sends no packets
            return sock.getsockname()[0]
        except OSError:
            return socket.gethostbyname(socket.gethostname())


if __name__ == "__main__":
    ip = address()
    port = int(os.getenv("AIRBRIDGE_PORT", "8765"))
    app = create_app(ip, port)
    sockets = []
    for host in dict.fromkeys(["127.0.0.1", ip]):
        sock = socket.socket()
        sock.bind((host, port))
        sockets.append(sock)
    url = f"http://127.0.0.1:{port}/#host={app.state.key}"
    print("Private PC dashboard:", url)
    print("Phone address:", f"http://{ip}:{port}")
    for sock in sockets:
        sock.listen()
    webbrowser.open(url)
    uvicorn.Server(uvicorn.Config(app, proxy_headers=False, access_log=False)).run(sockets=sockets)

