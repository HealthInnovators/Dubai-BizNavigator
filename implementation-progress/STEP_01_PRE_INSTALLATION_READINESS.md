# Step 01 · Backend pre-installation readiness

**READY WITH WARNINGS** · Windows 11 · 14 December 2026

The host can run the CI-selected Python through uv, and C: has about 24.0 GiB free against the plan’s estimated 1.5 GB. No confirmed blocker prevents the planned backend dependency installation. Available RAM was only 807 MiB, the selected interpreter lives in another project's temporary directory, and native Windows installation has not been exercised.

## Repository and prior reports

**PASS** — Branch `dev`, HEAD `ba54cecc32ac3526e04fe658d45bc33c9baad7a9`. The upstream synchronization commit is HEAD. Both tracked diff statistics were empty. Before this report, Git listed only the three untracked report directories below. No application source change or staged file appeared.

| Directory | Exists | Markdown files | State | Verification |
|---|---|---:|---|---|
| audit-reports/ | Yes | 11 including README | Tracked | PASS · unchanged relative to HEAD |
| upstream-analysis/ | Yes | 8 | Tracked | PASS · unchanged relative to HEAD |
| post-merge-verification/ | Yes | 9 | Untracked | PASS · present |
| requirements-audit/ | Yes | 15 | Untracked | PASS · present |
| development-environment/ | Yes | 9 | Untracked | PASS · present |

**UNVERIFIED** — Git has no content baseline for the 33 untracked files. None of the earlier reports was edited in this step.

## Software and resources

| Check | Result | Observation |
|---|---|---|
| Git | PASS | 2.53.0.windows.2 |
| Python and launcher | PASS | Host default 3.13.1. Launcher and uv inventories list CPython 3.13.1, 3.12.12 and 3.9.13. The restricted shell exposed only 3.9.13 via py. |
| uv | PASS | Host version 0.9.18. Offline discovery selects a working Windows x86-64 CPython 3.12.12. |
| Managed Python | WARNING | Managed-only query succeeded with no entries. The launcher lists 3.12 under Astral. Plain py -3.12 failed, while invoking uv’s selected executable returned Python 3.12.12. Its temporary location makes reuse dependent on that directory’s lifetime. |
| Node.js / npm | PASS / WARNING | v25.2.1 / 11.6.2. npm reported an unknown user configuration key, allow-scripts. Neither tool is needed for backend sync. |
| Docker / PostgreSQL / Redis | WARNING | No host PATH match for docker, psql, postgres, redis-server or redis-cli. No matching Windows services returned. Installation outside these discovery locations and services inside WSL are UNVERIFIED. |
| WSL | PASS | Host status returned Ubuntu as the default distribution and 2 as the default version. Sandbox access was denied. |
| Physical memory | WARNING | 7.79 GiB total, 807 MiB available at sampling. The installation plan estimates under 1 GB RAM. |
| Repository drive | PASS | 25,773,330,432 bytes free on C:. |
| CPU | PASS | Intel Core i5-11320H at 3.20 GHz, 8 logical processors visible. |
| GPU | PASS | GTX 1650, 4,096 MiB dedicated, 3,952 MiB free. Intel Iris Xe also reported, with 1 GiB adapter RAM. Free shared Intel GPU memory is UNVERIFIED. |
| TCP ports | PASS | No TCP listener on 3000, 3001, 5432, 6379, 8000 or 9000 at sampling. A future bind may depend on Windows port reservations or later listeners. |

## Installation prerequisites

- **PASS** — Manifest and lockfile both require Python 3.12 or 3.13. Ubuntu CI and the local plan both specify `uv sync --directory apps/backend --locked --python 3.12`. uv includes the default dev group, which contains pytest, pytest-asyncio, pytest-cov, Ruff, mypy and pre-commit. The plan enables that group through the default.
- **PASS** — `apps/backend/.venv` does not yet exist. This is the expected pre-installation state.
- **PASS** — No database server, Redis server, Docker daemon or GPU is required for dependency sync. The manifest selects psycopg’s binary distribution. PostgreSQL with the required extension is a later integration prerequisite.
- **WARNING** — CI runs on Ubuntu. The lockfile’s uvloop dependency excludes win32. Among packages inspected with source archives, the others listed a universal or Windows x64 wheel. This filename screen does not establish CPython 3.12 ABI compatibility for every artifact. A source fallback could require native build tools. Package download access, cache completeness, build success and Windows path-length behavior in the nested OneDrive checkout are **UNVERIFIED**. No installation or test was attempted.

