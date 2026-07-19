import socket
import threading
import sys

HOST = "127.0.0.1"
PORT = 5000


def receive(sock):
    try:
        file = sock.makefile("r", encoding="utf-8")

        while True:
            line = file.readline()
            if not line:
                print("Disconnected from server.")
                break
            print(line.rstrip())
    except:
        pass
    finally:
        try:
            sock.close()
        except:
            pass
        sys.exit(0)


def main():
    host = input(f"Server [{HOST}]: ").strip() or HOST
    nickname = input("Nickname: ").strip()

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((host, PORT))

    sock.sendall(f"NICK {nickname}\n".encode())

    threading.Thread(
        target=receive,
        args=(sock,),
        daemon=True
    ).start()

    try:
        while True:
            msg = input()

            sock.sendall((msg + "\n").encode())

            if msg == "/quit":
                break

    except (KeyboardInterrupt, EOFError):
        try:
            sock.sendall(b"/quit\n")
        except:
            pass

    finally:
        try:
            sock.close()
        except:
            pass


if __name__ == "__main__":
    main()