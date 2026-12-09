# Pi 1.4.0: extension loading and live calls

Date: 9 Dec 2026, macOS. Pi `@earendil-works/pi-coding-agent` 1.4.0 (`pi --version`).

## Pi loads the extension

A probe extension loaded next to drex-pi printed the tool as Pi registered it at `session_start` (`pi --mode rpc --no-session -ne -e <path> -e probe.ts`):

```text
PROBE drex_decide={"exposure":"direct","annotations":{"readOnlyHint":true,"destructiveHint":false,"openWorldHint":true},"active":true}
```

The output was the same for both routes: `-e pi/index.ts` (the file) and `-e pi` (the folder, read through the `pi` manifest in `package.json`, the way `pi install` reads it). `npm pack` contains `index.ts`, `drex-client.ts`, `package.json`, `README.md` and `LICENSE`.

`index.ts` typechecks against Pi 1.4.0's own declarations (`tsc --strict`, `ExtensionAPI` and `AgentToolResult`).

## Live calls to production

`DREX_API_KEY` was set and `DREX_BASE_URL` unset, so the default `https://console.nace.ai` was used. Output of `bun live-check.ts`:

```text
noul    ok    557 ms  is_refund: noul 0.988
choice  ok    278 ms  next: choice retry (0.382)
score   ok    236 ms  severity: score 2.948 (critical)
mixed   ok    246 ms  is_urgent: noul 0.979 | route: choice billing (0.969) | severity: score 2.142 (high)
```

The extension's `execute()` was then loaded the way Pi loads it and called with `mixed.request.json`. It returned `isError: false`, the summary line `is_urgent: noul 0.979 | route: choice billing (0.969) | severity: score 2.142 (high)` and `details.model` `drex-max-v1.2`.

## Not yet run

A full Pi session in which a model decides to call `drex_decide`. Pi on this Mac has no model provider set up (`pi --list-models`: "No models available").
