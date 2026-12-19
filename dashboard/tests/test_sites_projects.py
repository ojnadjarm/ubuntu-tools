"""The Sites screen renders when the payload lists registered projects; node over the real module, no live services."""
import json, os, subprocess, unittest

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static")
JS = """
import { pathToFileURL } from "node:url";
const { render } = await import(pathToFileURL(process.argv[1] + "/js/screens/sites.js").href);
console.log(JSON.stringify(render(null, JSON.parse(process.argv[2]))));
"""


def render(d):
    out = subprocess.run(["node", "--input-type=module", "-e", JS, os.path.abspath(STATIC), json.dumps(d)],
                         capture_output=True, text=True, timeout=30)
    if out.returncode:
        raise AssertionError(out.stderr.strip() or "node failed")
    return json.loads(out.stdout)


class SitesProjects(unittest.TestCase):
    def test_render_with_projects_lists_the_site_groups(self):
        h = render({"sites": [{"name": "s1", "what": "w", "group": "mine", "state": "up", "port": 9000}],
                    "projects": [{"name": "x", "containers": []}]})
        self.assertIn("s1", h)
        self.assertIn("sites · mine", h)


if __name__ == "__main__":
    unittest.main()
