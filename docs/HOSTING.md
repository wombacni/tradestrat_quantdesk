# Hosting: a private copy of the site on Cloudflare

Owner's decision of 24 Dec 2026: the site moves behind a login, GitHub stays as it is (public repository,
all workflows unchanged). The site is still built by `.github/workflows/pages.yml`; one extra step uploads
the built `site/` folder to Cloudflare Pages, and Cloudflare Access lets only the owner open it.

## What the workflow does

- Step "Deploy to Cloudflare Pages" runs only when the secret `CLOUDFLARE_API_TOKEN` exists. It creates the
  Pages project on first use and uploads `site/` as the production deployment. A failure does not stop the run.
- Project name: repository variable `CLOUDFLARE_PAGES_PROJECT`, default `quantdesk`. Address:
  `https://<project>.pages.dev` (Cloudflare adds a suffix if the name is taken; the run log shows the address).
- The public copy on GitHub Pages is published until the repository variable `PUBLIC_SITE` is set to `off`.
  After that, also unpublish the old site under Settings, Pages, or the last public copy stays online.

## Set up once (owner)

1. Cloudflare account; in it, Zero Trust on the free plan (a payment method is asked for, the plan costs nothing).
2. API token: My Profile, API Tokens, Create Token, custom token, permission Account / Cloudflare Pages / Edit.
3. GitHub, repository Settings, Secrets and variables, Actions: secrets `CLOUDFLARE_API_TOKEN` (the name `CLOUDFLARE_API_KEY` is read too; the value must be an API token, never the Global API Key) and
   `CLOUDFLARE_ACCOUNT_ID` (the account id is on the account's overview page).
4. Start "Build data & deploy dashboard" by hand once; the project and the first deployment appear in Cloudflare.
5. Lock it, in this order (Cloudflare's documented way for the production address):
   - Pages project, Settings, General: "Enable access policy". This protects the preview addresses only.
   - Zero Trust, Access, Applications: open the application that was created, remove the `*.` in front of the
     domain so it reads `<project>.pages.dev`, save. Then enable the preview policy in the Pages project again.
     There are now two applications: production and previews.
   - In both: one policy "Allow", include "Emails": the owner's address. Session duration: 1 month.
   - Zero Trust, Settings, Authentication: global session 1 month; login method one-time PIN, or add GitHub
     (an OAuth app on GitHub with the callback `https://<team>.cloudflareaccess.com/cdn-cgi/access/callback`)
     and switch on instant authentication when it is the only method.
6. Check in a private browser window that the address asks for a login before it shows anything.

## Limits to know

- Cloudflare's free plan names 500 deployments a month; whether uploads from a workflow count is not stated in
  its documentation. The site is rebuilt about 30 times a market day. If uploads are refused near the month's end,
  deploy less often (only on the close run and on changes of the code).
- Everything committed to this repository stays public, also the `market-cache` branch and `history/`. Price
  data under a licence that forbids redistribution must not be committed. To show such data on the private site,
  fetch it inside the workflow with a secret key and write it only into `site/data/` (not committed), and set
  `PUBLIC_SITE` to `off` first, because the GitHub Pages artifact of a public repository can be downloaded.
- A session that has run out makes the page's data requests fail until the page is reloaded and the login is done.
- The home-screen app on an iPhone keeps its own login, apart from Safari.
