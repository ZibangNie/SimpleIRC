import socket
import sys
import random
import argparse
import logging

# 定义一些有趣的回应
FUN_RESPONSES = [
    "你好，我是bot！",
    "你知道吗？今天天气不错。",
    "42是宇宙的终极答案。",
    "为什么我们在这里？这是一个好问题。",
    "Leo Messi",
    "生活就像一盒巧克力，你永远不知道下一块是什么。",
    "What can I say?",
    "噔→噔↑噔↘噔→，噔噔噔噔噔噔噔→噔↑噔↘噔→"
]

# 定义bot的类
class IRCBot:
    def __init__(self, host, port, nickname, channel):
        self.host = host
        self.port = port
        self.nickname = nickname
        self.channel = channel
        self.socket = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
        self.users = set()

    def connect(self):
        try:
            self.socket.connect((self.host, self.port))
            self.socket.sendall(f"NICK {self.nickname}\r\n".encode('utf-8'))
            self.socket.sendall(f"USER {self.nickname} 0 * :{self.nickname}\r\n".encode('utf-8'))
            print(f"Connected to {self.host} as {self.nickname}")
        except socket.error as e:#socket error
            print(f"Failed to connect: {e}")
            logging.error(f"Failed to connect to {self.host} on port {self.port} as {self.nickname}: {e}")
            self.cleanup()
            sys.exit(1)
        except Exception as e:
            print(f"An error occurred: {e}")
            logging.error(f"An unexpected error: {e}")
            self.cleanup()
            sys.exit(1)

    def cleanup(self):
        self.socket.close()
        self.socket = None
        print("Socket closed and cleaned up.")

    def listen(self):
        # Decode complete lines so TCP reads may split both CRLF and UTF-8.
        with self.socket.makefile("rb") as lines:
            for raw in lines:
                if raw.endswith(b"\n"):
                    self.handle_data(raw.decode("utf-8", errors="replace"))

    def handle_data(self, data):
        for line in data.splitlines():
            prefix = ""
            if line.startswith(":"):
                prefix, separator, line = line[1:].partition(" ")
                if not separator:
                    continue
            sender = prefix.split("!", 1)[0]
            parts, separator, text = line.partition(" :")
            tokens = parts.split()
            if not tokens:
                continue
            command = tokens[0].upper()
            args = tokens[1:]
            if command == "PING" and (separator or args):
                self.send_line("PONG :" + (text if separator else args[-1]))
            elif command == "353" and args and args[-1] == self.channel:
                self.users.update(nick.lstrip("@+") for nick in text.split())
            elif command == "JOIN" and sender and (text or (args and args[0])) == self.channel:
                self.users.add(sender)
            elif command == "QUIT" or (command == "PART" and args and args[0] == self.channel):
                self.users.discard(sender)
            elif command == "NICK" and sender in self.users and (text or args):
                self.users.remove(sender)
                self.users.add(text or args[0])
            elif command == "PRIVMSG" and args and sender != self.nickname:
                target = args[0]
                if target == self.nickname:
                    target = sender
                elif target != self.channel:
                    continue
                message = text if separator else " ".join(args[1:])
                if target and message:
                    self.handle_privmsg(target, message)

    def send_line(self, line):
        self.socket.sendall((line + "\r\n").encode("utf-8"))

    def handle_privmsg(self, target, message):
        commands = {
            "!hello": "你好！欢迎来到频道。",
            "!help": "我的功能包括：!hello, !help 和 !slap [昵称]。",
        }
        if not message.startswith("!"):
            self.send_line(f"PRIVMSG {target} :{random.choice(FUN_RESPONSES)}")
            return
        command, *args = message.split(maxsplit=1)
        if command == "!slap":
            self.handle_slap(target, args[0] if args else None)
        elif command in commands:
            self.send_line(f"PRIVMSG {target} :{commands[command]}")

    def handle_slap(self, target, user=None):
        if not user or user not in self.users:
            users = [nick for nick in self.users if nick != self.nickname and nick != target]
            if users:
                victim = random.choice(users)
                self.socket.sendall(f"PRIVMSG {target} :{self.nickname} 打了 {victim}！\r\n".encode('utf-8'))
            else:
                self.socket.sendall(f"PRIVMSG {target} :{self.nickname} 看了看周围，没有人可以打。\r\n".encode('utf-8'))
        else:
            self.socket.sendall(f"PRIVMSG {target} :{self.nickname} 打了 {user} 一巴掌！\r\n".encode('utf-8'))

    def join_channel(self):
        self.socket.sendall(f"JOIN {self.channel}\r\n".encode('utf-8'))
        print(f"Joined channel {self.channel}")

    def run(self):
        self.connect()
        try:
            self.join_channel()
            self.listen()
        finally:
            self.cleanup()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="IRC Bot")
    parser.add_argument("--host", default="::1", help="Server host")
    parser.add_argument("--port", default=6667, type=int, help="Server port")
    parser.add_argument("--name", default="SuperBot", help="Nickname")
    parser.add_argument("--channel", default="#hello", help="Channel to join")
    args = parser.parse_args()

    bot = IRCBot(args.host, args.port, args.name, args.channel)
    bot.run()