## Effective ignore rules

**PASS** — Git matched nested .venv/, node_modules/, __pycache__/, .pytest_cache/, .mypy_cache/, .ruff_cache/ and .next/ paths.

**WARNING** — .env, .env.local, .env.*.local and *.env are covered. A tested .env.production path had no match. Coverage protection includes .coverage and htmlcov/ but leaves coverage.xml, .coverage.worker and frontend coverage/ unmatched.

## Next action

Wait for explicit Step 02 approval. At that point, check available memory again and confirm uv still selects the intended 3.12 interpreter before using the planned locked sync. The existing interpreter can run today. A stable managed installation would remove the dependency on another project's temporary directory.

## Diagnostic record

Commands below ran from the repository root. Each block gives its shell exit code and relevant output. Multi-command blocks have a single shell exit code unless an intermediate result was printed. The host inventory and interpreter confirmation ran outside the sandbox. The same commands can be run manually in host PowerShell, including the CIM and WSL probes denied in the restricted shell. For shared GPU memory, inspect Task Manager → Performance → GPU. User-specific paths and credential-bearing output are omitted or redacted.

```powershell
git branch --show-current
```

Exit 0.

```text
dev
```

```powershell
git status --short
```

Exit 0.

```text
?? development-environment/
?? post-merge-verification/
?? requirements-audit/
```

```powershell
git log -5 --oneline
```

Exit 0.

```text
ba54cec Merge commit '18debaf' into dev
edd4015 docs: add upstream comparative analysis
2d59cb0 docs: add comprehensive repository technical audit
18debaf fix(frontend): clarify organization vs business workspace onboarding UX
c1f53af feat(marketing): build Next.js marketing website with SEO, trust/legal pages, lead capture, and QA suite
```

```powershell
git diff --stat
```

Exit 0.

```text
undefined
```

```powershell
git diff --cached --stat
```

Exit 0.

```text
undefined
```

```powershell
git merge-base --is-ancestor ba54cec HEAD
```

Exit 0.

```text
undefined
```

```powershell
git rev-parse HEAD
```

Exit 0.

```text
ba54cecc32ac3526e04fe658d45bc33c9baad7a9
```

```powershell
git ls-files -co --exclude-standard -- audit-reports upstream-analysis post-merge-verification requirements-audit development-environment
```

Exit 0.

