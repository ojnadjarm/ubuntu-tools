// What an agent can wait for, in his words, and the buttons that answer it. Home and Chat share it.
export const HEAD = { pick: "needs your pick.", yes: "needs your yes.", go: "needs your go.", ask: "needs your answer.", chat: "needs your answer.", todo: "needs your hands.", failed: "hit a problem.", push: "needs your eyes." };
export const COUNT = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"];
export const BUTTONS = {
  yes: [["Yes", { act: "say", text: "Yes" }], ["No", { act: "say", text: "No" }]],
  go: [["Go", { act: "say", text: "go" }], ["Drop it", { act: "say", text: "drop" }]],
  ask: [["Answer", "write"]], chat: [["Answer", "write"]],
  todo: [["Done", { act: "seen" }]],
  failed: [["Fix it", { act: "fix" }], ["Got it", { act: "seen" }]],
  push: [["Got it", { act: "seen" }], ["Fix it", { act: "fix" }]],
};

/** Sends his answer to need `id`; resolves to the new /api/home, rejects with the reason in words. */
export async function answer(id, what) {
  let r, j;
  try {
    r = await fetch("/api/home/answer", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id, ...what }) });
    j = await r.json();
  } catch { throw new Error("The dashboard does not answer. Try again."); }
  if (!r.ok) throw new Error(j.error || "The dashboard does not answer. Try again.");
  return j;
}
