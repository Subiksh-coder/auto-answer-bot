# GA6 chart-window agent

This folder contains a local Playwright runner for the TDS 2026 Sep GA6 chart question.

## What it does

It opens the authenticated GA6 dashboard in a persistent browser profile. The assessment page itself performs its signed-in chart-status check every 30 seconds; the runner watches the Q2 status region and the page-generated **Open your chart** link. When the chart opens, it reads supported chart data, creates `report.json`, `README.md`, and `extract.txt` in one Git commit, then submits the commit-specific GitHub permalink to GA6.

The runner does **not** call the unscoped `/status` route. That route returned an unscoped quiz-status error during inspection; the working check is the page's own `/questionData` request with the authenticated Q2 context.

## Important

- This is a **local, long-running process**, not a hosted 24/7 service. Keep the computer powered on and prevent Windows from sleeping while it runs. The display can turn off.
- The first run opens a visible browser. Sign in to GA6 with the intended Google account in that browser. Its cookies are stored in `.ga6-browser-profile` on your computer.
- The chart was closed during development, so the extractor has not been validated against the live chart's actual chart library. It supports Highcharts, Plotly, ECharts, Chart.js, and accessible SVG point attributes. If assignment ID or values cannot be read unambiguously, it refuses to publish guessed values.
- The script does not bypass Google login, MFA, CAPTCHA, or assessment access controls.
- Never publish `.env`, browser profiles, cookies, signed chart URLs, or student email addresses.

## Setup on Windows

1. Extract the repository folder and open PowerShell inside `ga6-agent`.
2. Run `Set-ExecutionPolicy -Scope Process Bypass` and then ` .\\setup.ps1`.
3. Create a GitHub fine-grained personal access token restricted to `Subiksh-coder/auto-answer-bot`, with **Contents: Read and write** permission. Put it in the `GITHUB_TOKEN` field in `.env`. Do not send the token in chat or commit the `.env` file.
4. Run ` .\\start.ps1`.
5. On first start, sign in to GA6 in the visible browser. Leave the process running while you sleep.

## Result behavior

The runner attempts one extraction/submission per chart window to avoid repeated uploads. It publishes the three required files in one Git commit and submits a permalink to `report.json` at that commit. It stops only when GA6 shows **Correct!**. If chart data is ambiguous or unsupported, it logs the failure and does not submit fabricated values.

Review `ga6-agent.log` for status and errors. The machine must remain awake (plugged in, sleep disabled) for the agent to keep working.
