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
   - `REPOSITORY`, type *Text*, optional: where the converter's logs go, `rmach89/ps5bato` when not set
4. **A limit of 5 logs a day per computer** (recommended). Storage & Databases > KV > Create a namespace called
   `LIMITS`. In the Worker: Settings > Bindings > Add > KV namespace, variable name `LIMITS`, that namespace.
5. Copy the Worker's address (`https://ps5bato-log-relay.<your name>.workers.dev`) and put it in `LOG_RELAY` in
   `addon/anyps5.py`.

6. **Artwork site keys** (optional). In the Worker: Settings > Variables and Secrets > Add, each as type *Secret*.
   Each site works in the converter without a login of the user's own once its key is here; a user's own key still
   comes first.
   - `TGDB_KEY`: a TheGamesDB API key
   - `IGDB_ID` and `IGDB_SECRET`: a client ID and secret from https://dev.twitch.tv/console/apps
   - `RAWG_KEY`: a RAWG API key from https://rawg.io/apidocs

7. **TPak2Game's reports** go to `rmach89/TPak2Game`. Edit the token from step 1: add that repository to the selected ones, so it
   has *Issues*, *Read and write* there too. `TPAK_REPOSITORY` (type *Text*) sends them somewhere else.
8. **Amazon Luna for Batocera's logs** (Settings > Help and maintenance > Send to the developer) go to
   `rmach89/luna-batocera-hippos`. Edit the token from step 1: add that repository to the selected ones, so it has
   *Issues*, *Read and write* there too. `LUNA_REPOSITORY` (type *Text*) sends them somewhere else. The app asks
   `/amazon-luna/ready` first, and has its own limit of 5 logs a day per computer.
9. **GeForce NOW for Batocera's logs** (GeForce NOW Settings > Add-on > Report a problem) go to `rmach89/gfn-bato-hipp`.
   Edit the token from step 1: add that repository to the selected ones, so it has *Issues*, *Read and write* there too.
   `GFN_REPOSITORY` (type *Text*) sends them somewhere else. The add-on asks `/geforce-now/ready` first, and has its own
   limit of 5 logs a day per computer.
10. **Xbox Cloud Gaming for Batocera's logs** (Settings > Help and maintenance > Send to the developer) go to
    `rmach89/xcloud-batocera-hippos`. Edit the token from step 1: add that repository to the selected ones, so it has
    *Issues*, *Read and write* there too. `XCLOUD_REPOSITORY` (type *Text*) sends them somewhere else. The app asks
    `/xbox-cloud-gaming/ready` first, and has its own limit of 5 logs a day per computer.
11. **8BitBato's reports** (Settings > Send to the developer) go to `rmach89/8BitBato`. Edit the token from step 1: add
    that repository to the selected ones, so it has *Issues*, *Read and write* there too. `EIGHTBITBATO_REPOSITORY`
    (type *Text*) sends them somewhere else. The app asks `/8bitbato/ready` first, and has its own limit of 5 reports a
    day per computer.
12. **Omakasera's reports** (Help > Send to the developer) go to `rmach89/Omakasera`. Edit the token from step 1: add that
    repository to the selected ones, so it has *Issues*, *Read and write* there too. `OMAKASERA_REPOSITORY` (type *Text*)
    sends them somewhere else.
13. **Switch for Batocera's logs** (Switch Manager > Send to the developer) go to `rmach89/switch_bua`. Edit the token from
    step 1: add that repository to the selected ones, so it has *Issues*, *Read and write* there too. `SWITCH_REPOSITORY`
    (type *Text*) sends them somewhere else. The app asks `/switch/ready` first, and has its own limit of 5 logs a day per
    computer.
14. **Omakasera's splash videos** come from the private `rmach89/batosplash`. Edit the token from step 1: add that repository
    to the selected ones, with *Contents*, *Read-only*. `SPLASH_REPOSITORY` (type *Text*) takes them from somewhere else.
15. **TPak2Game's cartridge pictures** come from the private `rmach89/tpak2game-artwork`. Edit the token from step 1: add that
    repository to the selected ones, with *Contents*, *Read-only*. `TPAK_ARTWORK_REPOSITORY` (type *Text*) reads another one.

**Changing `worker.js`:** start from the newest copy in this repository, keep every app in it, and commit it here whenever
a new one is deployed. The copy here and the one running in Cloudflare should always be the same.

Opening the address in a browser shows one line of text: that is how to tell it is running. It only takes logs
from the converter.

The same relay takes the logs of Switch 2 for Batocera (issues on `rmach89/Switch-2-for-Batocera`) and Xenia Manager
(issues on `rmach89/xenia-manager-es`). Add those repositories to the token in step 1, with the same *Issues* permission.

If the token is ever leaked, delete it on GitHub and make a new one (step 1 and 3); the app does not change.
