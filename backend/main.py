# Starts the engine and the web server.
# python3 backend/main.py [--port 8080] [--demo fan_blade_anomaly]

import argparse
import signal
import socket

from engine import TEMPLATE, Engine
from server import make_server


def main():
    parser = argparse.ArgumentParser(description="GP Edge AI demo platform")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--demo", default=TEMPLATE)
    args = parser.parse_args()

    engine = Engine(start_demo=args.demo)
    server = make_server(engine, args.host, args.port)

    # systemctl stop sends SIGTERM, handle it like Ctrl+C
    def on_sigterm(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, on_sigterm)

    engine.start()
    print(f"GP Edge AI running. Open http://{_local_ip()}:{args.port} in a browser.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        print("Stopping...")
        engine.stop()
        server.server_close()


def _local_ip():
    # trick to get our IP: "connecting" a UDP socket doesn't send anything
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    main()
