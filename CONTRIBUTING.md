# Contributing

This repository holds the shared specification, the shared fixtures and the Prime Agent skill. The OpenCode, Pi and Hermes tools live in their own repositories ([drex-opencode](https://github.com/nace-ai/drex-opencode), [drex-pi](https://github.com/nace-ai/drex-pi), [drex-hermes](https://github.com/nace-ai/drex-hermes)); open issues and pull requests for those tools there.

Use [GitHub Issues](https://github.com/nace-ai/drex-agent-tools/issues) for bugs and proposals here. Include the agent and its version, the tool version, what you expected and a small example with synthetic inputs. Never include API keys or private data.

## Local checks

```sh
cd prime-agent
python3 -m unittest discover -s tests -v
```

The tests run against a local stub server and need no key. A passing stub test is not a live check against Drex; say in the pull request which checks you ran.

## Pull requests

Keep the change focused and explain the behavior it changes. A change to the shared behavior updates [SPEC.md](SPEC.md) and, where the API's answers are involved, the fixtures in [`shared/fixtures/`](shared/fixtures/), recorded from real requests. Transcripts of live runs must not contain a key: grep for `nace_sk_` before committing.

Don't add or change names, logos or other artwork without the maintainers' agreement.
