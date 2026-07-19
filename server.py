import socket
import threading
import queue
from datetime import datetime

HOST = "0.0.0.0"
PORT = 5000

clients = {}
clients_lock = threading.Lock()


class Client:
    def __init__(self, sock, addr):
        self.sock = sock
        self.addr = addr
        self.nickname = None
        self.queue = queue.Queue()
        self.alive = True


def timestamp():
    return datetime.now().strftime("%H:%M:%S")


def send_line(client, text):
    if client.alive:
        client.queue.put(text)


def broadcast(message, exclude=None):
    line = f"[{timestamp()}] {message}"
    with clients_lock:
        recipients = list(clients.values())
    for client in recipients:
        if client is not exclude:
            send_line(client, line)


def private_message(sender, target_name, message):
    with clients_lock:
        target = clients.get(target_name)

    if not target:
        send_line(sender, f"User '{target_name}' not found.")
        return

    send_line(target, f"[{timestamp()}] [PM] {sender.nickname}: {message}")
    if target != sender:
        send_line(sender, f"[{timestamp()}] [PM -> {target.nickname}] {message}")


def remove_client(client):
    if not client.alive:
        return

    client.alive = False

    with clients_lock:
        if client.nickname and clients.get(client.nickname) is client:
            del clients[client.nickname]

    try:
        client.sock.shutdown(socket.SHUT_RDWR)
    except:
        pass

    try:
        client.sock.close()
    except:
        pass

    if client.nickname:
        broadcast(f"*** {client.nickname} left the chat ***")


def sender_thread(client):
    while client.alive:
        try:
            msg = client.queue.get()
            client.sock.sendall((msg + "\n").encode())
        except:
            break
    remove_client(client)


def handle_command(client, line):
    if line == "/help":
        send_line(client,
                  "Commands: /list /nick NEWNAME /quit /help")
        return

    if line == "/list":
        with clients_lock:
            names = sorted(clients.keys())
        send_line(client, "Users: " + ", ".join(names))
        return

    if line.startswith("/nick "):
        new_name = line[6:].strip()

        if not new_name:
            send_line(client, "Usage: /nick NEWNAME")
            return

        with clients_lock:
            if new_name in clients:
                send_line(client, "Nickname already in use.")
                return

            old = client.nickname
            del clients[old]
            clients[new_name] = client
            client.nickname = new_name

        broadcast(f"*** {old} is now known as {new_name} ***")
        return

    if line == "/quit":
        send_line(client, "Goodbye.")
        remove_client(client)
        return

    send_line(client, "Unknown command. Type /help.")


def receiver_thread(client):
    try:
        file = client.sock.makefile("r", encoding="utf-8")

        first = file.readline()
        if not first:
            return

        first = first.strip()

        if not first.startswith("NICK "):
            send_line(client, "First message must be: NICK yourname")
            return

        nickname = first[5:].strip()

        if not nickname:
            send_line(client, "Invalid nickname.")
            return

        with clients_lock:
            if nickname in clients:
                send_line(client, "Nickname already in use.")
                return
            client.nickname = nickname
            clients[nickname] = client

        send_line(client, "Welcome! Type /help for commands.")
        broadcast(f"*** {nickname} joined the chat ***", exclude=client)

        while client.alive:
            line = file.readline()
            if not line:
                break

            line = line.rstrip("\n")

            if not line:
                continue

            if line.startswith("/"):
                handle_command(client, line)
                continue

            if line.startswith("@"):
                parts = line[1:].split(" ", 1)
                if len(parts) != 2:
                    send_line(client,
                              "Private message format: @username message")
                    continue
                private_message(client, parts[0], parts[1])
                continue

            broadcast(f"{client.nickname}: {line}")

    except:
        pass
    finally:
        remove_client(client)


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()

    print(f"Server listening on port {PORT}")

    while True:
        try:
            sock, addr = server.accept()
            client = Client(sock, addr)

            threading.Thread(
                target=sender_thread,
                args=(client,),
                daemon=True
            ).start()

            threading.Thread(
                target=receiver_thread,
                args=(client,),
                daemon=True
            ).start()

        except KeyboardInterrupt:
            break
        except:
            continue

    server.close()


if __name__ == "__main__":
    main()