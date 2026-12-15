# BAITESHWOR-4 JANAAWAZ

**समस्या देखाऔँ, समाधान खोजौँ।** / *Show the problem, find the solution.*

A civic issue-reporting platform for **Baiteshwor Rural Municipality, Ward 4 (Dolakha, Nepal)**, created on the initiative of
**Binod Kumar Dahal** (Chairperson, Rastriya Swatantra Party, Baiteshwor-4). The site says so openly (footer, About, FAQ,
candidate page) and states that it is not an official government website.
Citizens report problems with photos or video and an (optional) place name. Moderators verify them. Verified issues become
public, representatives respond in one fixed format, work progress is posted, and the reporter confirms the fix.

Nepali is the primary language with an English switcher. Built with Django, SQLite (PostgreSQL-ready), Leaflet /
OpenStreetMap, Chart.js and vanilla JavaScript. Mobile-first, dark mode, keyboard accessible, reduced-motion aware.

---

## Quick start (macOS / Linux)

```bash
cd baiteshwor_janaawaz
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env            # optional in development
python3 manage.py migrate
python3 manage.py seed_data     # categories, toles, FAQs + clearly labelled demo data
python3 manage.py createsuperuser
python3 manage.py runserver
```

Open <http://127.0.0.1:8000>.

Windows (PowerShell): `python -m venv venv; venv\Scripts\activate` then the same `pip` / `manage.py` commands.

### Demo logins (created by `seed_data`, development only)

| Role | Username | Password | Where |
|---|---|---|---|
| Moderator | `moderator` | `moderator123` | `/staff/` review queue |
| Representative | `rep_demo` | `rep12345` | `/representative/dashboard/` |
| Citizen | `citizen` | `citizen123` | `/dashboard/` |

Delete these users (or change passwords) before any real deployment.
`python3 manage.py seed_data --reset` recreates the demo issues; `--no-demo` loads only categories, toles and FAQs.
All demo issues are flagged `is_demo` and show a **Demo** label. Remove them from the admin (filter by "is demo").

## Using it

| Who | What they do |
|---|---|
| **Anyone** | Report in a 4-step wizard (category → details & place → photos → contact). No account and **no map picking**: the tole is optional, chosen from the list *or typed freely*. Send suggestions, feedback, advice or good wishes on `/candidate/`. Browse verified issues, map, statistics. Track a report with *tracking code + phone*. |
| **Citizen (account)** | Dashboard, all own reports, notifications, confirm or dispute a fix, answer "needs information" requests. |
| **Moderator** (`is_staff`) | `/staff/`: queue, verify / request info / reject / merge duplicates / priority / internal notes, flags, audit log, shareable issue card. |
| **Representative** | Verified by an admin. Posts a structured response (response, proposed action, timeline) and progress updates with media. |
| **Admin** | `/admin/`: categories, **toles (add them here)**, FAQs, users, representatives, the **candidate profile** (text, photo, highlights, life-journey milestones) and suggestions. |

### Issue lifecycle

```
SUBMITTED ──► VERIFIED ──► ACKNOWLEDGED ──► IN_PROGRESS ──► RESOLVED ──► CLOSED
    │  ▲                                          ▲             │ (reporter disputes)
    │  └─ NEEDS_INFO (reporter replies)           └─────────────┘
    ├──► REJECTED
    └──► DUPLICATE (merged into another report)
```

* Only `VERIFIED` and later statuses are public (and only if `is_public` is on).
* `RESOLVED` **requires an "after" photo/video**.
* Tracking codes look like `BJ-4-0042`. Public slugs look like `road-problem-baiteshwor-4-a1b2c3`.

## Privacy and safety built in

* Phone and email are **never** rendered on public pages or in the public JSON API (covered by tests).
* "Hide my name" shows the reporter as *Anonymous reporter* publicly; moderators still see the details.
* Uploads are checked by extension, size **and file signature**; images must open in Pillow. Images are re-encoded,
  which **removes EXIF/GPS**, resized to max 1600 px, and a thumbnail is generated.
* CSRF on every form, honeypot field on the report form, per-IP rate limits on report / track / login / register /
  contact / flag, open-redirect protection on language switch and login.
