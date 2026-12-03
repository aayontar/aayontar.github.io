# The Flame Front: how to make one issue

Run on the 1st and 16th of each month by a scheduled task. Owner: Prof. A. A. Yontar.
Top rule: **no wrong or misleading information.** Every fact must come from a page you opened in this run. If you cannot verify something, leave it out.

## 1. Set up
- Clone `aayontar/aayontar.github.io` (the public site). Issues live in `flamefront/NNN/` (3 digits). Next number = highest such folder + 1.
- The window is the 15 days before today (issue 1 covered November 2026). `date` = today, `period` = "D Month to D Month YYYY".
- `pip install --break-system-packages cantera matplotlib playwright` (playwright only for the visual check).

## 2. Research (WebSearch / WebFetch, English sources)
- **Lead story**: the biggest combustion development in the window: industry milestones (H2/NH3 turbines, engines, burners), major papers (Combustion and Flame, PROCI, Fuel, Applications in Energy and Combustion Science, Energy & Fuels, IJHE), Combustion Institute news, big projects. Open the primary source (press release, DOI page). Add a critical or opposing view when one exists.
- **2 stories** (one may be "In case you missed it" if slightly older), **3–5 scoreboard numbers** (each traceable to a source used in the issue), **0–3 briefs** (events, calls, awards with verified dates).
- **Transfer window: 3–6 PhD/MSc positions in combustion abroad** (outside Türkiye) with a deadline after the issue date or "rolling"/"not stated". Open each advert page and link the original (see Copyright and ethics). No expired adverts. Do not repeat positions from the previous issue unless the deadline is close (then mark "last call" in the title).
- Paraphrase; at most one short quote per source. Never invent quotes, numbers or authors.

## Copyright and ethics (hard rules: if one cannot be met, leave the item out)
- **Text**: write every item in your own words, short (lead ≤ 4 short paragraphs, story ≤ 90 words). No copied sentences from articles, abstracts or press releases; at most one quote under 15 words per source, in quotation marks, with attribution. Never rebuild an article's structure. Always link the original.
- **Paywalls**: use only what is public (abstract page, press release, DOI landing page). Never summarise paywalled full text, never link to pirate copies (Sci-Hub and the like).
- **Images**: no photos, logos, journal covers or figures from papers or press kits. The only picture is the figure our own script makes. Do not use a newspaper's name, logo or masthead; the sports-front-page look is a layout style only.
- **Names and brands**: company, product and journal names only to report facts. No "endorsed by", no implied partnership.
- **People**: report what researchers published or said in public; no personal details, no photos, no rumours. Positions: list only what the advert itself says; never copy a supervisor's personal email unless the advert gives it for applications.
- **Balance**: when a claim is contested (cost, emissions, "world first"), give the critical view too, with its source. Attribute claims ("the company says ..."), do not repeat them as fact.
- **Positions**: link the original advert (university, EURAXESS, Jobbnorge, jobs.ac.uk, the employer's own post on CFD Online). An aggregator (phdfinder, researchersjob) only if no original exists, and say so in the title, e.g. "(listing)".
- **Code**: write it yourself. Do not paste code from papers, GitHub or Stack Overflow. Credit the tools and data it uses in the docstring (Cantera; the mechanism and its authors). Use only mechanisms with a known public licence or a public release (GRI-Mech 3.0, the San Diego mechanism, mechanisms shipped with Cantera, or ones published as open supplementary data, cited). MIT licence line for our script.
- **Members' data**: never write any member's name or email into this repo, a commit, the issue or your summary. Members are handled only by the Apps Script.
- **AI and corrections**: keep the footer that says the issue is AI-assisted and approved by the editor. If an earlier issue had an error, add a one-line "Correction" brief.
- **No ads, no affiliate links, no tracking pixels.**

## 3. Code of the fortnight
- One simple, self-contained Python script tied to the lead story if possible (Cantera 3.x + NumPy + Matplotlib). Examples: ignition delay vs T, flame speed vs phi or pressure, equilibrium NO, Wobbe index, flammability limits, detonation CJ speed (SDToolbox-free, equilibrium-based), stoichiometry, counterflow extinction. Vary topics across issues (see earlier issues).
- File name `ffNNN_<topic>.py`, docstring with what/why/requirements/run/limits, MIT license line, `--selftest` that checks against a known literature value with a tolerance.
- **Run it here**: selftest must PASS and the full run must finish (< 5 min). Save the figure `ffNNN_<topic>.png` made by the script (serif font: Times New Roman first). Put the real numbers you got into `code.result` and `code.tested`.

## 4. Build and check
- Write `flamefront/NNN/issue.json` (same schema as `flamefront/001/issue.json`), put the script and its figure in the same folder, then from the site root run `python flamefront/tools/build_issue.py flamefront/NNN`. This writes `flamefront/NNN/index.html` and updates `flamefront/issues.json`.
- Screenshot at 1280 px and 400 px (headless Chromium) and look at both: nothing cut off, no overflow, figure visible.
- Re-open every URL in the issue once; drop any that fails.
- Keep it one page: lead body ≤ 4 short paragraphs, stories ≤ 90 words each.

## 5. Publish
- Change nothing else on the site. `git add flamefront/NNN flamefront/issues.json && git commit -m "Flame Front No. N" && git push` (to `main`). The page is public a minute later at https://aayontar.github.io/flamefront/NNN/.
- The Apps Script reads `flamefront/issues.json` at 09:00 Istanbul time and emails the owner a preview with an "Approve and send" button; members get the email only after he clicks it. **Never email members yourself.**
- Finish with a short summary in Turkish: headline, code topic and test result, number of positions, anything you left out and why.
