#include "../server/MessageBuffer.h"
#include <cassert>
#include <string>
#include <vector>

int main() {
    const std::string wire = "NICK alice\r\nPRIVMSG #demo :hello world\r\n";
    const std::vector<std::string> expected{"NICK alice", "PRIVMSG #demo :hello world"};
    for (std::size_t split = 0; split <= wire.size(); ++split) {
        MessageBuffer messages;
        std::vector<std::string> lines;
        const auto save = [&](const std::string& line) { lines.push_back(line); };
        assert(messages.receive(wire.substr(0, split), save));
        assert(messages.receive(wire.substr(split), save));
        assert(lines == expected);
    }

    MessageBuffer a, b;
    std::string first, second;
    auto saveFirst = [&](const std::string& line) { first = line; };
    assert(a.receive("PING :one\r", saveFirst));
    assert(b.receive("PING :two\r\n", [&](const std::string& line) { second = line; }));
    assert(first.empty() && second == "PING :two");
    assert(a.receive("\n", saveFirst) && first == "PING :one");
    assert(a.receive(std::string(510, 'x') + "\r\n", saveFirst));
    assert(!b.receive(std::string(511, 'x') + "\r\n", saveFirst));

    assert(a.queue("Hello") && a.queue(", world!"));
    std::string sent;
    assert(a.flush([&](const char* p, std::size_t) {
        if (!sent.empty()) return 0;
        sent.append(p, 3);
        return 3;
    }));
    assert(sent == "Hel" && a.hasOutput());
    assert(a.flush([&](const char* p, std::size_t n) {
        sent.append(p, n);
        return static_cast<int>(n);
    }));
    assert(sent == "Hello, world!" && !a.hasOutput());
    assert(!a.queue(std::string(MessageBuffer::maxQueued + 1, 'x')));
    assert(a.queue("error"));
    assert(!a.flush([](const char*, std::size_t) { return -1; }));
}
