# Onboarding's handoffs

What only the person can do, each written the way SPEC.md says a handoff is: why it's needed,
numbered steps with exact links and the names of buttons and fields, what they should see when it
worked, and what to reply. Give each one as it is, with the names filled in: `<owner>/<repo>` is
the game's repo on GitHub, `<game>` its name, `<you>` the person's itch.io username. Send one at
a time, unless two can be done together, and when they reply, check the result yourself before
going on (`python3 .ludwright/tools/onboard.py check` sees most of them).

A secret never goes through chat. If a reply has a key or a password in it, say so, ask them to
make a new one and delete the old (handoff "Store the itch.io key as a secret" says where), and
never repeat it.

## Ask a parent or guardian

**Why:** Some things need an adult: paying for anything, such as an AI tool's plan, and an
account whose terms set a minimum age you haven't reached.

**Steps:**
1. Show this to a parent or guardian, with what it's for: (say what, and why it's needed).
2. They do it, on their own account or with you, by the handoff for that thing.
3. Nothing about money or cards goes into chat.

**You should see:** what that handoff says you'll see.

**Reply:** "done", or what they decided.

## Make a GitHub account

**Why:** GitHub keeps the game's code and its history, runs its checks (CI) and hosts its dev
builds. It's free. Its terms set a minimum age: if you're under it, see "Ask a parent or
guardian".

**Steps:**
1. Open https://github.com/signup.
2. Username: a handle, not your real name. It's in the address of every repo and build you make.
3. Enter the code GitHub emails you, to verify your email.
4. If it asks, choose the Free plan.
5. Already have an account named after you? You can rename it: https://github.com/settings/admin,
   "Change username". Links to the old name still work for a while. It's your choice.

**You should see:** your profile at https://github.com/ and your username.

**Reply:** your GitHub username.

## Sign the agent in to GitHub

**Why:** The agent makes the repo, pushes each change and opens its pull request as you, through
GitHub's command-line tool, `gh`. You sign in yourself, in your own terminal and browser, so the
agent never sees your password or a token.

**Steps:** for an agent on your own computer (one in the cloud is below):
1. Open a terminal: on Windows, Terminal or PowerShell; on macOS, Terminal.
2. If `gh --version` says it isn't found, install it: on Windows,
   `winget install --id GitHub.cli`; on macOS, `brew install gh`. Then close the terminal and
   open a new one.
3. Run `gh auth login`, and answer: GitHub.com; HTTPS; Yes (to authenticate Git with your GitHub
   credentials); Login with a web browser.
4. Copy the one-time code it shows, press Enter, paste the code into the page that opens, and
   click Authorize.

