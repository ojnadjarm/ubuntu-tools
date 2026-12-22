"""The Agent call that started a sub-agent, found in the transcripts by the sub-agent's id."""
import glob
import json
import os
import time

WAIT_S, TAIL, NESTED_S = 0.5, 2 << 20, 60


def tail(path):
    """The last TAIL bytes of a transcript as lines, [] when unreadable."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            return f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []


def launched(lines, agent_id):
    """The launch result (description, prompt) that names agent_id, else None."""
    for line in reversed(lines):
        if agent_id in line and '"toolUseResult"' in line:
            try:
                r = json.loads(line)["toolUseResult"]
            except ValueError:
                continue
            if isinstance(r, dict) and r.get("agentId") == agent_id:
                return r
    return None


def pending(lines, kind):
    """The inputs of kind's Agent calls that have no result yet."""
    calls, ended = {}, set()
    for line in lines:
        if '"Agent"' not in line and '"tool_result"' not in line:
            continue
        try:
            for c in json.loads(line)["message"]["content"]:
                if c.get("type") == "tool_use" and c.get("name") == "Agent":
                    calls[c["id"]] = c.get("input") or {}
                elif c.get("type") == "tool_result":
                    ended.add(c.get("tool_use_id"))
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return [i for t, i in calls.items() if t not in ended and i.get("subagent_type", "general-purpose") == kind]


def call(hook, wait=WAIT_S):
    """What started a SubagentStart hook's agent (description, prompt), {} when unknown.

    A background launch is named by its result row, written around the time the hook starts. A foreground one has no
    result yet: it counts when it is the only open call of its type. A nested spawn is in a sub-agent's transcript.
    """
    tp, aid = str(hook.get("transcript_path") or ""), str(hook.get("agent_id") or "")
    subs = os.path.join(glob.escape(tp[:-len(".jsonl")] if tp.endswith(".jsonl") else tp), "subagents", "agent-*.jsonl")
    end = time.monotonic() + wait
    while True:
        now = time.time()
        paths = [tp] + [p for p in glob.glob(subs) if aid not in p and now - os.path.getmtime(p) < NESTED_S]
        texts = [tail(p) for p in paths]
        for lines in texts:
            found = launched(lines, aid)
            if found:
                return found
        if time.monotonic() > end:
            still_open = [c for lines in texts for c in pending(lines, str(hook.get("agent_type") or ""))]
            return still_open[0] if len(still_open) == 1 else {}
        time.sleep(0.1)
