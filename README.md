# Team PM — Team project scheduling (cloud + self-hosted)

[![tests](https://github.com/stansu/team-pm-app/actions/workflows/ci.yml/badge.svg)](https://github.com/stansu/team-pm-app/actions/workflows/ci.yml)

> 🌐 English | [繁體中文](README.zh-TW.md)

A zero-dependency team project scheduler that runs from a single file: a Gantt chart (day / week / month / quarter / year zoom), a Kanban board, a list view, progress analytics, holiday clipping, four-level permissions, a dark theme, and a mobile layout you can drag task bars on with a finger.

The repository offers **two deployment modes** with the same data format, so you can switch between them:

| Mode | File | Needs | Best for |
|---|---|---|---|
| **Cloud** (no server) | `index.html` | a browser + a private GitHub repository | remote work, mobile, cross-location collaboration |
| **Self-hosted** | `pm_server-v11.py` | Python 3.8+ | company LAN, data never leaves the intranet |

---

## 1. Cloud version (GitHub Pages)

1. Open <https://stansu.github.io/team-pm-app/>.
2. On first connection, either paste the `PMGH:...` quick-connect code from your admin and press **Parse and fill**, or enter the GitHub owner, private repository, branch, data path, and a Fine-grained Token manually.
3. Press **Connect and load project data**, then enter the team viewing password (default `8888`).
4. Settings are stored in the browser on that device, so you do not need to re-enter them.

> `index.html` contains **no project data, passwords, or tokens** and can be public; the actual data lives in your own private repository.

---

## 2. Self-hosted version (LAN server)

Good for **no-internet company networks** or when data must stay inside the intranet. One Python file, no packages, no system registry changes.

### Download

```bash
curl -LO https://raw.githubusercontent.com/stansu/team-pm-app/main/pm_server-v11.py
```

### Start

```bash
python3 pm_server-v11.py                    # default port 8765
python3 pm_server-v11.py 9000               # another port
python3 pm_server-v11.py --shared /srv/share  # expose a shared folder
python3 pm_server-v11.py --reset-admin      # reset PIN to 1234 / view pass to 8888
```

On Windows use `python` instead of `python3`. The server prints:

```
Local:    http://127.0.0.1:8765
LAN IP:   http://192.168.x.x:8765
Data file: .../project_data.json
```

### Use

- Open `http://127.0.0.1:8765` on your machine; colleagues open `http://<your LAN IP>:8765`.
- Viewing password defaults to **8888**; the system administrator PIN defaults to **1234** (change both in Settings after login).
- Data lives in `project_data.json` next to the script, with a daily snapshot in `backups/`.

### Let colleagues connect

- **Firewall:** Windows asks for access on first launch; on Linux (firewalld) run `sudo firewall-cmd --add-port=8765/tcp --permanent && sudo firewall-cmd --reload`.
- Colleagues must be on the **same LAN** (or a VPN); a phone hotspot usually works too.
- If the port is busy, the server automatically tries up to +20 ports and prints the actual one.

### Optional: two-way GitHub sync

To share one data set between the self-hosted and cloud versions:

1. Create a GitHub **Fine-grained token** limited to your private data repository with **Contents: Read and write**.
2. Start the self-hosted server → **System settings → Cloud sync (GitHub)** → enter owner, repo, branch, and token → save and test.
3. Local saves are pushed within about 1 second; cloud edits are pulled within about 10 seconds, with a backup snapshot first.

### Requirements

- **Python 3.8+**, standard library only — **no `pip install`**.
- Disk: the script is about 330 KB; data depends on project size.

---

## 3. Construction supervision daily reports (separate module)

The self-hosted version includes a separate daily-report module for site teams: labour, machinery, work items, materials, inspections, defects, and site photos.

- **Entry:** **📋 Supervision report** at the top right of the scheduling page, or `http://<server IP>:8765/report`.
- **Data:** `report_data.json` (separate from `project_data.json`), backed up daily to `backups/report_data_<date>.json`.
- **Permissions:** uses the same login and viewing password; read-only viewers can only read, and only the creator or project administrators can edit/delete a report.
- **Photos:** picked directly from the shared folder; not uploaded or stored in JSON, so sync stays fast.
- **Print:** print button outputs an A4 layout with headers, records, photos, and signature lines.
- **Quick fill:** **Copy from previous report** brings in the last labour, machinery, and work items.

Known limits: up to 40 photos per report, no direct phone camera upload, and no online approval workflow.

### Cloud daily report

A pure-frontend version writes to your private repository without a computer running:

- **URL:** <https://stansu.github.io/team-pm-app/report/>
- **First open:** paste the `PMGH:...` code or enter owner / repo / branch / token (same private data repository).
- **Data:** report body in `report_data.json`; photos in `reports/photos/<date>/<filename>.jpg`.
- **Photo compression:** 1024px / q0.6 (60–100 KB), 1280px / q0.7 (120–180 KB), or 1920px / q0.8 (250–450 KB).
- **Capacity estimate:** 10 standard photos/day ≈ 1.5 MB/day ≈ 30 MB/month. The JSON itself is small; photos dominate growth.
- **Notes:** convert iPhone HEIC to JPEG (or set camera format to Most Compatible); deleting a report does not delete its photos; the cloud and self-hosted versions use different data files and do not sync with each other.

---

## Security notes

- A Fine-grained Token needs only **one private repository** with `Contents: Read and write`.
- Tokens are stored only in your browser (cloud) or `github_sync.json` (self-hosted) — never in this public repository.
- If a token leaks, revoke it immediately at GitHub → Settings → Developer settings.
- `project_data.json` contains all project content; review it before sharing.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

21 unit tests cover date/time normalisation, PIN and view-password hashing, task and holiday normalisation, holiday interval merging/splitting, parent-cycle detection, and member/role migration. They do not start the HTTP server or need network access. CI runs on Python 3.12 in `.github/workflows/ci.yml`.

## Project structure

```
index.html              Cloud version (GitHub Pages)
pm_server-v11.py        Self-hosted server + APIs
report.html             Self-hosted daily report page (/report)
report/index.html       Cloud daily report (GitHub Pages)
tests/test_server.py    Unit tests for the server helpers
.github/workflows/ci.yml
```

## License

[MIT](LICENSE) — free to use, modify and distribute, including commercial and closed-source projects, as long as the copyright notice and license text are kept. No warranty.

## Versions

- `pm_server-v11.py` — self-hosted version (GitHub private-repo two-way sync, five time scales, holiday clipping, four-level permissions, dark theme).
- `report.html` — construction supervision daily-report page served by `pm_server-v11.py` at `/report`.
- `index.html` — cloud version (same features via GitHub API).
- `report/index.html` — cloud supervision daily report for GitHub Pages.
