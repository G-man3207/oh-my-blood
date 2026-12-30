# Oh My Blood

A minimal coding agent for the terminal, written in [Blood](https://blood-lang.org). The command is `omb`.

> [!WARNING]
> Blood is early pre-alpha. Its TLS and cryptography are unaudited, and `omb` sends your API keys and code over them. `omb` runs the model's commands and edits without asking first, so use it only where you accept that.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/G-man3207/oh-my-blood/main/install.sh | sh
```

One 6.6 MB file goes to `~/.local/bin`, after its checksum is verified. `omb update` installs the newest version, and deleting the file uninstalls it. There are builds for Linux on x86-64 and arm64 (glibc 2.34 or newer) and macOS 15+ on Apple Silicon.

To install a specific [release](https://github.com/G-man3207/oh-my-blood/releases) instead of the latest, set `OMB_VERSION` to its tag, including the `v`. To choose a folder, set `OMB_INSTALL_DIR`. For example, replace `| sh` above with `| OMB_VERSION=v0.1.5 OMB_INSTALL_DIR=./tools sh` to install v0.1.5 as `./tools/omb`.

`omb update` and automatic updates ignore any `OMB_VERSION` you set. They install the release found by the update check and verify it with `omb --version` before reporting success.

## Small and fast

<img src="bench/results.svg" alt="Oh My Blood compared with oh-my-pi: Program size 6.6 MB against 388 MB; Start 52 ms against 0.75 s; Memory 5.8 MB against 306 MB; Processor 7% against 45%; Per tool call 2.9 ms against 36 ms; Instructions 2.9k tokens against 12.0k tokens" width="880">

oh-my-pi does far more than omb, such as language servers, a debugger, memory and voice, and part of the difference is the price of that. What the two share is the work measured here. Its code is about 2.1 million lines, omb's about 8,300, both without tests, dependencies and generated files. omb's libraries come with Blood, and omp's from npm and crates.io.

[`bench/run.py`](bench/run.py) runs both in a real terminal against a fake model server, so no network or model time is included. The numbers above are from Linux on an AMD EPYC 9354P; the raw data is in [`bench/results.json`](bench/results.json).

## Does it do the work as well?

Yes, for about the same money. Both agents did the same six jobs, omb twenty times each and oh-my-pi ten, with the same model, DeepSeek V4.1 Flash: build a command-line app and a web API, and fix a bug, add a feature, rename something everywhere and change four prices in a 2,400-line file. Tests that the agents never saw decided whether the work was right.

| Average per job | omb | oh-my-pi |
|---|---|---|
| Jobs done right | 120 of 120 | 60 of 60 |
| All tokens | 181,700 | 260,400 |
| of which new input, at full price | 20,800 | 18,400 |
| of which output | 7,200 | 7,400 |
| Cost | $0.016 | $0.016 |
| Time | 46 s | 45 s |

omb uses 30% fewer tokens. Its instructions are shorter, and an edit can name the command that checks it, so both take one request instead of two. Most of oh-my-pi's extra tokens are repeats, which providers charge little for, so the cost ends up close. Runs vary: the differences in cost and time could be chance. A shorter run with GLM-5.3, from before edits could do that, was just as close.

[`bench/tasks.py`](bench/tasks.py) repeats it with any model; the results are in [`bench/tasks.json`](bench/tasks.json) and [`bench/tasks-glm.json`](bench/tasks-glm.json).

## Use

```sh
omb login openai-codex   # ChatGPT, in the browser
omb login xai-oauth      # Grok, in the browser
omb login xai            # Grok, with an API key
omb login claude-agent   # your Claude plan, through your own Claude Code
omb login anthropic      # an API key; also openai, zai
omb                      # start in this folder
omb resume               # go on with this folder's last session
omb --version            # show the installed version
omb help                 # list commands (also omb --help or omb -h)
```

If `omb login` doesn't recognize the provider, it lists the names it knows without asking for a key. For a custom provider, add it to [settings](#settings) first.

To remove a saved login, run `omb logout <provider>`, for example `omb logout xai`.

Before saving, refreshing or removing a login in `~/.omb/auth.json` (`0600`), omb makes `~/.omb` private (`0700`), even if it already exists. If the folder is a symbolic link or can't be made private, omb leaves the file alone.

`omb` strips terminal escape sequences from paths, provider and model names, and update errors before printing them. This doesn't change the names in your settings.

`omb resume [id]` opens this folder's last session by default. To resume a session from any folder, give its ID or a unique prefix. The ID is the filename under `~/.omb/sessions/` without `.jsonl`.

`omb resume` keeps the session's model and effort. If that model is no longer available, omb tells you and uses the model and effort from your settings.

If omb has summarized the conversation, `omb resume` loads the latest summary and the messages since then. Earlier messages stay in the session file.

An API key can also come from the environment, such as `ANTHROPIC_API_KEY`.

`claude-agent` needs [Claude Code](https://code.claude.com) 2.1.287 or newer on `PATH`. If you have an older version, run `claude update`.

omb starts Claude Code to reach the model and does the rest itself, with its own tools; your Claude Code settings, hooks and MCP servers are not loaded. You sign in through Claude Code, and omb never sees that login. Anthropic's [rules](https://code.claude.com/docs/en/legal-and-compliance) let you use your plan in Claude Code but restrict what other apps may do with it, and they can change. An API key is the safe choice if that matters to you. While it runs, Claude Code adds about 190 MB of memory to omb's own.

Between tool calls, omb reuses the conversation in memory instead of copying earlier messages and images. When it continues with the same Claude Code process, it sends only the new prompts and tool results.

Claude Code keeps its own copy of the conversation in `~/.claude/projects`, which only your account can read. When omb needs a new process, for example after Esc, an error or `omb resume`, that process goes on from this copy, so Claude keeps its thinking and most of the provider's cache still applies. These sessions don't show up in `claude --resume`. Claude Code deletes copies older than 30 days, unless you changed that, but only when you run `claude` yourself.

omb quotes what the copy lacks, such as another provider's replies, or the whole conversation if the copy is gone. It escapes closing tags such as `</conversation>` in the quoted text, not in your saved session.

| Key or command | Does |
|---|---|
| Enter | Sends; while the agent works, steers it |
| Shift-Enter, Alt-Enter | New line |
| Up, Down in a prompt | Up on the first line recalls an older prompt. Down on the last line steps through newer prompts and back to your draft |
| PageUp, PageDown | Scroll the transcript a page at a time |
| Mouse wheel | Scrolls the transcript three rows at a time |
| End | After scrolling up, jumps to the bottom and follows new output again |
| `/` | Lists commands. Keep typing to filter them |
| Up, Down in a menu | Move the pointer (`›` or `>`) to a command, model, effort level or answer. Press Enter to choose it |
| Tab | Completes the highlighted slash command and adds a space without running it |
| 1–9 in a question (`ask`) | With the input empty, press an option number or use Up/Down and Enter. Or type your own answer and press Enter |
| Esc | Closes the command menu but keeps your prompt. Closes the model or effort menu and clears its filter. Otherwise stops the turn, including a running `grep` or `glob`, but not subagents in the background |
| Ctrl-O | Expands or collapses tool output and thinking |
| Ctrl-C | Clears the input. Press again within one second to quit |
| `/help` | Shows keyboard shortcuts without sending a prompt to the model |
| `/quit` | Quits |
| `/login` | Only reminds you to run `omb login` in a shell |
| `/model` | Chooses the model and effort. In a loop, the change takes effect next round. Subagents at work keep theirs |
| `/context` | Shows usage and when omb will summarize the conversation |
| `/context 300k`, `/context 400000`, `/context 75%` | Sets one limit for all models and providers |
| `/context reset` | Restores the default of 80% |
| `/new` | Starts a new session |
| `/loop <text>` | Repeats a prompt in fresh sessions until you stop it. If a plugin provides `loop.md`, sends its prompt once instead |
| `/loop` in a loop | Ends the loop once the current round is done |

<details>
<summary>Terminal colors and contrast</summary>

On 16-color and monochrome terminals, including when `NO_COLOR` is nonempty, omb uses ASCII for the prompt and menu pointer (`>`), spinner, ellipses and horizontal rules. Set `BLOOD_TERM_GLYPHS=ascii` to use these symbols without turning off color. Your messages and tool output keep their original characters.

omb keeps your terminal's background. When the terminal reports a light or dark background, omb picks the matching palette. Without a reply, omb uses the terminal's default text color and skips text fades.

In truecolor, every text color below meets the WCAG AA minimum of 4.5:1 on both backgrounds in its column, even while text fades in.

| Role | Dark | Light |
|---|---|---|
| Backgrounds checked | `#000000`, `#1e1e1e` | `#ffffff`, `#f5f5f5` |
| Text | `#f2f2f2` | `#141414` |
| Soft | `#a2a2a2` | `#5a5a5a` |
| Faint (hints and notices) | `#949494` | `#6c6c6c` |
| Red | `#ff4258` | `#d81f3a` |
| Added | `#86a886` | `#4a7a4f` |
| Removed | `#b8737c` | `#a65560` |
| Literal | `#d1bc8c` | `#7a6431` |
| Type | `#a8a195` | `#6b6456` |

</details>

Startup notices stay in the transcript above your first prompt, in the order they arrived. `/new` clears them with the rest of the transcript.

While a reply streams, omb shows unfinished Markdown blocks as plain text. Formatting and syntax highlighting appear when the block closes or the reply ends.

Newer Claude models tell you between tool calls what they found and what comes next, and omb shows that as normal text. Their reasoning stays hidden.

omb strips terminal escape sequences from replies, thinking and command output, even when a sequence arrives in several pieces.

omb marks failed tool calls and failed turns with `!` in the left margin, even without color.

If you scroll up, streaming text won't move the transcript. When the agent asks a question or a turn fails, omb jumps to the bottom and follows new output again.

When you resume a session, resize the terminal or press Ctrl-O, omb formats only the entries on screen. It formats the rest as you scroll.

While a tool runs, its latest output appears beside the command or path. The command or path stays in place as the output changes. When there's room, omb shows `Ctrl-O to expand` once per visible group of folded tools and thinking.

After omb saves a conversation summary, you can still scroll back to see which tools ran and which failed. To free memory, omb drops their output and diffs from the transcript, so Ctrl-O can no longer expand those calls.

omb ignores capitalization in provider error codes when deciding whether to retry. For rate limits and overloaded servers, it retries up to six times unless the provider asks it to wait more than five minutes. If the provider can't be reached at all, omb keeps trying for about a quarter of an hour.

If the connection drops mid-reply, omb shows the new answer below the retry notice. Only the completed reply is saved.

If omb can't save a tool result, it shows the file error and stops the turn. Once you fix the error, send another prompt in the same window to keep the result. `omb resume` can't recover unsaved results.

If you stop a reply, omb keeps the text you saw in the conversation, so you can refer to it in your next prompt.

If a turn fails or you stop it, omb saves any follow-ups you sent during that turn without starting another one. You can see them again with `omb resume`.

If omb can't save a follow-up during a turn, it stops the turn and retries the unsaved prompts in order. If the retry fails, they stay queued in this window. Fix the file error and send another prompt in the same session. `omb resume` can't recover unsaved prompts.

You can send a prompt right after Esc or `/new`. It runs as soon as the old turn stops, in the same session after Esc or a fresh one after `/new`.

If you stop a turn or start a new session, omb discards pending answers. A later question always waits for a new answer.

`/new` and the start of a `/loop` stop the previous session's background jobs and subagents. Their results won't start a turn in the new session. In a `/loop`, the next round waits until the subagents and slow commands of the last one have reported, then stops any servers and watchers it left running.

The model can read, write, edit and search files, run commands in the foreground or background, run Python and JavaScript cells that keep their state, search the web and fetch pages, ask you a question, hand work to subagents, and message your other omb agents.

`edit` checks the latest `[path#TAG]` for each file and verifies that the file still matches what the model saw. Reading unchanged text keeps the same tag. Once omb sees a different version, the old tag no longer works in that run, even if the original text returns.

`write` and `edit` finish writing a temporary file before replacing the original. They keep its permissions and follow symbolic links without replacing the links. If the folder can't be synced to disk after a replacement, omb warns that the change may not survive a crash.

Only `write` and `edit` can run a Bash command in `then`. If `then` is present but isn't a string, omb rejects the change before writing any files. The command runs after a successful change, and its output comes back with the result. `read`, `grep` and `glob` ignore `then`.

For long `bash` output, omb shows the start and end and saves up to 256 MiB in a temporary log. If a write fails, the result reports only the bytes omb knows it saved. If the first write fails, the result doesn't list a log file.

`web_search` uses built-in models, not the model selected for the conversation. It tries the providers you're signed in to in this order: ChatGPT, OpenAI, xAI with an API key, Grok with browser sign-in, then Anthropic. If none works, it reports any problems reading `auth.json` or refreshing a sign-in. If you're signed out of all five, it tells you how to sign in. `fetch` needs no login.

When `fetch` converts HTML to Markdown, it resolves relative links against the final page URL after redirects. The first `<base href>` overrides that default if it resolves to an HTTP or HTTPS URL. `fetch` resolves a relative base against the final page URL.

`fetch` skips elements marked `aria-hidden="true"` or `role="navigation"` and those with inline styles `display: none` or `visibility: hidden`. These checks ignore ASCII case and allow CSS whitespace such as tabs and line breaks around the colon. Use `raw: true` to get the HTML source instead.

Tool rows and subagent progress show the tool name and a short preview of its main argument, such as the path for a write. The tool still receives the full arguments.

If a file change or its `then` check fails, omb skips the remaining calls in that reply. The transcript shows `Not run` and the reason for each skipped call, both live and on resume.

| `eval` feature | What you need on `PATH` |
|---|---|
| Python cells | `python3` |
| JavaScript cells | `bun` or `node` (omb tries `bun` first) |
| Headless browsing (JavaScript only) | Chrome or Chromium |

On macOS, `browser.open()` also looks for `/Applications/Google Chrome.app`. Run `omb` as a non-root user to use the browser, even in a container. As root, `browser.open()` refuses to start Chrome rather than disable its sandbox.

A subagent that works for more than 60 seconds goes on in the background, like a slow command. The agent can then answer you and other agents, and gets the report when the subagent is done. The status line counts the subagents in the background, and their rows keep showing what they do. Esc then stops only the agent's turn; to stop a subagent, ask the agent, or stop them all with `/new`. If you quit, omb stops them and notes in the session where their work is, so you can go on with `omb resume`. A subagent can't ask you questions: it puts them in its report, and the agent asks you.

Each subagent gets its own background jobs. If a command takes more than 60 seconds, omb moves it to the background and sends the result to that subagent before it finishes. Servers and watchers started with `background: true` stop when the subagent finishes. While a subagent works, omb keeps its conversation in a private file in the temporary folder. If it fails or is stopped, or if omb closes or crashes, the agent knows where that file is, so the work isn't done twice.

Agents you run side by side, in the same folder or anywhere else on the computer, can find and message each other: to settle who takes an issue, to take turns on a test machine, or to ask who removed a worktree. A message wakes an idle agent, and you see it in that agent's window. Agents see each other's folder and the start of your last prompt, once you have written to them. Each can send 1,000 messages before you have to write to it again, so two of them can't keep each other busy forever. In a `/loop`, every round gets its own 1,000.

Before listing an agent or sending a message, omb makes `~/.omb/agents` private (`0700`), even if it already exists. Only your account can read or write the listing and inbox files (`0600`). If the folder is a symbolic link or can't be made private, omb skips the listing or message and tells you. If an older agent's inbox isn't private, restart that agent with the latest omb to receive messages.

## Build from source

You need Clang 16 or newer and [Blood 0.0.20](https://github.com/anomalyco/blood#get-started).

```sh
blood pkg fetch
blood build omb.main -o ./omb
```

### Development checks

Run `npx husky@9.1.7` once per clone from the repository root. Husky runs `blood check` and `blood lint` before each commit, then tests and builds omb before each push.

On every branch push, including `main`, the `build` workflow runs `blood check`, `blood lint` and `blood test` on Linux x86-64.

For a cross-platform build, choose **Actions → build → Run workflow** on GitHub or push a `v*` tag. Both run the same checks before building for Linux x86-64, Linux arm64 and macOS arm64. Repository policy allows only the owner to trigger these runs. Only a tag push can publish a release, and the tag without its leading `v` must match both the version in `package.blood` and the one printed by `omb --version`.

To check the website locally, use Node.js 26 and run `cd site && npm ci && npm run build && node --test`. The `site` workflow checks the exported page, icon and preview image, link underlines and contrast, and the benchmark chart's labels, bar contrast and legend colors. It runs on branch pushes that change `site/`, `README.md`, `bench/results.json` or the workflow itself.

To check reduced motion, turn it on in your operating system and reload the site. The benchmark bars should appear at their final widths without animating.

## Settings

Every top-level field in `~/.omb/settings.json` is optional.

```json
{
  "model": "openai-codex/gpt-6.3-astra",
  "effort": "Xhigh",
  "motion": true,
  "update": "Notify",
  "compact_at_percent": 80,
  "providers": [
    {
      "name": "my-server",
      "base_url": "http://localhost:8000/v1",
      "api": "Completions",
      "models": [
        {
          "id": "my-model",
          "name": "My Model",
          "context_window": 128000,
          "max_tokens": 16000,
          "efforts": ["Low", "Medium", "High", "Xhigh"],
          "images": true
        }
      ]
    }
  ]
}
```

For Grok, set `model` to `xai/grok-4.7` for an API key or `xai-oauth/grok-4.7` for browser sign-in.

`effort` sets the model's reasoning effort. The values are case-sensitive: `Off`, `Minimal`, `Low`, `Medium`, `High`, `Xhigh` (the default) and `Max`.

`motion` defaults to `true`. The drop falls once beside the welcome text. While omb works, it stays still as text arrives and falls again after a quarter second without new text. In truecolor, streamed text fades in, folded thinking dims and menu labels change color as you move the pointer. Set `"motion": false` for a steady dot and immediate color changes.

`/context` saves either `compact_at_percent` (1–100) or `compact_at_tokens` (a positive integer). The percentage is of each model's full window. If a token limit is as large as a model's window or larger, omb uses 80% on that model to leave room for the summary.

omb checks the last usage the provider reported before sending the next prompt or tool results. The limit triggers a summary, not a hard cap. If the conversation no longer fits, for example after switching to a smaller model, omb summarizes it in pieces. Each image goes with the piece that contains its placeholder. If the provider refuses a request for its size, omb summarizes and tries once more.

`update` defaults to `Notify`: omb tells you when a new version is available but doesn't install it. It checks GitHub at startup, at most once a day. If the check fails, omb tries again at the next start.

Set `"update": "Off"` to disable the startup check or `"update": "Auto"` to install updates in the background for the next start.

`omb update` and automatic updates check the installer before running it. To do the same on a first install, download `install.sh` from the URL in [update.blood](update.blood) and compare its SHA-256 with the one listed there before running it.

`api` is `Completions`, `Responses` or `Anthropic`. The key for `my-server` is `MY_SERVER_API_KEY`, or `omb login my-server`.

Each custom model needs `id`, `context_window` and `max_tokens`. The other fields are optional:

- `name` is the label in `/model` and the status line. It defaults to `id`.
- `efforts` lists the `effort` values this model supports. If you omit it or use `[]`, `/model` skips the effort picker.
- `images` defaults to `false`. Set it to `true` if the model accepts images.

Use HTTPS for `base_url`, even on a private network. Plain HTTP is allowed only on loopback, such as `http://localhost:8000/v1` or `http://127.0.0.1:8000/v1`.

## Instructions, skills and plugins

omb only loads regular files up to 64 KiB each. It skips symbolic links, including linked folders under your home or project folder.

- omb loads `~/.omb/AGENTS.md` first, then reads instructions from the repository root down to the working folder. In each folder, omb uses `AGENTS.md` if available, otherwise `CLAUDE.md`. If instructions conflict, the later file wins.
- Skills are folders with a `SKILL.md`, in `.omb/skills`, `~/.omb/skills` or `~/.agents/skills`. If the front matter in `SKILL.md` sets `disable-model-invocation: true`, omb skips the skill entirely. The model won't see it in the skill list, and you can't invoke it with a slash command.
- A plugin is a folder in `~/.omb/plugins/` with any of `PROMPT.md`, `skills/` and `commands/*.md`. It is text only: no plugin code runs.

When you start or resume a session, omb appends the full text of each plugin's `PROMPT.md` to the system prompt. These instructions can change how the agent behaves even if you never use a plugin command. Like other context files, `PROMPT.md` must be a regular file no larger than 64 KiB.

`commands/fix.md` becomes `/fix`, and `$ARGUMENTS` in it stands for what you type after that. You can use `/fix` to start a turn or steer one.

When a built-in or another plugin already uses a name, prefix the command with the plugin folder's name. For example, `kit/commands/model.md` becomes `/kit:model`, while `/model` still opens the model picker.

If `kit` provides `commands/loop.md`, `/loop foo` runs `/kit:loop foo` once instead of starting a loop. If several plugins provide it, `/loop foo` uses the first one in folder name order. Use `/kit:loop` to run the plugin without arguments.

## Origin

Started as a fork of [oh-my-pi](https://github.com/can1357/oh-my-pi) by Can Bölük, itself based on [Pi](https://github.com/badlogic/pi-mono) by Mario Zechner, and rewritten from scratch in Blood. MIT licensed; see [LICENSE](LICENSE).

## Optional npm distribution channel

Alongside the existing installers, tools built with Blood can be distributed via npm with verified binaries: publish with `bloodvessel put`/`store-verify` in CI, or use [BloodVessel](https://github.com/z99wE/BloodVessel) (`npm i -g bloodvessel`) to digest/verify release artifacts before install.
