# Check what the agent did in the last 7 days

`verilays lookback` reads the agent's past tool calls, finds the record each one should have written, and marks it `verified`, `mismatch`, `missing`, `changed later`, `cancelled later`, `duplicate` or `ambiguous`. It only reads. It never calls the agent's tools and needs no change to the agent's code.

## 1. Say what will happen

Before anything runs, show this line, word for word:

> Verilays checks your agent's last 7 days on this computer, read-only. The full report stays here. Nothing is sent to Verilays.

## 2. Ask where the calls and the records are

Ask both questions in one message, before looking anything up:

> 1. Where are your agent's calls logged? For example Retell, Vapi, Langfuse, an exported file, or your agent's own database or logs.
> 2. Where do its tools write? For example Postgres or Supabase, MySQL, Google Calendar, or a system you export from, like a ServiceTitan report.

If you already see a hint, such as `RETELL_API_KEY` set or a `bookings` table in the code, offer it as the likely answer, and still wait for theirs. Their first answer picks the source in step 3, and their second picks how the records are read in step 5.

## 3. Find what the agent said it did

The actions must come from a log of what the agent **said**: the tool it called, when, with which arguments, and what the tool answered. Take them from where the person said:

- **A voice or tracing platform.** Check that its variable is set, in the environment or in `.env`, without printing its value: `RETELL_API_KEY`, `VAPI_API_KEY`, or `LANGFUSE_PUBLIC_KEY` with `LANGFUSE_SECRET_KEY`. Not set: ask the person to put it in `.env`; never ask for the key in chat. Then use `--from retell`, `--from vapi` or `--from langfuse`. It pulls the last 7 days. A self-hosted or regional platform address goes in `RETELL_BASE_URL`, `VAPI_BASE_URL` or `LANGFUSE_BASE_URL` (`LANGFUSE_HOST` also works for the pull; the worker reads only `LANGFUSE_BASE_URL`).
- **An exported file** in the folder: a Retell, Vapi or Langfuse JSON export, or a CSV or Excel sheet with one row per tool call. Use `--actions <file>`.
- **The agent's own log.** Read the agent's code to find where it records its tool calls: a messages or tool-call table, or log files. Write the last 7 days of it as an actions CSV, `verilays-actions.csv`, one row per tool call:

  ```
  call_id,time,agent,tool,result,start_time,email
  c-101,2026-12-09T14:02:00Z,receptionist,create_booking,"{""booking_id"": 42}",2026-12-10T15:00:00Z,dana@example.com
  ```

  `call_id`, `time`, `agent` and `tool` are required, `result` is the tool's answer as a JSON object, and every other column is one of the tool's arguments. Read the table with a read-only query; never write to it. Then use `--actions verilays-actions.csv`.

## 4. Never check a record against itself

The records the tools wrote (the bookings table, the calendar) are what gets checked. They are never the actions. Checking a booking row against that same booking row always says `verified`, and proves nothing.

If the only trace of what the agent did is the record it wrote, stop. Say this, word for word, and run nothing:

> I can't find what your agent said, only what's in the database, so there's nothing to compare.

For example: a booking agent whose `book_visit` tool inserts into `bookings`, and which logs nothing else. There is no messages table, no tool-call table, no log file and no platform key. Every `bookings` row is the record itself, so the skill gives the message above and no report.

## 5. Show the match and wait for one yes

For each tool that changes something, find where it writes, and how a call finds its record:

- **The records as a file** (a CSV, Excel or JSON export, or a Google Calendar `.ics`): first look at the file's times. If they have no timezone, such as a ServiceTitan export's `12/8/2026 9:00 AM`, and the calls send UTC, such as `2026-12-08T15:00:00Z`, ask which timezone the records are in, and add `--timezone <zone>` to every run from here on, such as `--timezone America/Chicago`. Without it, the times don't match, the draft leaves them out, and the check marks every booking a mismatch. Then run the command from step 6 with `--records <file>` and without `--setup`. It prints the tools found and a draft setup. Check the draft against the file's columns, and add what it missed, such as a `last_changed` column.
- **The records read live:** read the agent's code for the table and the id, and write the setup yourself. The connection comes from `VERILAYS_POSTGRES` or `VERILAYS_MYSQL`, or from the agent's own variable with `url_env:`. If the variable isn't set, ask the person to put it in `.env`; never ask for the URL in chat.

  ```yaml
  tools:
    create_booking:
      system: postgres
      table: bookings
      url_env: DATABASE_URL
      lookup_field: {id: booking_id}
      fields_to_compare: [start_time, email]
      last_changed: updated_at
  ```

Tell the person the match in plain words, one line per tool. For example: "`create_booking`: the `booking_id` it answered is the row's `id` in `bookings`; compare `start_time` and `email`. `check_availability` only reads, so it isn't checked." Wait for their yes, fix anything they correct, then save it as `verilays-setup.yaml`.

## 6. Run it and open the report

```
uvx verilays lookback --actions verilays-actions.csv --setup verilays-setup.yaml
```

Use `--from …` in place of `--actions`, and add `--records <file>` if the records are a file. Without `uv`, use `pipx run verilays lookback …`.

It prints counts and one line per catch, with no values:

```
9 tool calls in 8 calls checked: 4 verified, 1 mismatch, 1 missing, 1 duplicate, 2 ambiguous.
create_booking · 7 Dec 16:20 · mismatch · start differed
create_booking · 8 Dec 09:05 · missing · not found
create_booking · 8 Dec 11:45 · duplicate · same record as an earlier call
Full report, with values: /…/verilays-report-2026-12-14.html
```

Show the person that output, then open the report file from the last line in their browser: `open <file>` on macOS, `xdg-open <file>` on Linux, `start "" <file>` on Windows. The command already wrote the file, so don't write another one. **Never read the report file into the chat.** It holds names, emails and times.

A line starting `warning: <tool> not checked` names a tool with a bad setting. The rest were still checked. Fix that tool's setup and run again.

To check every action from now on, not only the last 7 days, offer to set up the decorator and worker: that is the setup job in `SKILL.md`.
