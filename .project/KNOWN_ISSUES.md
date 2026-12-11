# Known Issues & Open Blockers

1. **Upstream Commit SHA Not Yet Locked (`upstream/foundations-pin.json`):**
   - Structure was verified via web inspection, but `pinned_commit_sha` is `null` because the execution sandbox has no outbound Git network access.
   - **Action:** Run `git ls-remote https://github.com/SalesforceLabs/revenue-cloud-foundations.git HEAD` from a networked terminal and record the SHA.

2. **Salesforce CLI (`sf`) & Target RLM Org Not Present Locally:**
   - `sf` CLI is not installed in the current environment, and no live CPQ or Revenue Cloud (RLM) scratch/sandbox org is connected yet.
   - **Impact:** Live org extraction and sandbox deployment are deferred until `F-009`; all P0 discovery, mapping, and equivalence tests currently run against `synthetic-data/euroconnect/`.

3. **Git Repository Not Initialized:**
   - The workspace root does not currently have a `.git` directory (`git status` returned `not a git repository`).
   - **Action:** Run `git init` when ready to begin committing milestones and branching.
