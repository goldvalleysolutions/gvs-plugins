# Coordinator

Basic task and calendar coordination for a small office, on personal Claude (Free or Pro). It keeps a task list in your own notes: to-dos, who they are assigned to (including other staff), due dates, and meetings from your Google Calendar. Then you just ask.

**0.1.6. Ready to try**, and free under the [MIT License](../../LICENSE).

## What you can ask

| You type | What comes back |
| --- | --- |
| "Set me up." | Short setup: creates your notes (after you say yes), learns who you assign work to, ends with a finished first task. |
| "What's on today?" | Today's tasks (with who they are assigned to), overdue tasks, and today's meetings. |
| "What does my week look like?" / "What do I have on Tuesday?" | The rest of the week, or that day (a bare weekday means the next one), with the date it used. |
| "What got completed this week so far?" | Tasks marked done since Monday, any assignee. |
| "What did Bob accomplish last week?" | Bob's tasks logged as completed last week. If none were logged, it says so. |
| "Add a task: Bob to finish the Woodstock estimate, due Thursday." | Saved with an absolute due date, read back to you. |
| "Mark the tile samples done." | Marks it done. If two tasks match, it asks which. |
| "Add a rule: don't show personal appointments in the week view." | Saved to your notes. This is how you teach it: by chat. |
| "Give me my needs-you list." | Overdue, due today, and meetings today and tomorrow. |
| "Post my needs-you list to #office on Slack." | A draft and the question "Post this?". It sends only after you say yes. |
| "Run the Coordinator self-test." | Sample questions answered from your notes, which you mark right or wrong. |

## What it will not do

- It knows about other people's work only from what you (or Inbox) log. Bob updating his own tasks, and a list the whole office shares, are not part of this plugin.
- It never sends, posts or pays without your yes in chat. A Slack or Teams post is drafted first and sent only after you approve that exact text and channel. A scheduled run never posts.
- No phone alerts. Reminders appear in chat, or in a list a scheduled run saves.
- It does not read other plugins' notes.

## Plans

Works on Claude Free, in chat. Free's limits: one custom connector and no scheduled tasks. Coordinator needs no custom connector. On Free, plain chat has no working folder, so Coordinator shows you its notes as text to save yourself; saving them as files takes the Claude desktop app (or Claude Code) on a paid plan. A scheduled "needs you" list needs Pro or higher; on Free you ask for the list by hand.

## Where your notes live

Coordinator writes plain files in your working folder under `memory/coordinator/` (`tasks.md`, `people.md`, `rules.md`, `tests.md`, `CLAUDE.md`). You can open and edit them. The plugin's own files are read-only. Saving files needs a session that has a working folder (a project in the Claude desktop app or Claude Code). In a plain chat with no folder, Coordinator says so and shows you the file text to save yourself.

## Install

The usual way is **Add marketplace** with `goldvalleysolutions/gvs-plugins`. You can also upload a zip of the plugin folder, or add the marketplace from Claude Code.

### 1. On claude.ai or the Claude desktop app

Open **Customize > Plugins**. Choose **Add > Add marketplace**, enter `goldvalleysolutions/gvs-plugins`, then pick Coordinator and select **Add**.

### 2. Upload a zip

Zip the `plugins/coordinator` folder. Then open **Customize > Plugins**, choose **Add > Upload plugin**, and pick the zip file.

### 3. Claude Code (terminal or session)

```bash
claude plugin marketplace add goldvalleysolutions/gvs-plugins
claude plugin install coordinator@goldvalleysolutions
```

The same commands work with the full Git URL (`https://github.com/goldvalleysolutions/gvs-plugins.git`).

Or inside a Claude Code session:

```text
/plugin marketplace add goldvalleysolutions/gvs-plugins
/plugin install coordinator@goldvalleysolutions
```

### 4. Install from a folder

- Claude Code, for one session: `claude --plugin-dir ./plugins/coordinator`
- Cursor: copy the `plugins/coordinator` folder to `~/.cursor/plugins/local/coordinator`, then restart Cursor or run **Developer: Reload Window**.

Questions? Use the contact form on our website: [goldvalleysolutions.com/#contact](https://goldvalleysolutions.com/#contact).
