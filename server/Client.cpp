#include "Client.h"
#include <cerrno>
#include <sys/socket.h>

Client::Client(int socket_fd) : fd(socket_fd), registered(false), disconnecting(false) {}

void Client::sendMessage(const std::string& message) {
    if (!messages.queue(message)) disconnecting = true;
}

void Client::flushMessages() {
    const bool ok = messages.flush([this](const char* data, std::size_t size) -> ssize_t {
        for (;;) {
            const ssize_t sent = send(fd, data, size, MSG_DONTWAIT | MSG_NOSIGNAL);
            if (sent > 0) return sent;
            if (sent < 0 && errno == EINTR) continue;
            if (sent < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return 0;
            return -1;
        }
    });
    if (!ok) disconnecting = true;
}
