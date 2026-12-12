# Post-Deployment Analyzer

Post-Deployment Analyzer is a Python CLI tool that audits a deployed website by:

- crawling internal HTTP/HTTPS pages with configurable depth and page limits
- recording browser network requests with Playwright and Google Chrome
- running Lighthouse 13.8.0 for performance, accessibility, best-practice, and SEO scores
- producing timestamped JSON and HTML reports

## Requirements

- Windows 10/11
- Python 3.10 or newer
- Node.js 22.19 or newer (Lighthouse 13 requires Node.js 22.19+)
- Google Chrome
- npm

## Windows PowerShell setup

```powershell
cd "C:\Users\<you>\Desktop\Post-Deployment Analyzer"
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
npm install
```

If script execution is disabled, activate with:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

No Playwright Chromium download is required. The network monitor launches the
installed Google Chrome channel.

Verify the local Lighthouse installation:

```powershell
node_modules\.bin\lighthouse.cmd --version
```

## Usage

Audit a website with all components:

```powershell
python main.py https://example.com
```

Examples with selected audit components:

```powershell
python main.py https://example.com --max-pages 25 --max-depth 2 --timeout 20
python main.py https://example.com --skip-network --skip-lighthouse
python main.py https://example.com --skip-crawl --verbose --output audit.json
```

CLI options:

| Option | Description | Default |
|---|---|---|
| `--max-pages` | Maximum number of crawled pages | 50 |
| `--max-depth` | Maximum link depth | 3 |
| `--timeout` | Component timeout in seconds | 30 |
| `--output` | Report directory or `.json`/`.html` file | `reports` |
| `--skip-crawl` | Do not crawl pages | off |
| `--skip-network` | Do not monitor browser network requests | off |
| `--skip-lighthouse` | Do not run Lighthouse | off |
| `--verbose` | Display progress and crawled-page details | off |

Reports are written below `reports/` by default. JSON and HTML filenames include
a safe hostname and UTC timestamp, so existing reports are not overwritten.
Use an `.json` or `.html` path with `--output` to select one report format.

## Example terminal output

```text
Target URL: https://example.com
Audit Summary
Pages crawled: 1
HTTP status codes: 200: 1
Network requests: 8
Failed requests: 0

Lighthouse
Performance: 98.0
Accessibility: 100.0
Best Practices: 100.0
SEO: 92.0
```

## Architecture

- `auditor/models.py`: dataclass data models
- `auditor/crawler.py`: breadth-first internal website crawler
- `auditor/network.py`: Playwright/Chrome network monitor
- `auditor/lighthouse.py`: Lighthouse CLI subprocess and JSON parsing
- `auditor/analyzer.py`: fault-tolerant component orchestration
- `auditor/reports.py`: JSON and HTML report writers
- `main.py`: argparse CLI and Rich terminal interface

## Testing

```powershell
python -m pytest -v
python -m compileall -q main.py auditor tests
```

Tests use mocks and do not require a live website or a real Lighthouse run.

## Known limitations

- The crawler uses requests and does not execute JavaScript.
- The network monitor records the target page load, not every crawled page.
- Lighthouse may require additional Chrome flags or network access in restricted
  environments.
- Lighthouse JSON and audit availability can vary by Lighthouse version.