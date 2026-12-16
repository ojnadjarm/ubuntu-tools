"""Sites login mini link: user and password from a fixture config at request time, only for sites in LOGINS."""
import json, os, tempfile, unittest
from unittest import mock

from dash.services import sites as S


class Handler:
    """Captures what a route sends."""
    def __init__(self, path):
        self.path = path

    def send(self, code, body, ctype, cache="no-cache"):
        self.code, self.body, self.cache = code, json.loads(body), cache


class SiteLogin(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = os.path.join(self.tmp.name, "config.env")
        with open(self.cfg, "w") as f:
            f.write('# fixture\nMOODLE_ADMIN_PASSWORD="Fixture.1"\nOTHER=x\n')
        self.env = mock.patch.dict(os.environ, {"HARNESS_CONFIG": self.cfg})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def get(self, port):
        h = Handler("/api/sites/login?port=%s" % port)
        S.login_route(h, "/api/sites/login")
        return h

    def test_moodle_52_53_and_sandbox_answer_user_and_password_never_cached(self):
        for port in (8052, 8053, 8054):
            h = self.get(port)
            self.assertEqual((h.code, h.body, h.cache), (200, {"user": "admin", "password": "Fixture.1"}, "no-store"))

    def test_protected_45_and_unknown_ports_have_no_login(self):
        for port in (8045, 8072, "x"):
            self.assertEqual(self.get(port).code, 404)

    def test_value_is_read_at_request_time(self):
        with open(self.cfg, "w") as f:
            f.write("MOODLE_ADMIN_PASSWORD=Changed.2\n")
        self.assertEqual(self.get(8052).body["password"], "Changed.2")

    def test_missing_key_means_no_login(self):
        with open(self.cfg, "w") as f:
            f.write("OTHER=x\n")
        self.assertEqual(self.get(8052).code, 404)
        self.assertFalse(S.has_login(8052))

    def test_rows_flag_login_without_the_value(self):
        self.assertTrue(S.has_login(8052))
        self.assertFalse(S.has_login(8045))
        self.assertNotIn(8045, S.LOGINS)


if __name__ == "__main__":
    unittest.main()
