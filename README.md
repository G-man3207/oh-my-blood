# Oh My Blood

A minimal coding agent for the terminal, written in [Blood](https://blood-lang.org). The command is `omb`.

> [!WARNING]
> Blood is early pre-alpha. Its TLS and cryptography are unaudited, and `omb` sends your API keys and code over them. `omb` runs the model's commands and edits without asking first, so use it only where you accept that.

## Build

You need Linux x86-64 or arm64, or macOS on Apple Silicon, with Clang 16 or newer and [Blood 0.0.19](https://github.com/anomalyco/blood#get-started).

```sh
blood pkg fetch
blood build omb.main -o ./omb
install -Dm755 omb ~/.local/bin/omb
```

## Use

```sh
omb login openai-codex   # ChatGPT, in the browser
omb login xai-oauth      # Grok, in the browser
omb login anthropic      # an API key; also openai, xai, zai
omb                      # start in this folder
omb resume               # go on with this folder's last session
```

An API key can also come from the environment, such as `ANTHROPIC_API_KEY`.

| Key or command | Does |
|---|---|
| Enter | Sends; while the agent works, steers it |
| Shift-Enter, Alt-Enter | New line |
| Esc | Stops the turn |
| Ctrl-O | Expands or collapses tool output and thinking |
| Ctrl-C twice, `/quit` | Quits |
| `/model` | Chooses the model and effort |
| `/new` | Starts a new session |
| `/loop <text>` | Repeats a prompt, each time in a new session, until you stop it |

The model can read, write, edit and search files, run commands in the foreground or background, run Python and JavaScript cells that keep their state, drive a headless Chrome from them, search the web and fetch pages, ask you a question, and hand work to subagents.

## Settings

`~/.omb/settings.json`; every field is optional.

```json
{
  "model": "openai-codex/gpt-6.3-astra",
  "effort": "Xhigh",
  "motion": true,
  "compact_at_percent": 80,
  "providers": [
    {
      "name": "my-server",
      "base_url": "http://localhost:8000/v1",
      "api": "Completions",
      "models": [{ "id": "my-model", "context_window": 128000, "max_tokens": 16000 }]
    }
  ]
}
```

`api` is `Completions`, `Responses` or `Anthropic`. The key for `my-server` is `MY_SERVER_API_KEY`, or `omb login my-server`.

## Instructions, skills and plugins

- `AGENTS.md`, or else `CLAUDE.md`, from the working folder up to the repository root, and `~/.omb/AGENTS.md`.
- Skills are folders with a `SKILL.md`, in `.omb/skills`, `~/.omb/skills` or `~/.agents/skills`.
- A plugin is a folder in `~/.omb/plugins/` with any of `PROMPT.md`, `skills/` and `commands/*.md`. It is text only: no plugin code runs. `commands/fix.md` becomes `/fix`, and `$ARGUMENTS` in it stands for what you type after that. If two plugins have a `fix`, the second is `/plugin:fix`. A skill with `disable-model-invocation: true` is never offered to the model.

## Origin

Started as a fork of [oh-my-pi](https://github.com/can1357/oh-my-pi) by Can Bölük, itself based on [Pi](https://github.com/badlogic/pi-mono) by Mario Zechner, and rewritten from scratch in Blood. MIT licensed; see [LICENSE](LICENSE).
