# Bastionary browser client

Two builds of the same client, with no dependencies:

- `bastion.js`: classic script. Load it with a `<script>` tag; it defines `BastionClient`.
- `bastion.esm.js`: ES module. `import { BastionClient } from './bastion.esm.js'`.

Copy the file into your project. There is no package on npm.

```html
<script src="/js/bastion.js"></script>
<script>
  const bastion = new BastionClient('https://auth.example.com');
  await bastion.login('ada@example.com', 'her-password');
  const me = (await bastion.getProfile()).data;
  const flags = (await bastion.execute('FLAGS.LIST', {})).data;
</script>
```

`execute(command, params)` sends `POST /api/v1/execute` with `{"command": ..., "params": {...}}` and returns the reply
envelope (`{ ok, command, data }`), or throws `BastionError` (with `.code`) when the reply has `ok: false`. Every command
also has a generated method, grouped by namespace, for example `bastion.license.validate({ key })`.

The client keeps the access and refresh tokens in `localStorage`; when the server answers 401 it uses the refresh token
once and repeats the call. For a server-to-server caller, pass an API key instead: `new BastionClient(url, { apiKey })`.

The command tables are generated from the server's command registry:

```bash
python scripts/generate_bastion_js.py
```

A test (`tests/auto/test_sdk_js_in_step.py`) fails when the tables fall behind the registry.