```text
development-environment/BASELINE_TEST_EXECUTION_PLAN.md
development-environment/DEPENDENCY_CLASSIFICATION.md
development-environment/ENVIRONMENT_SETUP_SUMMARY.md
development-environment/INSTALLATION_COMMANDS.md
development-environment/LOCAL_CONFIGURATION_PLAN.md
development-environment/NODE_ENVIRONMENT_PLAN.md
development-environment/PYTHON_ENVIRONMENT_PLAN.md
development-environment/SYSTEM_READINESS_REPORT.md
development-environment/TEST_REQUIREMENTS_MATRIX.md
post-merge-verification/CICD_SAFETY_REPORT.md
post-merge-verification/CONFIGURATION_CONSISTENCY_REPORT.md
post-merge-verification/DOCUMENTATION_CONSISTENCY_REPORT.md
post-merge-verification/GIT_INTEGRITY_REPORT.md
post-merge-verification/HISTORICAL_AUDIT_STATUS.md
post-merge-verification/LOCAL_ENVIRONMENT_ASSESSMENT.md
post-merge-verification/POST_MERGE_EXECUTIVE_SUMMARY.md
post-merge-verification/RECOMMENDED_NEXT_STEPS.md
post-merge-verification/REPOSITORY_STRUCTURE_REPORT.md
requirements-audit/ACCEPTANCE_CRITERIA_MATRIX.md
requirements-audit/ARCHITECTURE_DEVIATION_REPORT.md
requirements-audit/BRD_TRACEABILITY_MATRIX.md
requirements-audit/DETAILED_REQUIREMENTS_GAP_ANALYSIS.md
requirements-audit/DOCUMENT_CONTENT_DIFFERENCES.md
requirements-audit/END_TO_END_AI_WORKFLOW_AUDIT.md
requirements-audit/PRD_TRACEABILITY_MATRIX.md
requirements-audit/PRIORITIZED_REQUIREMENTS_BACKLOG.md
requirements-audit/REQUIREMENTS_AUDIT_EXECUTIVE_SUMMARY.md
requirements-audit/REQUIREMENTS_BASELINE_COMPARISON.md
requirements-audit/REQUIREMENTS_CONFLICTS.md
requirements-audit/REQUIREMENTS_TEST_COVERAGE_MATRIX.md
requirements-audit/SECURITY_AND_PRIVACY_REQUIREMENTS.md
requirements-audit/SRD_TRACEABILITY_MATRIX.md
requirements-audit/STAKEHOLDER_CLARIFICATION_QUESTIONS.md
audit-reports/ARCHITECTURE_AUDIT.md
audit-reports/CODE_QUALITY_AUDIT.md
audit-reports/DEPENDENCY_AUDIT.md
audit-reports/DEPLOYMENT_READINESS.md
audit-reports/FUNCTIONAL_ANALYSIS.md
audit-reports/MASTER_AUDIT_REPORT.md
audit-reports/README.md
audit-reports/REPOSITORY_ANALYSIS.md
audit-reports/SECURITY_AUDIT.md
audit-reports/system.md
audit-reports/verification.md
upstream-analysis/ARCHITECTURE_COMPARISON.md
upstream-analysis/BREAKING_CHANGES_AND_MIGRATION.md
upstream-analysis/COMMIT_BY_COMMIT_ANALYSIS.md
upstream-analysis/EXECUTIVE_SUMMARY.md
upstream-analysis/FEATURE_CHANGE_MATRIX.md
upstream-analysis/MERGE_READINESS_REPORT.md
upstream-analysis/ORIGINAL_AUDIT_REVALIDATION.md
upstream-analysis/UPSTREAM_CHANGE_ANALYSIS.md
```

```powershell
Get-ChildItem -Directory audit-reports,upstream-analysis,post-merge-verification,requirements-audit,development-environment -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name
```

Exit 0.

```text
undefined
```

```powershell
Get-Content apps/backend/pyproject.toml
```

Exit 0.

```text
[project]
name = "dubai-biznavigator-backend"
version = "0.1.0"
description = "Dubai BizNavigator Modular Monolith Backend"
readme = "README.md"
requires-python = ">=3.12,<3.14"
dependencies = [
    "fastapi>=0.135.0,<0.145.0",
    "uvicorn[standard]>=0.40.0,<1.0.0",
    "pydantic>=2.10.0,<3.0.0",
    "pydantic-settings>=2.10.0,<3.0.0",
    "sqlalchemy[asyncio]>=2.0.36,<3.0.0",
    "alembic>=1.14.0,<2.0.0",
    "psycopg[binary,pool]>=3.2.8,<4.0.0",
    "pgvector>=0.3.6,<1.0.0",
    "redis>=5.2.0,<9.0.0",
    "boto3>=1.35.0,<2.0.0",
    "httpx>=0.28.1,<1.0.0",
    "deepagents>=0.7.41,<0.8.0",
    "langgraph>=1.2.24,<2.0.0",
    "langgraph-checkpoint-postgres>=3.2.1,<4.0.0",
    "langchain>=1.5.2,<2.0.0",
    "langchain-core>=1.8.4,<2.0.0",
    "langchain-anthropic>=1.7.12,<2.0.0",
    "langchain-openai>=1.0.0,<2.0.0",
    "langfuse>=5.2.0,<6.0.0",
    "mem0ai>=2.2.1,<3.0.0",
    "nemoguardrails>=0.25.0,<0.26.0",
    "tavily-python>=0.8.5,<1.0.0",
    "pyjwt[crypto]>=2.10.0,<3.0.0",
    "pwdlib[argon2]>=0.2.1,<1.0.0",
    "structlog>=24.4.0,<26.0.0",
    "pypdf>=7.3.1",
    "python-docx>=1.2.0",
    "python-multipart>=0.0.34",
]

[dependency-groups]
dev = [
    "ruff>=0.15.0,<0.18.0",
    "mypy>=1.14.0,<2.0.0",
    "pytest>=8.3.0,<10.0.0",
    "pytest-asyncio>=0.24.0,<2.0.0",
    "pytest-cov>=6.0.0,<8.0.0",
    "pre-commit>=4.0.0,<5.0.0",
]


```