* Every moderation action is written to an **audit log**.
* Suggestions sent to the candidate are never shown publicly; moderators read them in `/staff/suggestions/`.
* Representatives are listed alphabetically. There are no scores, rankings or comparisons anywhere.
* Production mode (`DEBUG=False`) enables secure cookies, HSTS, SSL redirect and refuses to start without a `SECRET_KEY`.

## Configuration (`.env`)

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | **Required** when `DEBUG=False`. Generate: `python3 -c "import secrets;print(secrets.token_urlsafe(50))"` |
| `DEBUG` | `True` for development, `False` in production |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Comma-separated hosts / origins (`https://your-domain`) |
| `SITE_URL` | Used in emails, OG tags and sitemap |
| `MAP_TILE_URL`, `MAP_TILE_ATTRIBUTION` | Map tile source for the interactive maps. Defaults to OpenStreetMap; set a tile provider for heavy traffic |
| `MAP_EMBED_URL` | Google Maps embed URL for the reference map on the home and about pages (defaults to Baiteshwor) |
| `DATABASE_URL` | Empty = SQLite. PostgreSQL: `postgres://user:pass@host:5432/janaawaz` (`pip install "psycopg[binary]"`) |
| `EMAIL_HOST` … | Empty = emails print in the terminal. Set SMTP details to send real email |

Ward defaults (province, district, municipality, ward number, **map centre**) live in `WARD_DEFAULTS` in
`config/settings.py`. **The map centre (27.6352, 86.0881) comes from the Google Maps embed of Baiteshwor**; fine-tune it if you need to, and replace the sample toles in the
admin (Issues → Toles) with the real ones.

## Project layout

```
config/            settings, urls, wsgi/asgi
core/              home, statistics, static pages, FAQ, contact, language switch, SEO endpoints, seed_data command
accounts/          registration, login, profile
issues/            models, validators, services (workflow), report wizard, listing, detail, map, JSON API
candidate/         candidate profile page (admin-editable), suggestion form, staff inbox
representatives/   directory, response desk
notifications/     in-app + email notifications
dashboard/         citizen dashboard, staff/moderator tools
templates/  static/css  static/js  static/images
```

Business rules live in `issues/services.py` (status changes, duplicate detection, media processing) so views stay thin
and a future REST API can reuse them. Read-only JSON endpoints already exist:
`/api/issues/`, `/api/issues/<id>/`, `/api/map-data/`, `/api/categories/`, `/api/statistics/`, `/api/duplicates/`.

## Tests

```bash
python3 manage.py test
```

116 tests cover registration and login, report creation and validation, media validation, EXIF stripping, anonymous
privacy, visibility rules, tracking, the verification workflow, resolution rules, citizen confirm/dispute, representative
responses, permissions, search, filters, pagination, notifications, flags, rate limits and CSRF.

## Deployment notes

1. Set `DEBUG=False`, a real `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SITE_URL`, and a PostgreSQL `DATABASE_URL`.
2. `pip install gunicorn "psycopg[binary]"`, then `python3 manage.py collectstatic --noinput` and `python3 manage.py migrate`.
3. Run behind HTTPS: `gunicorn config.wsgi:application`. Static files are served by WhiteNoise.
4. **Uploaded media is not served by Django when `DEBUG=False`.** Serve `MEDIA_ROOT` with nginx / your host, or move to
   object storage (S3-compatible) via `django-storages`.
5. Use a shared cache (Redis / database) if you run more than one worker so rate limits are shared.
6. Back up the database and `media/`. Consider antivirus scanning of uploads and video transcoding for larger sites.
7. `python3 manage.py check --deploy` should report only the optional HSTS-preload note.

## External services

Map tiles (OpenStreetMap), Leaflet, Chart.js, Tabler icons and Google Fonts load from public CDNs, so the browser
needs internet access. Address search uses the public Nominatim service (light use only, per its policy). For heavy
traffic use your own tile/geocoding provider.

## Places, toles and the maps

* Reporters never have to pick a point on a map. They may choose a **tole from the list** (add toles in the admin:
  *Issues → Toles*), **type their own** place name, add a landmark, or leave all three empty.
* Typed places are stored in `tole_text`. Moderators can later set the proper Tole in the admin (the review page has a link).
* The public map and the home map still work: an issue is placed at its own point if it has one, otherwise at its tole's
  point (give each tole a latitude/longitude in the admin). Issues with neither are simply not drawn.

