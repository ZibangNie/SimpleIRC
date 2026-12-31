#pragma once

#include <cstddef>
#include <string>
#include <string_view>

// One instance per connection. TCP reads and writes have no IRC line boundaries.
class MessageBuffer {
    std::string incoming;
    std::string outgoing;

public:
    static constexpr std::size_t maxLine = 512;  // includes CRLF
    static constexpr std::size_t maxQueued = 64 * 1024;

    template<class OnLine>
    bool receive(std::string_view bytes, OnLine onLine) {
        incoming.append(bytes.data(), bytes.size());
        std::size_t end;
        while ((end = incoming.find("\r\n")) != std::string::npos) {
            if (end + 2 > maxLine) return false;
            onLine(incoming.substr(0, end));
            incoming.erase(0, end + 2);
        }
        return incoming.size() < maxLine;
    }

    bool queue(const std::string& message) {
        if (message.size() > maxQueued - outgoing.size()) return false;
        outgoing += message;
        return true;
    }

    bool hasOutput() const { return !outgoing.empty(); }

    // A writer returns zero when it would block and a negative count on failure.
    template<class Writer>
    bool flush(Writer write) {
        while (hasOutput()) {
            const auto sent = write(outgoing.data(), outgoing.size());
            if (sent < 0) return false;
            if (sent == 0) break;
            outgoing.erase(0, static_cast<std::size_t>(sent));
        }
        return true;
    }
};
