# SimpleIRC

A small IRC server written in C++ for Linux. Connect two clients over IPv6, join a channel, then compare a group message with a private reply. A single `select()` loop handles the listener and all connected clients.

[Build](#build) · [Two-client demo](#two-client-demo) · [Message routing](#message-routing) · [Supported commands](#supported-commands) · [Troubleshooting](#troubleshooting)

## Build

You need a C++17 compiler, POSIX sockets and IPv6. The sample client below uses only the Python 3 standard library.

> [!IMPORTANT]
> The current source has a case mismatch in [Channel.cpp](https://github.com/ZibangNie/SimpleIRC/blob/main/server/Channel.cpp#L8). Before building, change `client->sendmessage(message)` to `client->sendMessage(message)` in your working copy. The declaration in [Client.h](https://github.com/ZibangNie/SimpleIRC/blob/main/server/Client.h) uses an uppercase **M**.

From the repository root, build a fresh executable and start the server in an isolated development environment.

```sh
g++ -std=c++17 server/main.cpp server/IRCServer.cpp server/Channel.cpp server/Client.cpp -o simpleirc
./simpleirc
```

The terminal should print `IRC Server started, listening on port 6667`. Leave it open while you run the demo.

**Network scope.** The server binds to all IPv6 interfaces on TCP port 6667 and exchanges plaintext messages. Use an isolated local environment and fictional messages. The demo connects over IPv6 loopback at `::1`.

## Two-client demo

Save the block below as `demo.py` outside the source tree. Run `python3 demo.py` in another terminal on the same machine. It registers two nicknames, waits for the end of each channel member list (reply `366`), then exchanges two messages.

```python
import socket


def join(nick):
    sock = socket.create_connection(("::1", 6667), timeout=5)
    lines = sock.makefile("rb")
    sock.sendall(f"NICK {nick}\r\nUSER {nick} 0 * :{nick}\r\nJOIN #demo\r\n".encode())
    for line in lines:
        if b" 366 " in line:
            return sock, lines
    raise ConnectionError("Disconnected before joining")


alice, inbox_a = join("alice")
bob, inbox_b = join("bob")
alice.sendall(b"PRIVMSG #demo :Hello everyone\r\n")
print(next(line for line in inbox_b if b" PRIVMSG " in line).decode().strip())
bob.sendall(b"PRIVMSG alice :Hi Alice\r\n")
print(next(line for line in inbox_a if b" PRIVMSG " in line).decode().strip())
inbox_a.close()
inbox_b.close()
alice.close()
bob.close()
```

Expected output

```text
:alice PRIVMSG #demo :Hello everyone
:bob PRIVMSG alice :Hi Alice
```

Bob receives the first line as a member of `#demo`. Only Alice receives the reply. Use **Ctrl+C** in the server terminal when finished.

## Message routing

```mermaid
flowchart LR
    A["Clients"] --> S["select() loop"]
    S --> P["Parse IRC command"]
    P --> T{"PRIVMSG target"}
    T -->|"#channel"| C["Other channel members"]
    T -->|"nickname"| D["One connected client"]
```

[IRCServer.cpp](https://github.com/ZibangNie/SimpleIRC/blob/main/server/IRCServer.cpp#L476-L525) checks channel membership or looks up the destination by nickname. [Channel.cpp](https://github.com/ZibangNie/SimpleIRC/blob/main/server/Channel.cpp) tracks the members and skips the sender during message broadcast. [Client.cpp](https://github.com/ZibangNie/SimpleIRC/blob/main/server/Client.cpp) writes replies to each socket.

## Supported commands

Send uppercase commands with a carriage return and a line feed (`\r\n`) at the end of each line.

| Command | Example | Purpose |
| --- | --- | --- |
| `NICK` | `NICK alice` | Pick a unique nickname of at most nine characters. |
| `USER` | `USER alice 0 * :Alice` | Supply the username and real name to complete registration. |
| `JOIN` / `PART` | `JOIN #demo` / `PART #demo` | Enter or leave a channel. |
| `PRIVMSG` | `PRIVMSG bob :Hello Bob` | Send text to a nickname or channel. |
| `NOTICE` | `NOTICE #demo :Welcome` | Deliver a notice. |
| `PING` | `PING :hello` | Request a `PONG` reply. |
| `QUIT` | `QUIT :Goodbye` | End the session. |

## Troubleshooting

| Symptom | Check |
| --- | --- |
| The compiler cannot find `sendmessage`. | Apply the capitalization correction above before building. |
| Connecting to `127.0.0.1` fails. | Use `::1`. [The listener](https://github.com/ZibangNie/SimpleIRC/blob/main/server/IRCServer.cpp#L43-L83) enables IPv6-only mode. |
| A client receives `421`. | The server implements the commands above. Some full IRC clients negotiate extra capabilities. |
| The demo times out. | Confirm both clients use the same channel and each command ends in `\r\n`. The current receiver can discard a partial line split across reads. |

The `client/` directory is a placeholder. The [Python bots](https://github.com/ZibangNie/SimpleIRC/tree/main/bot) are experiments. The second bot's parser can miss prefixed messages from this server, so the two-client example above is the simplest way to trace delivery.
