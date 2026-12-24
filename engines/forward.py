"""forward.py LISTEN_IP:PORT TARGET_PORT
Lets a harness inside WSL2 reach an engine that only answers on 127.0.0.1 (Sneo refuses any other Host header).
Bind it to the WSL gateway address, not to 0.0.0.0, so the rest of the network can't reach it."""
import re, socket, sys, threading

LISTEN, TARGET = sys.argv[1], int(sys.argv[2])
IP, PORT = LISTEN.rsplit(":", 1)
assert IP not in ("0.0.0.0", "::", ""), "pick one address"


def pipe(a, b):
    try:
        while data := a.recv(65536): b.sendall(data)
    except OSError: pass


def serve(client):
    with client:
        head = b""
        while b"\r\n\r\n" not in head:
            data = client.recv(65536)
            if not data: return
            head += data
        head, body = head.split(b"\r\n\r\n", 1)
        lines = [l for l in head.split(b"\r\n") if not re.match(rb"(?i)(host|connection|origin):", l)]
        lines += [b"Host: 127.0.0.1:%d" % TARGET, b"Connection: close"]
        with socket.create_connection(("127.0.0.1", TARGET)) as up:
            up.settimeout(None)
            up.sendall(b"\r\n".join(lines) + b"\r\n\r\n" + body)

            def upload():
                pipe(client, up)   # rest of the body; returns early if the harness hangs up
                try: up.shutdown(socket.SHUT_RDWR)
                except OSError: pass
            threading.Thread(target=upload, daemon=True).start()
            pipe(up, client)
            try: client.shutdown(socket.SHUT_RDWR)
            except OSError: pass


def guarded(client):
    try: serve(client)
    except OSError as e: print("connection failed:", e, flush=True)


if __name__ == "__main__":
    s = socket.create_server((IP, int(PORT)))
    print(f"{LISTEN} -> 127.0.0.1:{TARGET}", flush=True)
    while True: threading.Thread(target=guarded, args=(s.accept()[0],), daemon=True).start()