```powershell
rg -n 'python-version|uv sync|postgres|redis|ubuntu' .github/workflows
```

Exit 0.

```text
.github/workflows\deploy-production.yml:17:    runs-on: ubuntu-latest
.github/workflows\deploy-production.yml:47:    runs-on: ubuntu-latest
.github/workflows\ci.yml:24:    runs-on: ubuntu-latest
.github/workflows\ci.yml:31:      - run: uv sync --directory apps/backend --locked --python 3.12
.github/workflows\ci.yml:50:    runs-on: ubuntu-latest
.github/workflows\ci.yml:57:      - run: uv sync --directory apps/backend --locked --python 3.12
.github/workflows\ci.yml:73:    runs-on: ubuntu-latest
.github/workflows\ci.yml:80:      - run: uv sync --directory apps/backend --locked --python 3.12
```

```powershell
rg -n '3\.12|uv sync|disk|Windows|GB' development-environment/PYTHON_ENVIRONMENT_PLAN.md development-environment/INSTALLATION_COMMANDS.md
```

Exit 0.

```text
development-environment/PYTHON_ENVIRONMENT_PLAN.md:5:- `apps/backend/pyproject.toml` requires `>=3.12,<3.14` (CI uses **Python 3.12**).
development-environment/PYTHON_ENVIRONMENT_PLAN.md:6:- **Recommended**: Use `uv` to install **Python 3.12** in `uv`'s isolated toolchain (`uv python install 3.12`) and sync `apps/backend/.venv` using `uv.lock` (`uv sync --directory apps/backend --locked --python 3.12`).
development-environment/PYTHON_ENVIRONMENT_PLAN.md:9:## 2. Windows-Specific Notes
development-environment/PYTHON_ENVIRONMENT_PLAN.md:11:- `apps/backend/tests/conftest.py` already sets `asyncio.WindowsSelectorEventLoopPolicy()` on `win32` for `psycopg3` async pools.
development-environment/PYTHON_ENVIRONMENT_PLAN.md:12:- `nemoguardrails`, `mem0ai`, `deepagents`, and `langgraph` are pure-Python or wheel-distributed; `uv sync --locked` will resolve them into `apps/backend/.venv`.
development-environment/PYTHON_ENVIRONMENT_PLAN.md:13:- **8 GB RAM Constraint**: Run `ruff`, `mypy`, and `pytest` **sequentially** rather than concurrently.
development-environment/INSTALLATION_COMMANDS.md:4:- **Software**: `uv 0.9.18` (installed), Python `3.12` (managed by `uv`)
development-environment/INSTALLATION_COMMANDS.md:5:- **Est. Resources**: ~1.5 GB disk, < 1 GB RAM
development-environment/INSTALLATION_COMMANDS.md:8:uv python install 3.12
development-environment/INSTALLATION_COMMANDS.md:9:uv sync --directory apps/backend --locked --python 3.12
development-environment/INSTALLATION_COMMANDS.md:15:- **Est. Resources**: ~500 MB disk, ~1.5 GB RAM during `next build`
development-environment/INSTALLATION_COMMANDS.md:24:- **Est. Resources**: ~500 MB disk, ~1.5 GB RAM during `next build`
development-environment/INSTALLATION_COMMANDS.md:41:- Combines Plans A + B + C + D (`docker compose up --build -d`). **Not recommended on 8 GB RAM** alongside IDE + browser.
```

```powershell
Get-Content apps/backend/uv.lock -TotalCount 12
```

Exit 0.

```text
version = 1
revision = 3
requires-python = ">=3.12, <3.14"
resolution-markers = [
    "python_full_version >= '3.13'",
    "python_full_version < '3.13'",
]

[[package]]
name = "aiohappyeyeballs"
version = "2.7.1"
source = { registry = "https://pypi.org/simple" }
```

```powershell
Get-Item .venv,apps/backend/.venv,implementation-progress/STEP_01_PRE_INSTALLATION_READINESS.md -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
```

Exit 1.

```text
undefined
```

```powershell
git --version
```

Exit 0.

```text
git version 2.53.0.windows.2
```

```powershell
python --version
```

Exit 1.

```text
Command not found in restricted shell.
```

```powershell
where.exe python
```

