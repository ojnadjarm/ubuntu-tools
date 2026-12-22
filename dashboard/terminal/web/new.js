/* Look and letter size of the shell in the new dashboard; the size stays in this browser. */
const frame = document.getElementById("tty"), KEY = "terminal-size";
const THEME = {
  background: "#080c10", foreground: "#cad3dc", cursor: "#19cfe0", cursorAccent: "#02181c", selectionBackground: "rgba(150,190,230,.28)",
  black: "#1b232b", red: "#e58a8a", green: "#8fc7a4", yellow: "#d9c48c", blue: "#7fb0e6", magenta: "#b7a0e0", cyan: "#4fd0de", white: "#cad3dc",
  brightBlack: "#66727e", brightRed: "#f2a7a7", brightGreen: "#abdcbd", brightYellow: "#ebdaa9", brightBlue: "#a3c8f2", brightMagenta: "#cdbbef", brightCyan: "#86e4ee", brightWhite: "#eef3f8",
};
const small = matchMedia("(max-width: 820px)");
let size = +localStorage.getItem(KEY) || (small.matches ? 13 : 16);

function dress() {
  const w = frame.contentWindow, t = w && w.term;
  if (!t || !t.element) return setTimeout(dress, 60);
  const css = w.document.createElement("style");
  css.textContent = "html,body,#terminal-container{background:#080c10!important}#terminal-container .terminal{padding:" + (small.matches ? "8px 10px" : "18px 22px") + "!important}.xterm-viewport{scrollbar-width:thin;scrollbar-color:#2b343d transparent}";
  w.document.head.append(css);
  t.options.theme = THEME;
  set(0);
}
function set(step) {
  const t = frame.contentWindow.term;
  size = Math.max(9, Math.min(26, size + step));
  if (step) localStorage.setItem(KEY, size);
  t.options.fontSize = size;
  if (t.fit) t.fit();
}
document.querySelector(".size").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { set(+b.dataset.size); frame.contentWindow.term.focus(); } });
frame.addEventListener("load", dress);
if (frame.contentWindow && frame.contentWindow.term) dress();
