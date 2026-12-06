"""Dashboard lint: no inline style or script in pages, routes only through @route, one port from dash/env.py (T2400)."""
import ast, os, re, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MACHINE_MD = os.path.join(os.path.expanduser("~"), "agents", "KB", "machine.md")
SKIP_DIRS = {"tests", "research", "node_modules", "state", "__pycache__"}
INLINE = re.compile(r"<style\b|<script\b(?![^>]*\bsrc=)[^>]*>|\sstyle=[\"']|\son[a-z]+=[\"']", re.I)
# 2026-12-07: Python files that still write the dashboard port as a literal instead of dash.env.PORT; never grows.
PORT_ALLOW = {
    "dash/services/sites.py": "SITES registry keyed by port literal",
    "dash/services/system.py": "voice_url reads SITES[19998]",
    "tools/perf.py": "standalone bench script with its own PORT",
}


def files(root, exts):
    for d, subs, names in os.walk(root):
        subs[:] = [s for s in subs if s not in SKIP_DIRS]
        for n in names:
            if n.endswith(exts):
                yield os.path.join(d, n)


def inline_offenders(root):
    """'file:line' of every inline <style>, inline <script>, style= or on*= handler in a page or a Python-built page."""
    out = []
    for f in files(root, (".html", ".py")):
        for i, line in enumerate(open(f, encoding="utf-8", errors="replace"), 1):
            if INLINE.search(line):
                out.append("%s:%d" % (os.path.relpath(f, root), i))
    return out


def if_chain_offenders(http_py):
    """Line numbers in http.py that test path against a URL literal instead of registering an @route."""
    out = []
    for n in ast.walk(ast.parse(open(http_py).read())):
        url = lambda e: isinstance(e, ast.Constant) and isinstance(e.value, str) and e.value.startswith("/")
        is_path = lambda e: isinstance(e, ast.Name) and e.id == "path"
        if isinstance(n, ast.Compare) and any(is_path(e) for e in [n.left] + n.comparators) and \
                any(url(e) or isinstance(e, (ast.Tuple, ast.List, ast.Set)) and any(url(x) for x in e.elts) for e in [n.left] + n.comparators):
            out.append(n.lineno)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("startswith", "endswith") and is_path(n.func.value) and any(url(a) for a in n.args):
            out.append(n.lineno)
    return out


def env_port(root):
    """The PORT literal assigned in dash/env.py."""
    for n in ast.parse(open(os.path.join(root, "dash", "env.py")).read()).body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "PORT" for t in n.targets):
            return n.value.value


def port_literal_offenders(root, port):
    """Python files other than dash/env.py that write the port as a number literal."""
    pat = re.compile(r"\b%d\b" % port)
    return sorted({os.path.relpath(f, root) for f in files(root, (".py",))
                   if os.path.relpath(f, root) != os.path.join("dash", "env.py") and pat.search(open(f).read())})


class DashLint(unittest.TestCase):
    def test_no_inline_style_or_script(self):
        self.assertEqual(inline_offenders(HERE), [])

    def test_routes_not_an_if_chain(self):
        self.assertEqual(if_chain_offenders(os.path.join(HERE, "dash", "http.py")), [])

    def test_port_matches_machine_md(self):
        port = env_port(HERE)
        text = open(MACHINE_MD).read()
        self.assertRegex(text, r"\| %d \| agents status page \|" % port)
        self.assertIn("8498→%d" % port, text)

    def test_port_only_from_env(self):
        found = port_literal_offenders(HERE, env_port(HERE))
        self.assertEqual([f for f in found if f not in PORT_ALLOW], [])
        self.assertEqual([f for f in PORT_ALLOW if f not in found], [], "allowlist entry fixed: remove it")


if __name__ == "__main__":
    unittest.main()