Exit 1.

```text
INFO: Could not find files for the given pattern(s).
```

```powershell
py -0p
```

Exit 0.

```text
-V:3.9 *         C:\Program Files (x86)\Microsoft Visual Studio\Shared\Python39_64\python.exe
```

```powershell
uv --version
```

Exit 1.

```text
Command not found in restricted shell.
```

```powershell
uv python list --only-installed --offline
```

Exit 1.

```text
Command not found in restricted shell.
```

```powershell
uv python list --only-installed --managed-python --offline
```

Exit 1.

```text
Command not found in restricted shell.
```

```powershell
node --version
```

Exit 0.

```text
v25.2.1
```

```powershell
npm.cmd --version
```

Exit 0.

```text
npm warn Unknown user config "allow-scripts". This will stop working in the next major version of npm.
11.6.2
```

```powershell
docker --version
```

Exit 1.

```text
Command not found in restricted shell.
```

```powershell
wsl.exe --status
```

Exit 1.

```text
Access is denied.
Error code: Wsl/EnumerateDistros/Service/E_ACCESSDENIED
```

```powershell
Get-Command psql,postgres,redis-server,redis-cli -ErrorAction SilentlyContinue | Select-Object Name,Version
```

Exit 1.

```text
(no matches)
```

```powershell
Get-Service -Name '*postgres*','*redis*','*docker*' | Select-Object Name,Status
```

Exit 0.

```text
undefined
```

```powershell
Get-CimInstance Win32_OperatingSystem -ErrorAction Stop | Select-Object TotalVisibleMemorySize,FreePhysicalMemory
```

Exit 1.

```text
Access denied (HRESULT 0x80041003).
```

```powershell
Get-CimInstance Win32_Processor -ErrorAction Stop | Select-Object Name,NumberOfLogicalProcessors
```

Exit 1.

```text
Access denied (HRESULT 0x80041003).
```

```powershell
Get-CimInstance Win32_VideoController -ErrorAction Stop | Select-Object Name,AdapterRAM
```

Exit 1.

```text
Access denied (HRESULT 0x80041003).
```

```powershell
nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv
```

Exit 0.

```text
name, memory.total [MiB], memory.free [MiB]
NVIDIA GeForce GTX 1650, 4096 MiB, 3952 MiB
```

```powershell
[IO.DriveInfo]::new((Get-Location).Drive.Root) | Select-Object Name,AvailableFreeSpace
```

Exit 0.

```text
Name AvailableFreeSpace
---- ------------------
C:\         25773330432
```

```powershell
[System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners() | Where-Object Port -in 3000,3001,5432,6379,8000,9000 | Select-Object -Unique Port
```

Exit 0.

```text
undefined
```

```powershell
git check-ignore -v -- apps/backend/.venv/x apps/web/node_modules/x apps/backend/__pycache__/x apps/backend/.pytest_cache/x apps/backend/.mypy_cache/x apps/backend/.ruff_cache/x apps/web/.next/x .env apps/backend/.env.local apps/backend/.env.production apps/backend/.coverage apps/backend/coverage.xml apps/backend/htmlcov/index.html apps/web/coverage/index.html
```

Exit 0.

```text
.gitignore:14:.venv/	apps/backend/.venv/x
.gitignore:26:node_modules/	apps/web/node_modules/x
.gitignore:11:__pycache__/	apps/backend/__pycache__/x
.gitignore:16:.pytest_cache/	apps/backend/.pytest_cache/x
.gitignore:18:.mypy_cache/	apps/backend/.mypy_cache/x
.gitignore:17:.ruff_cache/	apps/backend/.ruff_cache/x
.gitignore:27:.next/	apps/web/.next/x
.gitignore:8:*.env	.env
.gitignore:6:.env.local	apps/backend/.env.local
.gitignore:19:.coverage	apps/backend/.coverage
.gitignore:20:htmlcov/	apps/backend/htmlcov/index.html
```

```powershell
Test-Path -LiteralPath apps/backend/.venv
```

Exit 0.

```text
False
```

```powershell
git status --short -uall --ignored -- audit-reports upstream-analysis post-merge-verification requirements-audit development-environment
```

Exit 0.

