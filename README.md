# gvs-plugins

The Gold Valley Solutions plugin marketplace: plugins that each do one office job, which you install by name on a personal Claude account or another tool that accepts them.

Plugins are plain files: instructions (skills) and starter notes. Librarian and Bookkeeper also bundle a small connector that runs on your own computer to read and search your documents. No plugin runs an online service of its own, and what a plugin learns about your office is saved as files in your own working folder.

The planned order is Coordinator, then Inbox, Librarian and Bookkeeper. Install a listed plugin as `<name>@goldvalleysolutions`, for example `coordinator@goldvalleysolutions`.

## Plugins

| Plugin | What it does | Status |
| --- | --- | --- |
| [Coordinator](plugins/coordinator/README.md) | Tasks, assignees, due dates, and Google Calendar meetings, in your own notes. | 0.1.6. Ready to try. |
| [Inbox](plugins/inbox/README.md) | Sorts mail from your main inbox and aliases, puts what needs you first, and drafts FAQ and booking replies for your yes. | 0.1.0. New. |
| [Librarian](plugins/librarian/README.md) | Cited answers from your own manuals, policies and price lists (PDF, Word, Excel, slides and more), and an honest "the files don't say". | 0.2.0. New. |
| [Bookkeeper](plugins/bookkeeper/README.md) | Reviews bills and receipts (PDF, Word, Excel, CSV, photos) for your approval, keeps a local ledger of what you approved, answers spending and due questions with sources, and drafts overdue reminders. Never posts, pays or sends. | 0.2.0. New. |

## Install

The usual way is **Add marketplace** with `goldvalleysolutions/gvs-plugins`. You can also upload a zip of a plugin folder, or add the marketplace from Claude Code.

The install name is the plugin name, an `@`, and the marketplace name, for example `coordinator@goldvalleysolutions`. A plugin's skills then run as `/<plugin>:<skill>`, for example `/coordinator:setup`.

### 1. On claude.ai or the Claude desktop app

Open **Customize > Plugins**. Choose **Add > Add marketplace**, enter `goldvalleysolutions/gvs-plugins`, then pick a plugin and select **Add**.

See also [Use plugins in Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude).

### 2. Upload a zip

Zip the plugin folder (for Coordinator, that is `plugins/coordinator`). Then open **Customize > Plugins**, choose **Add > Upload plugin**, and pick the zip file.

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

### 4. Install one plugin from a folder

Each plugin folder works on its own, without the marketplace.

- Claude Code, for one session: `claude --plugin-dir ./plugins/<name>`
- Cursor: copy the folder to `~/.cursor/plugins/local/<name>`, then restart Cursor or run **Developer: Reload Window**.

Questions? Use the contact form on our website: [goldvalleysolutions.com/#contact](https://goldvalleysolutions.com/#contact).

## What works on which Claude plan

Plans and limits are Anthropic's and can change.

- Plugins work on the Claude Free plan. You can add this marketplace and upload a plugin zip.
- Free allows one custom connector and does not include scheduled tasks. These plugins keep their notes in local files and do not need a custom connector.
- A scheduled task (for example a morning "needs you" list) needs Pro or higher. On Free you ask by hand.
- Claude Code can install a plugin from this marketplace as shown above.
- These plugins are skills and notes, so they load in chat as well as in Cowork and Claude Code.

## Other tools

These plugins are written to work in more than one tool:

- **Claude** (claude.ai, the desktop app, and Claude Code): this is the usual path, using Add marketplace or the commands above.
- **Cursor:** you can install one plugin from a local folder, as in section 4. Installing the marketplace from GitHub in Cursor may need a team plan or a listing in the Cursor Marketplace, which we have not submitted.
- **ChatGPT and Codex:** the plugins are written to load there too, but that path has not been tested yet.

Licensed under the [MIT License](LICENSE). To report a security issue, see [SECURITY.md](SECURITY.md).
