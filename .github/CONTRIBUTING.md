# Contributing

Thank you for helping. One person looks at everything that comes in, and these rules keep that possible.

## Before you write code

- A small fix can come right away. For anything larger, open an issue first and wait for an answer, so that you don't work in vain.
- omb stays small on purpose. [AGENTS.md](../AGENTS.md#scope) lists what stays out. It also has the map of the code, the rules and the commands, which are for people, too.
- The [README](../README.md#build-from-source) says how to build and check it.

## Pull requests

- One change each, with a test that fails without it.
- `blood check && blood lint && blood test` passes.
- You can have three open at a time.
- No workflow runs on a pull request from outside. The maintainer runs the checks.
- Changes to `.github/` or `install.sh` need an issue in which we agreed on them. Without one they are closed.
- What you send is under the [MIT license](../LICENSE), like the rest.

## Agents

Agents are welcome, and you answer for what yours sends: read it, run it, and be able to explain it. When somebody asks you something, answer yourself. Work that nobody read before sending is closed without a review.

## Also

Security problems go [here](SECURITY.md), never into an issue. How we treat each other is in the [code of conduct](CODE_OF_CONDUCT.md).