```text
?? development-environment/BASELINE_TEST_EXECUTION_PLAN.md
?? development-environment/DEPENDENCY_CLASSIFICATION.md
?? development-environment/ENVIRONMENT_SETUP_SUMMARY.md
?? development-environment/INSTALLATION_COMMANDS.md
?? development-environment/LOCAL_CONFIGURATION_PLAN.md
?? development-environment/NODE_ENVIRONMENT_PLAN.md
?? development-environment/PYTHON_ENVIRONMENT_PLAN.md
?? development-environment/SYSTEM_READINESS_REPORT.md
?? development-environment/TEST_REQUIREMENTS_MATRIX.md
?? post-merge-verification/CICD_SAFETY_REPORT.md
?? post-merge-verification/CONFIGURATION_CONSISTENCY_REPORT.md
?? post-merge-verification/DOCUMENTATION_CONSISTENCY_REPORT.md
?? post-merge-verification/GIT_INTEGRITY_REPORT.md
?? post-merge-verification/HISTORICAL_AUDIT_STATUS.md
?? post-merge-verification/LOCAL_ENVIRONMENT_ASSESSMENT.md
?? post-merge-verification/POST_MERGE_EXECUTIVE_SUMMARY.md
?? post-merge-verification/RECOMMENDED_NEXT_STEPS.md
?? post-merge-verification/REPOSITORY_STRUCTURE_REPORT.md
?? requirements-audit/ACCEPTANCE_CRITERIA_MATRIX.md
?? requirements-audit/ARCHITECTURE_DEVIATION_REPORT.md
?? requirements-audit/BRD_TRACEABILITY_MATRIX.md
?? requirements-audit/DETAILED_REQUIREMENTS_GAP_ANALYSIS.md
?? requirements-audit/DOCUMENT_CONTENT_DIFFERENCES.md
?? requirements-audit/END_TO_END_AI_WORKFLOW_AUDIT.md
?? requirements-audit/PRD_TRACEABILITY_MATRIX.md
?? requirements-audit/PRIORITIZED_REQUIREMENTS_BACKLOG.md
?? requirements-audit/REQUIREMENTS_AUDIT_EXECUTIVE_SUMMARY.md
?? requirements-audit/REQUIREMENTS_BASELINE_COMPARISON.md
?? requirements-audit/REQUIREMENTS_CONFLICTS.md
?? requirements-audit/REQUIREMENTS_TEST_COVERAGE_MATRIX.md
?? requirements-audit/SECURITY_AND_PRIVACY_REQUIREMENTS.md
?? requirements-audit/SRD_TRACEABILITY_MATRIX.md
?? requirements-audit/STAKEHOLDER_CLARIFICATION_QUESTIONS.md
```

```powershell
py -3.9 --version
```

Exit 0.

```text
Python 3.9.13
```

```powershell
Get-Item "$env:USERPROFILE\.local\bin\uv.exe","$env:USERPROFILE\.cargo\bin\uv.exe","$env:APPDATA\uv\python","$env:LOCALAPPDATA\Programs\Python" -ErrorAction Continue | Select-Object Name
```

Exit 1.

```text
Candidate uv paths not found. Access denied for per-user Programs\Python.
```

```powershell
Add-Type -AssemblyName Microsoft.VisualBasic; $pc = New-Object Microsoft.VisualBasic.Devices.ComputerInfo; $pc | Select-Object TotalPhysicalMemory,AvailablePhysicalMemory
```

Exit 0.

```text
TotalPhysicalMemory AvailablePhysicalMemory
------------------- -----------------------
         8362713088               846245888
```

```powershell
(Get-ItemProperty 'HKLM:\HARDWARE\DESCRIPTION\System\CentralProcessor\0').ProcessorNameString; [Environment]::ProcessorCount
```

Exit 0.

```text
11th Gen Intel(R) Core(TM) i5-11320H @ 3.20GHz
8
```

```powershell
Get-Content .gitignore
```

Exit 0.

```text
# Third-party read-only reference repositories
reference_repos/

# Environment & Secrets
.env
.env.local
.env.*.local
*.env

# Python
__pycache__/
*.py[cod]
*.egg-info/
.venv/
venv/
.pytest_cache/
.ruff_cache/
.mypy_cache/
.coverage
htmlcov/

# Node / Next.js Frontend
apps/frontend/node_modules/
apps/frontend/.next/
apps/frontend/out/
node_modules/
.next/
dist/
npm-debug.log*

# OS / Editor
.DS_Store
Thumbs.db
```

