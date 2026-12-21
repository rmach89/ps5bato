# Log relay

**Send to the developer**, under **Show the last game log** in the AnyPS5 converter, sends the logs here. This
small Cloudflare Worker turns each one into an issue on the repository, so nobody needs a GitHub account. The
GitHub key is kept by Cloudflare as a secret and is never in the app or in this repository.

## Set it up (once, free)

1. **A GitHub key that can only write issues.** On GitHub: Settings > Developer settings > Personal access tokens >
   Fine-grained tokens > Generate new token. Repository access: *Only select repositories*, `rmach89/ps5bato`.
   Permissions: *Issues*, *Read and write*. Nothing else. Copy the token.
2. **The Worker.** Sign up at cloudflare.com (the free plan is enough). Workers & Pages > Create > Create Worker,
   name it `ps5bato-log-relay`, Deploy. Then Edit code, replace everything with `worker.js` from this folder, Deploy.
3. **Its settings.** In the Worker: Settings > Variables and Secrets > Add:
   - `GITHUB_TOKEN`, type *Secret*, the token from step 1
   - `REPOSITORY`, type *Text*, `rmach89/ps5bato`
4. **A limit of 5 logs a day per computer** (recommended). Storage & Databases > KV > Create a namespace called
   `LIMITS`. In the Worker: Settings > Bindings > Add > KV namespace, variable name `LIMITS`, that namespace.
5. Copy the Worker's address (`https://ps5bato-log-relay.<your name>.workers.dev`) and put it in `LOG_RELAY` in
   `addon/anyps5.py`.

Opening the address in a browser shows one line of text: that is how to tell it is running. It only takes logs
from the converter.

If the token is ever leaked, delete it on GitHub and make a new one (step 1 and 3); the app does not change.