An agent that runs in the cloud connects through its own GitHub app instead: follow its settings
(for Claude Code on the web, claude.ai's GitHub connection), and install the app on the game's
repo once it exists.

**You should see:** `gh auth status` says "Logged in to github.com account" and your username.

**Reply:** "signed in".

## Make the game's repo

**Why:** Each game has a repo of its own, on your account, and the agent couldn't make it.

**Steps:**
1. Open https://github.com/new.
2. Repository name: `<repo>` (the game's name in lowercase, with hyphens).
3. Visibility: Public. GitHub Pages serves the dev builds only from a public repo on a free plan.
4. Turn on "Add a README". Leave .gitignore and licence empty: onboarding adds them.
5. Click "Create repository".
6. If your agent runs in the cloud, give its GitHub app access to the new repo.

**You should see:** https://github.com/<owner>/<repo>, with a README.

**Reply:** the repo's address.

## Make the repo public

**Why:** GitHub Pages serves the dev builds only from a public repo on a free plan. Public means
anyone can read the code, so it holds no secrets and no real names.

**Steps:**
1. Open https://github.com/<owner>/<repo>/settings.
2. At the bottom, in the Danger Zone, click "Change visibility", then "Change to public".
3. Confirm the way GitHub asks.

**You should see:** "Public" beside the repo's name.

**Reply:** "public".

## Keep the repo private

**Why:** GitHub Pages, where CI publishes the dev builds and each run's page in the evaluator, is
public whatever the repo's visibility, so a private repo's would show its code's work and its art
to anyone. Instead, a second itch.io page, restricted to you and whoever has its password, holds
the newest run: its dev build and its page in the evaluator, with the mood board. Every run stays
in GitHub Actions. GitHub protects a private repo's main only on a paid plan, such as GitHub Pro,
which also gives CI more minutes: a private repo's runs count against them, a public repo's don't.

**Steps:**
1. Signed in as the account that owns the repo, click your profile picture, then Settings, then,
   under "Access", "Billing and licensing", then "Licensing" (on older accounts, "Billing and
   plans"). Next to "Current plan", click Upgrade, then, under Pro, "Upgrade to Pro", and pay
   monthly or yearly. It's GitHub Pro, the account's plan, not Copilot Pro, the AI assistant's.
   If a page asks for an organization's name, it's selling an organization's plan, which covers
   only that organization's repos, not this one: go back.
2. Open https://github.com/<owner>/<repo>/settings. At the bottom, in the Danger Zone, click
   "Change visibility", then "Change to private", and confirm the way GitHub asks. (Skip this if
   the repo is private already.)
3. Open https://github.com/<owner>/<repo>/settings/pages. If it says "Your site is live at", click
   the menu beside it, then "Unpublish site".
4. Open https://itch.io/game/new. Title: `<game> dev`. Project URL: `<repo>-dev`. Kind of project:
   HTML. Leave Uploads empty: CI uploads each run.
5. Embed options: viewport 1280 × 720, and tick "Mobile friendly", "Fullscreen button" and
   "Enable scrollbars": the run's page is longer than the game.
6. Visibility & access: Restricted, with a password. You need none on your own page; give it to
   whoever should play the dev builds, and change it to shut them out again.
7. Click "Save & view page".

The BUTLER_API_KEY secret already stored uploads to this page too. Once the agent has put the
page's address in ludwright.json, as `"dev_itch"`, and CI has uploaded to it, handoff "Mark the
upload as played in the browser", on `<game> dev`. On the same branch, the agent makes the repo's
own files say it's private: README.md's and PROGRESS.md's links to GitHub Pages give way to the dev
page's address, AGENTS.md's Hosting says where the runs go, DECISIONS.md gets a line for the
choice, its earlier lines staying as they were, and no other file still calls the repo public.

**You should see:** "Private" beside the repo's name, GitHub Pro as "Current plan" on your own
account's Licensing page, no "Your site is live" on the Pages settings, and the page at
https://<you>.itch.io/<repo>-dev, asking anyone else for its password.

**Reply:** the dev page's address. Never the password.

## Install Godot 4.8

**Why:** Godot is the game engine. The tests play the game through it, on your computer before
each push and in CI after it.

**Steps:**
1. Open https://github.com/godotengine/godot/releases/tag/4.8-stable.
2. Under Assets, download `Godot_v4.8-stable_win64.exe.zip` (Windows) or
   `Godot_v4.8-stable_macos.universal.zip` (macOS). Not the mono ones.
3. Unzip it into a folder you'll keep, such as `Godot` in your home folder. On Windows, keep both
   `.exe` files: the agent uses the `_console` one. On macOS, move Godot to Applications.

**You should see:** Godot opens when you double-click it, and its window says 4.8.

**Reply:** where you put it.

## Turn on GitHub Pages

**Why:** GitHub Pages is the free web host that comes with a public repo. CI publishes a dev
build of every branch there, so you can play each change before it's part of the game.

**Steps:**
1. Open https://github.com/<owner>/<repo>/settings/pages.
2. Under "Build and deployment", Source: "Deploy from a branch".
3. Branch: `gh-pages`, folder `/ (root)`. Click Save.

No "Build and deployment" section means the repo is private: "Make the repo public" first. No
`gh-pages` branch to pick: tell the agent, which pushes it (`onboard.py pages`).

**You should see:** within a minute or two, "Your site is live at
https://<owner>.github.io/<repo>/".

**Reply:** "Pages is on".

## Protect main

**Why:** main is the game as players get it. A ruleset lets it change only through a pull
request whose checks passed, so nothing broken reaches itch.io, and nothing deletes main or
rewrites its history.

**Steps:**
1. Open https://github.com/<owner>/<repo>/settings/rules, then "New ruleset", "New branch
   ruleset".
2. Ruleset name: `main takes green merges only`. Enforcement status: Active.
3. Target branches: "Add target", "Include default branch".
4. Rules: keep "Restrict deletions" and "Block force pushes" ticked, and tick "Require a pull
   request before merging", with 0 required approvals.
5. Tick "Require status checks to pass", and add `game / tests`, `game / web` and `game / dev`.
   GitHub suggests a check once it has run, so do this once the first pull request's checks
   have run.
6. Click Create.

**You should see:** the ruleset listed as Active; the agent checks it with
`python3 .ludwright/tools/gates.py ruleset`.

**Reply:** "main is protected".

## Play the dev build and merge

**Why:** Every step waits for your yes. You play its dev build, and merging its pull request is
your approval: on main, it also sends the game to itch.io, once the game has a page there.

**Steps:**
1. Open the dev link from the agent's card on your computer, and try what the card says.
2. Open the same link on your phone.
3. Something off? Say what, and the agent fixes it on the same branch, with a new dev build.
4. All good: open the pull request's link, click "Merge pull request", then "Confirm merge".
   The button turns green once the checks pass.

**You should see:** the pull request says Merged.

**Reply:** "merged", or what's off.

## Make an itch.io account

**Why:** itch.io is where players find and play the game, in their browser, for free. Its terms
set a minimum age: if you're under it, see "Ask a parent or guardian".

**Steps:**
1. Open https://itch.io/register.
2. Username: your handle. It's in your page's address, `<you>.itch.io`.
3. Verify your email from the message itch.io sends: uploads fail until it's verified.

**You should see:** your dashboard at https://itch.io/dashboard.

**Reply:** your itch.io username.

## Make the game's itch.io page

**Why:** The page is where the game lives for players. You make it; CI uploads each build to it.

**Steps:**
1. Open https://itch.io/game/new.
2. Title: `<game>`. Project URL: `<repo>`.
3. Kind of project: HTML.
4. Leave Uploads empty: CI uploads the game.
5. Embed options: viewport 1280 × 720, and tick "Mobile friendly" and "Fullscreen button".
6. Visibility & access: Draft.
7. Click "Save & view page".

**You should see:** the page at https://<you>.itch.io/<repo>, empty until the first upload.

**Reply:** the page's address.

## Store the itch.io key as a secret

**Why:** CI uploads the game with butler, itch.io's upload tool, which needs a key to your
itch.io account. The key goes from itch.io straight into the repo's GitHub secrets, where only CI
can use it: never into chat, a file or a commit, where anyone who can read the repo would see it.

**Steps:**
1. Open https://itch.io/user/settings/api-keys, click "Generate new API key", and copy it.
2. Open https://github.com/<owner>/<repo>/settings/secrets/actions/new.
3. Name: `BUTLER_API_KEY`. Secret: paste the key. Click "Add secret".

It must be a repository secret, under Actions: an environment or Dependabot secret doesn't reach
CI. If a key ever leaks, delete it on the same itch.io page and store a new one.

**You should see:** `BUTLER_API_KEY` under "Repository secrets" at
https://github.com/<owner>/<repo>/settings/secrets/actions.

**Reply:** "secret stored". Never the key.

## Mark the upload as played in the browser

**Why:** The first upload arrives as a plain file. itch.io plays it on the page only once it's
marked as the browser version. Later uploads keep the mark.

**Steps:**
1. Open https://itch.io/dashboard, and "Edit game" on `<game>`.
2. Under Uploads, tick "This file will be played in the browser" on the upload CI made.
3. Click Save.

**You should see:** the page plays the game, or shows a "Run game" button.

**Reply:** "done".

## Play it on itch.io

**Why:** The gate of onboarding: a change of yours has gone the whole way, and the game is live
where players play it.

**Steps:**
1. Open https://<you>.itch.io/<repo> on your computer. It's a draft, so only you see it,
   signed in. Making it public is your choice, any time: "Edit game", "Visibility & access",
   Public.
2. Open it on your phone too, signed in to itch.io there.

**You should see:** your greeting, on both.

**Reply:** "it works", or what's off.
