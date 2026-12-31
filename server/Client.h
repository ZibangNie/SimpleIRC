#ifndef CLIENT_H
#define CLIENT_H

#include <string>
#include "MessageBuffer.h"

class Client {
public:
    int fd;                        // Socket file descriptor
    std::string nickname;
    std::string username;
    std::string realname;
    std::string hostname;
    bool registered;
    bool disconnecting;
    MessageBuffer messages;

    Client(int socket_fd);
    void flushMessages();
    void sendMessage(const std::string& message);
};

#endif // CLIENT_H
