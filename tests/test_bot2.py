import io
import unittest
from unittest.mock import patch

from bot.bot2 import IRCBot


class BotTests(unittest.TestCase):
    def setUp(self):
        with patch("bot.bot2.socket.socket") as factory:
            self.bot = IRCBot("::1", 6667, "SuperBot", "#demo")
            self.sock = factory.return_value

    def test_channel_and_private_replies(self):
        self.bot.handle_data(":alice PRIVMSG #demo :!hello\r\n"
                             ":bob!u@host PRIVMSG SuperBot :!help\r\n")
        replies = [call.args[0].decode() for call in self.sock.sendall.call_args_list]
        self.assertEqual(len(replies), 2)
        self.assertEqual(replies[0], "PRIVMSG #demo :你好！欢迎来到频道。\r\n")
        self.assertTrue(replies[1].startswith("PRIVMSG bob :"))
        self.assertIn("!slap", replies[1])

    def test_no_prefix_and_ping(self):
        self.bot.handle_data("PING :two words\r\nPRIVMSG #demo :!hello\r\n")
        self.assertEqual(self.sock.sendall.call_args_list[0].args[0], b"PONG :two words\r\n")
        self.assertEqual(self.sock.sendall.call_count, 2)

    def test_no_reply_to_unrelated_messages(self):
        self.bot.handle_data(":alice PRIVMSG bob :!hello\r\n"
                             ":SuperBot PRIVMSG #demo :!hello\r\n"
                             ":alice PRIVMSG #demo :!unknown\r\n"
                             "PRIVMSG\r\nPING\r\n:broken\r\n")
        self.sock.sendall.assert_not_called()

    def test_slap_uses_membership(self):
        self.bot.handle_data(":miniircd 353 SuperBot = #demo :@alice SuperBot\r\n"
                             ":bob JOIN :#demo\r\n:alice PRIVMSG #demo :!slap bob\r\n")
        self.sock.sendall.assert_called_once()
        self.assertIn("bob", self.sock.sendall.call_args.args[0].decode())
        self.bot.handle_data(":bob PART #demo")
        self.assertNotIn("bob", self.bot.users)

    def test_eof_discards_unfinished_line(self):
        self.sock.makefile.return_value = io.BytesIO(
            b":alice PRIVMSG #demo :!hello\r\n:alice PRIVMSG #demo :!help")
        self.bot.listen()
        self.sock.sendall.assert_called_once()


if __name__ == "__main__":
    unittest.main()
