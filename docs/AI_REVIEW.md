# Optional ChatGPT recovery review (Windows)

Your recovery dashboard works locally without an AI service. If you choose to let ChatGPT
analyze your history, use a separate private GitHub repository under your own GitHub account.
Do not fork the public framework: forks of a public GitHub repository are public.
Never put personal data in the public code repository.

## One-time setup

1. Complete the normal local Garmin setup and first sync.
2. Create a **new standalone private repository** at https://github.com/new (not a fork).
   Choose a name such as recovery-health-private, set visibility to Private, and initialize with a README.
   Do not invite collaborators unless you want them to see your health data.
3. In PowerShell, install the GitHub CLI and sign in to your own account:

   ```powershell
   winget install --id GitHub.cli
   ```

   Reopen PowerShell if necessary, then run:

   ```powershell
   gh auth login --hostname github.com
   gh auth setup-git
   git config --global user.name "Your Name"
   git config --global user.email "Your GitHub email or noreply address"
   ```

4. In the public framework checkout, run the following, substituting your GitHub username:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\share-review.ps1 -Repository YOUR_USERNAME/recovery-health-private
   ```

   If using a custom local profile, also provide `-ProfileFolder` with the same path used for sync.
   The script checks that the target is independent, private, and owned by the signed-in
   GitHub account. It asks you to type the repository name before publishing. It refuses public
   repositories or forks. The Garmin key is never published.

5. In **your own ChatGPT account**, open Settings → Apps (or connected apps),
   connect GitHub, and authorize only your new private review repository. See
   [Connecting GitHub to ChatGPT](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt).
   The repository may take time to appear; connector access depends on your account and ChatGPT plan.

## Your weekly review

From the framework checkout:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\sync.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\share-review.ps1 -Repository YOUR_USERNAME/recovery-health-private
```

Sharing is optional each time; local sync never publishes automatically. You can edit
`observations.md` in your private repo to add dated context (e.g. travel, unusual workloads,
illness, medication/device changes or other circumstances you choose to disclose).

In ChatGPT, select the GitHub app if available and ask:

> Review the latest data in my private recovery-health-private GitHub repository.
> Read AGENTS.md, REVIEW_GUIDE.md, observations.md and latest/START_HERE.md.
> Compare recent recovery with my personal history, look for accumulating or hidden
> fatigue, and explain what changed, what evidence supports it, what is uncertain
> and what I can do about it. Review long-term HRV trends as appropriate.

Review files contain normalized Garmin summaries, yearly daily aggregates, HRV monthly
and cycle data, and a concise recent-versus-reference table. They contain sensitive health
measurements, not raw FIT archives, account credentials or GPS tracks. They may contain
your activity dates. ChatGPT can inspect authorized files on demand; it does not
automatically analyze new commits unless you explicitly arrange a separate workflow.

## Privacy

Data stays local until you explicitly publish. A private GitHub repo is cloud storage,
not end-to-end encrypted personal storage. GitHub and authorized apps can access it.
Git history retains prior versions, so deleting a file from the latest commit does not
erase prior copies. Never change the review repository visibility to public. Revoke
ChatGPT's repository permission if you no longer want it to access the data. Follow
ChatGPT's data controls and retention settings as appropriate.