## Logo

`static/images/site-logo.png` is the site logo (the file you supplied, background made transparent). Favicons and the social
preview are generated from it. To change the logo, replace that file and `icon-192.png`, `icon-512.png`, `favicon.png`, `og-image.png`.
**The supplied image is Nepal's national emblem.** Using a state emblem on a political initiative's website can create the
impression of an official government site and may be restricted by law, so check with the Election Commission / a lawyer,
or switch to the municipality's own logo.

## Things to review before going live

* The candidate page text (`candidate/defaults.py`, editable in the admin) was written from facts supplied by the campaign.
  Verify every claim (for example *7,000+ trained*, *19 years*, *first to bring internet to Baiteshwor*) and be ready to show proof.
* Check Nepal's election code of conduct for rules on campaign websites, photos, silence periods and disclosure.

* The privacy policy and terms pages are **starter text**: have them reviewed for your organisation and Nepali law.
* Replace demo data, demo users and the placeholder toles.
* Decide who is a moderator (`is_staff` users) and verify representatives in the admin.
* SMS notifications are not included; `notifications/services.py` is the place to add them.

## Ideas for later

Offline-capable PWA (a service-worker stub and manifest already exist), SMS/WhatsApp alerts, REST write API,
video thumbnails/transcoding, B.S. date pickers, per-tole subscriptions, CSV/PDF exports for ward reports.

---

## Citizen services (v2)

New `civic` app, all managed in the admin under **नागरिक सेवा / Citizen services**. Load starter content with
`python3 manage.py seed_civic` (also run by `seed_data`).

| Page | What it does |
|---|---|
| Home hero | Plays the drone video full-screen, muted, on loop. Put the MP4 at `static/video/drone.mp4` **or** upload it in *Hero video*. Without a file it shows the aerial photo with a slow drift. The **ड्रोन भिडियो हेर्नुहोस्** button opens the Facebook reel with sound. (Facebook does not allow its videos to autoplay inside other websites, so the file is needed for the autoplay background.) |
| `/emergency/` | Tap-to-call directory: police, hospitals, ambulance, fire, disaster, chairs and mayors of all Dolakha municipalities, offices, utilities. National short codes are active; district and local rows are seeded **inactive with no number**. Fill the real number, tick *active*, and use the action "Mark as verified today". Contacts without a number are never shown. |
| `/jobs/` | Vacancies and government programmes. Apply on the site (CV optional), on another website, or in person. One application per phone per job. |
| `/training/` | AI, content creation, video editing, photo editing, technical and non-technical courses. Online registration, seats left, placement note, applicant status up to *Placed in a job*. |
| `/budget/` | Income by source and fiscal year, projects with contractor, procurement method, contract amount, deadline, handover, spending vs physical progress, expense ledger with bills. Automatic public warnings: over budget, past deadline, "done" but progress < 100 %, spending far ahead of work. **Raise your voice** form on every project. Answers marked *Answered* are published without the person's name or phone. |
| `/ideas/` | Public suggestion board. New ideas wait for review, then anyone can support them once. Team responses and status (considering, planned, done) are public. |

Jobs, budget and ideas seeded by `seed_civic` are demo data (`is_demo`, shown with a "Demo" label);
`seed_civic --reset` recreates them and `--no-demo` skips them.

### Drone media (v3)

* `static/video/drone.mp4` (720p) and `drone-480.mp4` (phones): a 30-second silent loop of the best shots from
  *Baiteshwor4_Mainapokhari_Bazar_FINAL_UPLOAD*, used as the home-page background.
* `static/video/baiteshwor-film.mp4`: the full 3-minute film with sound, played by the "Watch the drone video" button
  (no Facebook needed). `drone-poster.jpg` shows while the video loads.
* `static/images/village/*.jpg`: 12 aerial stills from the raw 4K clips (`-sm.jpg` = 640 px thumbnails), shown in the
  "Our Baiteshwor, from the sky" section, the ward showcase and the page banners. Captions live in `civic/gallery.py`.
* For a real server, these files are served by WhiteNoise after `collectstatic`. For heavy traffic, move the videos to a CDN.
