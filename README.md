# Recovery Health Dashboards

A personal, locally hosted Garmin recovery and activity dashboard. View years of Garmin trends in your browser, without sending your health data to a dashboard service. No web server, subscription, or kettlebell data required.

## What you get

- **Recovery & activity:** HRV, resting heart rate, sleep duration/consistency/score, stress, steps, Body Battery, respiration, Garmin training load and recorded activity duration. Aligned timelines and rolling trends.
- **Long-term HRV:** 7-, 28-, 90-, 180- and 365-day trends, personal baseline deviation, monthly heatmap, exploratory slow cycle scan and autocorrelation.
- Local CSV exports. Missing measurements stay missing, rather than silently becoming zero.

The dashboards work offline after synchronization. Garmin data availability varies by watch, account and historical date. This is descriptive analysis, not diagnosis or medical advice.

## First-time setup (Windows PowerShell)

Use your own Windows account and your own Garmin account. Never reuse another person's Garmin API key.

1. Install [Python 3.12](https://www.python.org/downloads/) (enable the Python launcher or add Python to PATH during installation). Install [Git for Windows](https://git-scm.com/download/win).
2. Open **PowerShell** (no administrator rights needed), then run:

    ```powershell
    cd $HOME
    git clone https://github.com/gedvylika/recovery-health-dashboards.git
    cd recovery-health-dashboards
    powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
    ```

    Alternatively, download the repository ZIP from GitHub, extract it, open PowerShell in that folder and run the setup command. The execution-policy override applies only to that PowerShell process, not the system.

3. Obtain a **Garmin Connect Personal API key** for your own account, following [Garmin's Personal API instructions](https://developer.garmin.com/gc-developer-program/personal/personal-api/). Access and supported data are subject to Garmin's terms and eligibility. This is not your Garmin password.
4. Import your history. Change the date below to when you started wearing your Garmin (or any earlier date you want to query):

    ```powershell
    powershell -NoProfile -ExecutionPolicy Bypass -File .\sync.ps1 -HistoryFrom 2020-01-01 -SaveKey
    ```

    Paste your key when prompted. It will not be displayed. The initial multi-year sync may take a while; it saves completed chunks and opens the dashboard upon success. You can rerun the same command if interrupted (omit `-SaveKey` if the key was saved). Older metrics might be unavailable. To avoid storing a key, omit `-SaveKey` and enter it whenever prompted.

## Weekly use

Open PowerShell in the repo folder and run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\sync.ps1
```

This refreshes the last 30 days and retains previously imported history. For a longer gap, use `-Days 180` (up to 730), or `-HistoryFrom YYYY-MM-DD`. New Garmin data is merged by date and activity ID. It does not automatically push anything to GitHub.

To **just view** the last saved dashboard, double-click `launch-dashboard.cmd`, or run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\open-dashboard.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\open-dashboard.ps1 -Hrv
```

To update the dashboard software (only if cloned with Git), run `git pull --ff-only` in the repository, then sync again. To rebuild charts offline instead:

```powershell
.\.venv\Scripts\python.exe -m recovery_health_dashboard build
```

## Privacy and multiple people

Everything personal is written outside the code checkout, by default to:

```text
%LOCALAPPDATA%\RecoveryHealthDashboard\
    garmin-key        (only when -SaveKey used)
    data\garmin.json
    report\index.html
    report\hrv.html
    report\*.csv
```

The saved key is plaintext protected by the Windows user-profile permissions, not encrypted. Keep this folder private. Sharing HTML or CSV shares the underlying health measurements. Do not upload it to a public repository, cloud share, or shared computer without considering who can access it. The app contacts Garmin only during sync, and never uploads health data.

If two people use the same Windows account, always specify a **different profile folder** every time for the second person:

```powershell
$ProfileFolder = "$env:LOCALAPPDATA\RecoveryHealthDashboard-Second"
powershell -NoProfile -ExecutionPolicy Bypass -File .\sync.ps1 -ProfileFolder $ProfileFolder -HistoryFrom 2020-01-01 -SaveKey
powershell -NoProfile -ExecutionPolicy Bypass -File .\sync.ps1 -ProfileFolder $ProfileFolder
powershell -NoProfile -ExecutionPolicy Bypass -File .\open-dashboard.ps1 -ProfileFolder $ProfileFolder
```

Do not change a profile's key to a different person's key: history is merged, not replaced. Separate Windows accounts provide stronger isolation. The double-click launcher always uses the default profile. You can delete the saved key in File Explorer to stop storing it, or remove the entire local profile folder if you want to erase your local data/reports (this does not affect Garmin).

## Troubleshooting

- `py` or `python` not found: install Python, close/reopen PowerShell, rerun setup.
- HTTP 401/403: check that the key is valid for the Personal API; rerun sync with `-SaveKey` for the same account to replace it.
- Waiting for the API key: use Windows PowerShell for hidden input. Git Bash running native Windows Python may require `winpty`; the sync refuses unsupported secure-input terminals. Do not enter a key on the command line.
- Sync prints network request attempts, elapsed-time messages every 10 seconds, retry delays, date chunks and saved counts. Temporary network/rate errors: retry later; saved history remains.
- Blank charts: your wearable/account may lack the metric, or there may be too few measurements for the selected rolling window. Select All history or a longer range. An empty profile can be built but has no measurements.
- Older history after a fresh import: use `-HistoryFrom` to request the desired period; Garmin may return no data before a particular date.

## Developers

Python 3.10+; standard library only at runtime. No external chart JS/CDN. Run tests with `python -m unittest discover -s tests`. The package can also be installed with pip and the CLI used from any folder. See [architecture and metric definitions](docs/FRAMEWORK.md).

## Optional AI-assisted recovery review

Want more than charts? Use your own separate **private** GitHub repository for normalized
snapshots and authorize ChatGPT to read it. Sharing is explicit and disabled by default.
See [private GitHub + ChatGPT setup and weekly workflow](docs/AI_REVIEW.md).
