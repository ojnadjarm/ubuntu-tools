"""T2137: inside an agent's run (agents.slice) the client never asks the broker for a grant; outside it, it does."""
import json
import os
import socket
import tempfile
import threading
import unittest

from discordbot.vault import LeaseSource, NoLease, ask

AGENT = f'0::/user.slice/user-{os.getuid()}.slice/user@{os.getuid()}.service/agents.slice/run-p1-i2.scope\n'
UNIT = f'0::/user.slice/user-{os.getuid()}.slice/user@{os.getuid()}.service/app.slice/discord-liaison-relay.service\n'
GRANT = {'op': 'grant', 'name': 'discord-bot-token', 'ticket': 'discord-bot', 'agent': 'discord-bot', 'ttl': 60}


class SelfGrant(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.sock = os.path.join(self.tmp.name, 'admin.sock')
        self.srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.srv.bind(self.sock)
        self.srv.listen(1)
        self.asked = []
        threading.Thread(target=self.broker, daemon=True).start()

    def tearDown(self):
        self.srv.close()
        self.tmp.cleanup()

    def broker(self):
        try:
            c, _ = self.srv.accept()
        except OSError:
            return
        with c, c.makefile('rwb') as f:
            self.asked.append(json.loads(f.readline()))
            f.write(b'{"ok": true, "lease": "L1", "expires": 9999999999}\n')

    def cgroup(self, text):
        p = os.path.join(self.tmp.name, 'cgroup')
        with open(p, 'w') as f:
            f.write(text)
        return p

    def test_inside_an_agent_no_grant_is_asked(self):
        r = ask(self.sock, GRANT, cgroup=self.cgroup(AGENT))
        self.assertEqual(self.asked, [])
        self.assertIn('Secrets:', r['error'])

    def test_lease_source_inside_an_agent_raises_without_asking(self):
        cg = self.cgroup(AGENT)
        src = LeaseSource({'FLEET_VAULT_SOCKET': self.sock}, 'discord-bot', ask=lambda p, r: ask(p, r, cgroup=cg))
        with self.assertRaises(NoLease):
            src.lease()
        self.assertEqual(self.asked, [])

    def test_a_unit_still_asks(self):
        r = ask(self.sock, GRANT, cgroup=self.cgroup(UNIT))
        self.assertEqual(r['lease'], 'L1')
        self.assertEqual([a['op'] for a in self.asked], ['grant'])


if __name__ == '__main__':
    unittest.main()
