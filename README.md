# Experoi STEM Academy

**An interactive STEM learning platform for Nursery to Grade 12.**

[![Open website](https://img.shields.io/badge/Website-Experoi_STEM_Academy-166c54?style=flat-square)](https://srtamij.github.io/experoi-STEM-Academy/)
![Curriculum](https://img.shields.io/badge/Curriculum-Nursery_to_Grade_12-3776ab?style=flat-square)
![Projects](https://img.shields.io/badge/Projects-70-ef9b34?style=flat-square)
![CAD](https://img.shields.io/badge/CAD-STEP%20%7C%20STL%20%7C%20OBJ-596d9b?style=flat-square)

[**Open the learning platform**](https://srtamij.github.io/experoi-STEM-Academy/) · [Repository](https://github.com/srtamij/experoi-STEM-Academy) · [Project engineering index](engineering/Project_Index.csv)

---

## Project overview

Experoi combines school-level science, technology, engineering and mathematics with hands-on electronics, robotics, programming and 3D design. The original, independently developed curriculum and project assets are organized into grade-wise lessons, quizzes and a searchable engineering catalogue.

### Learning resources

| Grade levels | Interactive lessons | STEM projects | 3D assemblies | STL parts |
| :---: | :---: | :---: | :---: | :---: |
| 15 | 45 | 70 | 70 | 476 |

## Platform features

| Learning module | Description |
| --- | --- |
| **Curriculum** | Nursery, LKG, UKG and Grades 1–12 learning pathways |
| **Project catalogue** | 70 projects with CAD-derived visuals, materials and implementation guides |
| **3D model viewer** | Rotate, zoom, explode and export OBJ viewing meshes |
| **Engineering downloads** | 70 ZIP packages with STEP, STL, reference images and applicable code |
| **Blockly studio** | Visual programming with Python code generation |
| **Python workspace** | Browser-based code execution and downloadable programs |
| **Assessment** | Formative quizzes, lesson completion and saved progress |
| **Student dashboard** | Grade-specific learning paths and personal completion records |
| **Teacher dashboard** | Demo classrooms locally; shared classrooms and assignments with optional backend |

45 projects include source-code examples, including one optional desktop plotter. Remaining basic mechanical and hardwired experiments do not require firmware.

## System architecture

```mermaid
flowchart TD
    A["Students and Teachers"] --> B["GitHub Pages Frontend"]
    B --> C["Curriculum and Quizzes"]
    B --> D["Blockly and Python"]
    B --> E["3D Viewer and Project Downloads"]
    B --> F["Local Browser Progress"]
    B -. Optional HTTPS API .-> G["Node.js Backend"]
    G --> H[("SQLite Database")]
    G --> I["Accounts, Classes and Assignments"]
```

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | HTML5, CSS3, JavaScript |
| Visual programming | Blockly 11.2.2 |
| Browser Python | Skulpt 1.2.0 |
| 3D | Custom CAD mesh viewer; STEP, STL and OBJ |
| Embedded programming | ESP32, MicroPython and desktop Python examples |
| Optional backend | Node.js and SQLite |
| Static hosting | GitHub Pages |

The frontend works without Hatchable credentials or an external CDN for the locally vendored coding tools. The internal configuration identifier `SPARKFORGE_CONFIG` remains unchanged for compatibility.

## Quick start

```bash
git clone https://github.com/srtamij/experoi-STEM-Academy.git
cd experoi-STEM-Academy
python -m http.server 8000 --directory docs
```

Open [http://localhost:8000/](http://localhost:8000/). For shared accounts and cross-device records, configure the optional backend as described below.

---

## A — Deploy a learning demo to GitHub Pages

**GitHub Pages is static hosting.** The site works immediately in local/demo mode without a backend. Real shared accounts, cross-device progress and multi-student classrooms need Option B.

1. Create an empty GitHub repository (for example `experoi-STEM-Academy`). Extract the downloaded bundle so `README.md`, `docs/`, `backend/` and `.github/` are in the repository root. Do not upload the ZIP itself as the only file.
2. Open a terminal in the extracted directory. If the repo is empty:

   ```bash
   git init
   git add .
   git commit -m "Launch Experoi STEM Academy"
   git branch -M main
   git remote add origin https://github.com/srtamij/experoi-STEM-Academy.git
   git push -u origin main
   ```

   If your existing repository contains files, clone it first, copy these folders into the clone, review changes, and commit; do not force-push. You can also use GitHub Desktop.

3. On GitHub open the repository → **Settings → Pages**. Select **Deploy from a branch**, then branch **main** and folder **/docs**, and click **Save**. Wait for Pages deployment to finish.
4. Open `https://srtamij.github.io/experoi-STEM-Academy/` (an account-root site uses the root URL). All asset URLs are relative, including Blockly, worker scripts, model data and project downloads. `docs/.nojekyll` is included.
5. Keep `docs/config.js` set to `apiBase: ""` to use demo mode. No credentials or backend setup needed.

Reference: https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site
GitHub Pages serves public assets; do not commit student records, database files, account secrets or personal data.

### Run locally (no backend)

Python 3 installed:

```bash
python -m http.server 8000 --directory docs
```

Open http://localhost:8000/. Do not double-click index.html with a file:// address; fetch and worker loading require HTTP(S). Modern Chromium, Firefox or Safari with DecompressionStream and Web Workers are supported; test your school's devices.

## B — Enable actual school accounts and classroom reports

Use the included standalone backend, either serving the entire website from one server or paired with GitHub Pages. Requires Node.js **22.13+ (24 LTS recommended)** and a persistent disk. The SQLite database is created automatically, and its location is excluded from Git.

### Local full-stack development

From the repository root, run one of these:

Linux/macOS:
```bash
SCHOOL_SIGNUP_KEY=local-school TEACHER_SIGNUP_KEY=local-teacher npm start
```

Windows PowerShell:
```powershell
$env:SCHOOL_SIGNUP_KEY="local-school"
$env:TEACHER_SIGNUP_KEY="local-teacher"
npm start
```

Open http://127.0.0.1:8080/. The backend serves `docs/` and supplies a same-origin config automatically. No npm install is required. Create a teacher account with both keys, and a separate student account with the school key. Teacher assigns an item and shares the random classroom code; the student joins from **My classroom**. Logout or use a different browser to switch accounts. The teacher can see the joined student's completion count and assessment scores.

### Deploy the backend for GitHub Pages

Deploy the included Dockerfile or run `npm start` on your own Node-capable VPS/container service. GitHub Pages itself cannot run server.mjs. Choose a service with a durable mounted disk; an ephemeral/serverless filesystem will lose SQLite data. This package does not provision or purchase a hosting service.

Set these variables in the **backend host environment** (not in frontend Git files):

| Variable | Suggested value / meaning |
|---|---|
| HOST | 0.0.0.0 |
| PORT | 8080, or host-assigned port |
| NODE_ENV | production (enforces both registration keys) |
| DB_PATH | /data/academy.sqlite on a persistent writable volume |
| ALLOWED_ORIGINS | https://srtamij.github.io (origin only; no repository path or trailing slash; comma-separated if needed) |
| SCHOOL_SIGNUP_KEY | random private registration code; share only with authorized learners |
| TEACHER_SIGNUP_KEY | different random code; share only with authorized teachers |

If deploying locally with Docker, create private values in a local env file based on `.env.example`, then:
```bash
docker build -t sparkforge-academy .
docker run --rm -p 8080:8080 --env-file .env -v sparkforge-data:/data sparkforge-academy
```

For real hosting, use TLS / HTTPS and persistent volume, firewall the database, set exact allowed browser origins, configure reverse proxy protections and backups. Keep one backend instance for SQLite unless you replace it with a shared database. A proxy should enforce request limits and rate limiting; the sample includes process-local login/registration rate limits.

Check `https://YOUR_BACKEND_HOST/api/health`. Then edit **docs/config.js** in GitHub:
```js
window.SPARKFORGE_CONFIG = { apiBase: "https://YOUR_BACKEND_HOST" };
```
Commit and push. The browser now uses the backend for accounts and shared classroom progress. Registration keys are supplied in the sign-up form, never added to config.js. The backend stores passwords using salted scrypt and hashed random session tokens; tokens in sessionStorage expire in 12 hours. Students cannot create or assign teacher classrooms. Teachers can see only progress for students who join their own classrooms; leaving removes that classroom access. Data is stored separately from the public Pages site.

**School rollout prerequisites:** this is a tested prototype, not a school-certified service. No email verification, password reset flows, centralized school roster/admin console, identity-provider integration, accessibility audit, security penetration test or privacy-policy/consent workflow is provided. Use nicknames, not student personal details. Review child privacy, consent, retention, deletion and backup policies, perform security review, and establish teacher key handling before enrolling real pupils. Quizzes are formative and self-reported (not tamper-resistant examinations).

## Repository layout

```
.github/workflows/checks.yml  # runs automated checks on push/PR
docs/                        # GitHub Pages publishing directory
  index.html                 # website shell
  theme.css                  # responsive UI
  app.js                     # dashboards, lessons, project and coding flows
  curriculum.js              # 15 levels and 45 lessons + project references
  viewer.js                  # CAD mesh viewer
  config.js, auth.js         # optional backend configuration/account client
  login.html                 # standalone login/registration page
  python-worker.js           # isolated, time-limited browser Python runtime
  catalogue.txt              # compressed catalogue and thumbnails
  details-0..6.txt           # compressed guides, manifests and code
  meshes-0..6.txt            # compressed positioned CAD meshes
  vendor/                    # Blockly, Skulpt, media, third-party licenses
  downloads/                 # 70 individual STEP/STL/code project ZIPs
backend/server.mjs            # Node.js HTTP and SQLite backend (optional)
engineering/                 # source CAD/code generators, index and Word report
tests/                        # API and asset tests
Dockerfile                    # backend container
package.json                  # npm scripts
.env.example                  # sample variable names, no production secrets
```

## Modifying project files

Project ZIPs are numbered 01–70. Download from a project page, or open `docs/downloads/<project>.zip`. For editing the engineering files in bulk, run:
```bash
python engineering/unpack_projects.py
```
This creates `engineering/projects/<project>/` folders. The parametric CAD Python generator in `engineering/source/build_models.py` uses CadQuery, NumPy and Matplotlib and can regenerate models. The curriculum and website catalogue contain original, independent educational reference content; they are not Innov8r or eduCOBOT proprietary materials. The web viewer exports a simplified OBJ mesh; download the project ZIP to get the actual STEP and individual STL concept geometries.

The website stores the catalogue and meshes as gzip+base64 JSON, generated from the original engineering files. See `engineering/ASSET_FORMAT.md` for the format and regeneration route. The original code examples may target ESP32-S3/MicroPython or desktop Python modules and need matching hardware/drivers. They are not the browser Python exercises.

## Available vs planned

| Capability | Release status |
|---|---|
| Grade paths, project details, 3D viewers, reference images, project ZIP downloads | Working static |
| Blockly, Python generation/execution, saved code | Working static, selected Python modules only |
| Quizzes, observations, device-local progress and demo classroom | Working static, single browser |
| Shared login, teacher/student permissions, account progress, assignment and class records | Optional backend implemented/tested |
| LED / threshold / PWM demonstration | Illustrative simulation only |
| ESP32 upload, BLE / Wi-Fi / MQTT live bridge, serial hardware | Not integrated |
| Circuit electrical solver, mechanical physics, robot digital twin | Not implemented |
| Real-time camera AI or full CPython/MicroPython hardware execution | Requires external environment |
| Hardware and print certification | Not performed |

## Verification

Run `npm test` at repository root (no dependencies to install). Checks cover catalogue/mesh completeness; project download presence; separate teacher/student permissions; assignment creation; class join/leave; saved progress; CORS; session logout. This GitHub edition was also tested in Chromium at a nested static URL and against the local standalone backend. See VALIDATION.md. The final site still needs verification on the actual GitHub Pages domain and backend after you deploy.

Blockly and Skulpt retain their upstream license notices in `docs/vendor/`. Choose an appropriate license for your own repository and project content before public redistribution. No user accounts or live student data from Hatchable are exported.
