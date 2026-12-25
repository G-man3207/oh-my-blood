# Security

omb holds your API keys, and it runs what a model tells it to. Reports are very welcome.

**[Report a problem privately](https://github.com/G-man3207/oh-my-blood/security/advisories/new).** Please don't write about it in an issue or a pull request, and keep it to yourself until there is a fix.

Say what `omb --version` prints, what an attacker gets out of it, and give us something to try, as small as you can make it. Findings of a scanner or an agent that nobody tried are closed.

## What counts

Whatever somebody else must not be able to do, such as:

- get an API key or a sign-in out of `~/.omb/auth.json`, or have omb send it anywhere but to its provider,
- have the installer or `omb update` install something other than our release,
- read your sessions or write to your agents from another account on the computer,
- control your terminal with text from a model, a file, a command or a website,
- lead `fetch` from a public address into your private network.

That the model runs commands and changes files without asking is how omb works, and the README warns about it.

Holes in Blood itself, such as in its TLS and cryptography, belong [to Blood](https://github.com/anomalyco/blood/security/advisories/new).

## What to expect

One person answers, so give it some days. Fixes come with the next release, and older releases get none. There is no bounty.
