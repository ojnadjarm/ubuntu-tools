"""film refuses paint workers above the oomd budget (-j 2) before any stage runs."""
import contextlib
import io
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

from atelier import cli  # noqa: E402


class JobsCap(unittest.TestCase):
    def refused(self, argv):
        err = io.StringIO()
        with mock.patch.object(cli, "paint") as paint, contextlib.redirect_stderr(err), \
                self.assertRaises(SystemExit) as ex:
            cli.main(argv)
        paint.assert_not_called()
        return ex.exception.code, err.getvalue()

    def test_above_budget_refused_with_the_rule(self):
        for argv in (["paint", "SHOT", "-j", "3"], ["encode", "SHOT", "o.mp4", "-j", "4"], ["qa", "pair", "SHOT", "-j", "3"]):
            code, err = self.refused(argv)
            self.assertEqual(code, 2, argv)
            self.assertIn("refused", err)
            self.assertIn("at most -j 2", err)

    def test_budget_and_default_pass(self):
        self.assertEqual(cli.parser().parse_args(["paint", "SHOT"]).jobs, 2)
        with mock.patch.object(cli, "paint", return_value=0):
            self.assertEqual(cli.main(["paint", "SHOT", "-j", "2"]), 0)


if __name__ == "__main__":
    unittest.main()
