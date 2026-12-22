// Style: reads the colours out of shell.css, so the guide cannot say anything the pages do not do.
import { $, el } from "./kit.js";
import { copyText } from "/static/js/ui/copy.js";

const USE = { "--in": "Headings, what you read first", "--text": "Text", "--dim": "Links and names at rest", "--low": "What can wait", "--cy": "Alive, or needs you", "--ink": "Text on cyan", "--bg": "The ground" };
const root = /:root\{([^}]*)\}/.exec(await (await fetch("/static/new/shell.css")).text())[1];
const colours = root.split(";").map((t) => t.split(/:(.*)/s)).filter(([, v]) => v?.startsWith("#"));

async function copy(text, label) {
  const was = label.textContent;
  await copyText(text);
  label.textContent = "Copied";
  setTimeout(() => (label.textContent = was), 1400);
}
for (const [name, value] of colours) {
  const plate = el("i"), said = el("b", { textContent: name });
  plate.style.background = value;
  $("colours").append(el("button", { onclick: () => copy(value, said) }, plate, said, el("span", { textContent: value }), el("span", { textContent: USE[name] || "" })));
}
$("copy").onclick = (e) => copy(`:root {\n${colours.map(([n, v]) => `  ${n}: ${v};`).join("\n")}\n}\n`, e.target);