```powershell
rg -n 'uv.exe|uv tool|Python 3\.|WinGet|\.local' development-environment/SYSTEM_READINESS_REPORT.md
```

Exit 1.

```text
undefined
```

```powershell
py -3.9 -c "import re,pathlib; s=pathlib.Path('apps/backend/uv.lock').read_text('utf-8'); print([(re.search(r'(?m)^name = (.+)',p)[1], 'source only' if 'wheels = [' not in p else 'platform-specific') for p in s.split('[[package]]')[1:] if 'sdist = ' in p and not re.search(r'(any|win_amd64)\.whl',p)])"
```

Exit 0.

```text
[('"uvloop"', 'platform-specific')]
```

```powershell
Get-Command python,py,uv,node,npm.cmd,docker,psql,postgres,redis-cli,redis-server -ErrorAction SilentlyContinue | Select-Object Name,Version
py -0p
if (Get-Command python -ErrorAction SilentlyContinue) { python --version }
if (Get-Command uv -ErrorAction SilentlyContinue) { uv --version; uv python list --only-installed --offline; uv python list --only-installed --managed-python --offline }
wsl.exe --status
exit $LASTEXITCODE
```

Exit 0.

```text
-V:3.13 *        C:\Users\[user]\AppData\Local\Programs\Python\Python313\python.exe
 -V:3.9           C:\Program Files (x86)\Microsoft Visual Studio\Shared\Python39_64\python.exe
 -V:Astral/CPython3.12.12 [project-temp]\ci-py312\python\cpython-3.12.12-windows-x86_64-none\python.exe
Python 3.13.1
uv 0.9.18 (0cee76417 2025-12-16)
cpython-3.13.1-windows-x86_64-none     C:\Users\[user]\AppData\Local\Programs\Python\Python313\python.exe
cpython-3.12.12-windows-x86_64-none    [project-temp]\ci-py312\python\cpython-3.12.12-windows-x86_64-none\python.exe
cpython-3.9.13-windows-x86_64-none     C:\Program Files (x86)\Microsoft Visual Studio\Shared\Python39_64\python.exe
Default Distribution: Ubuntu
Default Version: 2
```

```powershell
py -3.12 --version
uv python find --offline 3.12
uv python list --only-installed --managed-python --offline
"Managed list exit $LASTEXITCODE"
foreach ($n in 'docker','psql','postgres','redis-server','redis-cli') { "$n visible: $([bool](Get-Command $n -ErrorAction SilentlyContinue))" }
Get-Service -Name '*postgres*','*redis*','*docker*' | Select-Object Name,Status | Out-String
Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | Out-String
```

Exit 0.

```text
No suitable Python runtime found
Pass --list (-0) to see all detected environments on your machine
or set environment variable PYLAUNCHER_ALLOW_INSTALL to use winget
or open the Microsoft Store to the requested version.
[project-temp]\ci-py312\python\cpython-3.12.12-windows-x86_64-none\python.exe
Managed list exit 0
docker visible: False
psql visible: False
postgres visible: False
redis-server visible: False
redis-cli visible: False


Name                         AdapterRAM
----                         ----------
Intel(R) Iris(R) Xe Graphics 1073741824
NVIDIA GeForce GTX 1650      4293918720
```

```powershell
$p = uv python find --offline 3.12
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $p -I -B --version
exit $LASTEXITCODE
```

Exit 0.

```text
Python 3.12.12
```

```powershell
rg -n 'name = ""uvloop""|name = .uvloop., marker' apps/backend/uv.lock
```

Exit 0.

```text
3127:    { name = "uvloop", marker = "platform_python_implementation != 'PyPy' and sys_platform != 'cygwin' and sys_platform != 'win32'" },
3133:name = "uvloop"
```

```powershell
git check-ignore -v -- apps/frontend/coverage/index.html apps/frontend/.env.production apps/backend/.coverage.worker apps/backend/.env.development.local
```

Exit 0.

```text
.gitignore:7:.env.*.local	apps/backend/.env.development.local
```

```powershell
git ls-files -- audit-reports upstream-analysis | Group-Object { ($_ -split '/')[0] } | Select-Object Name,Count
```

Exit 0.

```text
Name              Count
----              -----
audit-reports        11
upstream-analysis     8
```
