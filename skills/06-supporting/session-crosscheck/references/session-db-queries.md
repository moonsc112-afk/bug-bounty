# Session DB queries (state.db)

`session_search` answers "what did we say about X". For "which sessions exist and what were they about", read the DB directly; browse previews come back empty for URL-titled sessions.

## Location

Windows: `C:\Users\<user>\AppData\Local\hermes\state.db` (`%LOCALAPPDATA%\hermes`). The Hermes data dir also holds `skills/`, `cron/`, `profiles/`. Another profile keeps its own history in its own DB; prefer `session_search(profile=<name>, ...)` over opening another profile's DB.

## Schema that matters

`sessions`

- `id` text, `local-<sha>` form; session links are `@session:default/<id>`
- `title`, `title_source`
- `started_at`, `last_activity_at` (epoch seconds; convert for display)
- `message_count`, `tool_call_count`, `model`, `profile_name`, `archived`, `hidden`, `pinned`
- `cwd`, `git_repo_root` (tells you which audit workspace the session was in)

`messages`

- `id` integer, global across sessions and monotonic: higher id = newer turn
- `session_id`, `role` (`user` / `assistant` / `tool`), `content`, `timestamp`
- `tool_name`, `tool_calls`, `_compressed_summary`

## Recipes

Recent sessions with a derived topic line. Titles are unreliable, so take the first and last user message per session.

```python
import sqlite3, re
con = sqlite3.connect(r"C:\Users\<user>\AppData\Local\hermes\state.db")
cur = con.cursor()
rows = cur.execute("""
  select id, title, started_at, last_activity_at, message_count
  from sessions order by last_activity_at desc limit 30
""").fetchall()

def clean(c, n=110):
    c = c or ""
    c = re.sub(r"@url:`([^`]+)`.*", r"[link] \1", c, flags=re.S)
    c = re.sub(r"---.*", "", c, flags=re.S)
    return " ".join(c.split())[:n]

for sid, title, st, la, mc in rows:
    first = cur.execute("select content from messages where session_id=? and role='user' order by id limit 1", (sid,)).fetchone()
    last = cur.execute("select content from messages where session_id=? and role='user' order by id desc limit 1", (sid,)).fetchone()
    print(sid, mc, clean(first[0] if first else ""), "|", clean(last[0] if last else ""))
```

Whole transcript of one session, one row per message:

```python
cur.execute("select role, replace(coalesce(content,''), char(10), ' ') from messages where session_id=? order by id", (sid,))
```

Find a session by title fragment: `select id from sessions where title like '%fragment%'`.

Bound a listing to a window: `where last_activity_at > <epoch>` for the last day, or `where archived=0 and hidden=0` to drop dead rows.

## Traps

- `message_count` includes the running turn, so the current session appears with a count and the user's live prompt as its title. Exclude it by id before claiming a prior session exists.
- Subagent sessions are rows too: `title` starts with `Subagent: CONTEXT:`. Cron runs have titles like `<job name> · <Mon DD HH:MM>`. Filter both when the question is "what was I working on".
- User `content` can be mostly attached context (`--- Attached Context ---`, `@url:` blocks). Strip before quoting or the table shows raw URLs.
- Assistant rows with empty `content` are tool-call turns. Skip them when building the topic line.
- Read only. Hermes owns writes to this DB; a concurrent read while a session is running is fine.
