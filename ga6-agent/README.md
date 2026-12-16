# GA6 chart-window agent

This folder contains a local Playwright runner for the TDS 2026 Sep GA6 chart question.

## Important
This is a persistent local process, not a cloud service. The computer must remain powered on and Windows sleep must be disabled while the process runs. The first run uses a visible browser and requires manual Google sign-in. The browser session is stored only in the local .ga6-browser-profile directory.

The runner does not call the unscoped `/status` route. It leaves the authenticated assessment page open so the page's built-in polling uses the signed-in user's context and question ID every 30 seconds. It watches the Q2 status message and chart link, then opens the chart page when the page reports it is available.

Supported chart models: Highcharts, Plotly, ECharts, Chart.js and accessible SVG point attributes. The chart was closed during development, so exact chart-parser compatibility has not yet been verified. If the assignment ID or values are ambiguous, the runner stops without publishing or submitting guessed values.

## Windows setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium
Copy-Item .env.example .env
notepad .env
python ga6_agent.py
```

Create a GitHub fine-grained PAT with Contents: Read and write for the public target repository and store it in .env as GITHUB_TOKEN. Do not paste the token into chat or commit .env.

On first start, sign in to GA6 in the visible browser. Leave the terminal and computer running. Check ga6-agent.log. Do not commit browser profiles, cookies, signed chart URLs, student emails or tokens.
