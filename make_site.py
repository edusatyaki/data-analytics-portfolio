"""Build docs/ (the portfolio site) from the executed notebooks, so site text and notebook text cannot differ."""
import glob, html, json, re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).parent
REPO = "https://github.com/edusatyaki/data-analytics-portfolio"
SITE = "https://edusatyaki.github.io/data-analytics-portfolio"
KAGGLE = json.loads((ROOT / "kaggle.json").read_text())
KP = json.loads((ROOT / "kaggle_profile.json").read_text())  # other Kaggle work and badges, copied from the public profile
KURL = "https://www.kaggle.com"
RESUME = "https://edusatyaki.github.io/Resume/"
# Work history and skills follow the resume of 9 December 2026. Change them there first.
JOBS = [
 ("Product Analyst", "Newton School of Technology", "2025 to now", ["Designed the reporting dataset and 12 reports on portal usage, completion and assessment results. The team used them to decide which content gaps to fix first, and completion rose by 35%.", "Turn requests from academic and engineering teams into priorities, after checking usage and drop-off data."]),
 ("System Engineer (Data)", "TCS BaNCS, for AXA Mexico and AXA Gulf", "March 2025 to July 2025", ["Built and maintained 15 custom reports for two insurance clients, writing and tuning SQL and PL/SQL on Oracle.", "Developed tested, documented dbt models on Snowflake and BigQuery in bronze, silver and gold layers, with Apache Superset dashboards on top.", "Traced failed report jobs and data errors in production to their cause and fixed them."]),
 ("Product Engineer", "TCS iON Ed-Games Hub", "October 2023 to February 2025", ["Built the SQL pipeline behind 6 live dashboards, covering more than 5,800 games and 100 virtual labs.", "Defined the progress, completion and engagement metrics used on all of them."]),
 ("Product Engineer", "TCS iON Digital Campus", "July 2021 to September 2023", ["Built 27 custom SQL reports on academic, attendance and feedback data.", "Led the Arabic version of the whole product."]),
 ("XShare, side project", "Interview and opportunities platform", "2026 to now", ["Designed the data platform and an ETL pipeline of 6 scrapers that loads more than 100,000 records into MongoDB and PostgreSQL, with counts and errors logged on every run."]),
]
SKILLS = [
 ("SQL and modelling", "Window functions, CTEs, PL/SQL, query tuning, dbt, star and snowflake schemas, medallion architecture"),
 ("Dashboards", "Apache Superset, Power BI, Tableau, Looker Studio, Excel"),
 ("Data platforms", "Snowflake, BigQuery, PostgreSQL, Oracle, MySQL, MongoDB"),
 ("Pipelines and quality", "ETL and ELT, job scheduling, REST APIs, data validation, monitoring"),
 ("Python and tools", "Pandas, NumPy, Matplotlib, Seaborn, Git, Jenkins, Postman"),
 ("AI and LLMs", "RAG pipelines, LangChain, LangGraph, MCP, Claude Code"),
]
M = {n: json.loads((ROOT / f"build/{n}/metrics.json").read_text()) for n in [f"{i:02d}" for i in range(1, 14)]}

# number: (card title, card line, tools, filter groups, card chart)
P = {
 "01": ("India air quality", "Which cities need action first, and how much of the national improvement is real.", "Python, statistical tests", "stats time", "ranking"),
 "02": ("US hospital admissions", "Nothing explains the bill, and 4,966 hidden duplicates nearly created a false finding.", "Python, statistical tests", "stats", "bills"),
 "03": ("India CPI inflation", "Most of the rise since October 2025 comes from last year's low base.", "Python, time series", "finance time", "trend"),
 "04": ("IT spend variance", "The 48% Infrastructure overspend was a savings target nobody owned.", "Python, variance analysis", "finance", "bridge"),
 "05": ("Olist delivery and reviews", "Late orders get bad reviews 62% of the time. The carrier leg is where the days go.", "Python, logistic regression", "stats", "dose"),
 "06": ("Retail store in SQL", "Revenue has been flat for three years, and a VIP programme will not fix it.", "SQL, DuckDB", "sql", "growth"),
 "07": ("Olist growth and retention", "Sales grew 2.4 times while only 3.1% of customers ever came back.", "SQL, cohort analysis", "sql", "growth"),
 "08": ("COVID-19 in waves", "The wave with the most cases was not the one with the most deaths.", "Python, time series", "time", "waves"),
 "09": ("PhonePe digital payments", "Payments are up 29% in number and down 7% in size.", "Python, market analysis", "finance time", "growth"),
 "10": ("Loan default segments", "Five yes-or-no questions separate a 4% default rate from a 52% one.", "Python, segmentation", "stats ml finance", "flags"),
 "11": ("Pro Kabaddi League", "Tackling goes with winning more than raiding does.", "Python, regression", "stats", "skills"),
 "12": ("Superstore profit", "Discounts above 20% lose $135k, and a cap pays even if those sales vanish.", "Python, scenario model", "finance", "bands"),
 "13": ("Credit risk model", "A default model with a cost-based cut-off, and tested letters to applicants.", "Python, scikit-learn, LLM checks", "ml finance", "cliff"),
}
FILTERS = [("all", "All 13"), ("sql", "SQL"), ("stats", "Statistical testing"), ("ml", "Machine learning"), ("finance", "Finance"), ("time", "Time series")]
WRONG = [
 ("Infrastructure is 48% over its IT budget.", f"On real cost lines it is {M['04']['infra_like']:.0f}% over. The rest is an unassigned savings target sitting in the plan.", "04"),
 ("Average AQI in Indian cities fell 30% in four years.", f"On the same cities measured every year it fell {M['01']['panel_drop']:.0f}%. Cleaner cities joined the average.", "01"),
 ("Hospital bills differ by medical condition (p = 0.047).", "They do not (p = 0.15) once 4,966 near-duplicate records are removed.", "02"),
 ("Online sales more than doubled, so the business is healthy.", "Only 3.1% of customers ordered again, and growth had stopped by mid 2018.", "07"),
]

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)

def summary(path):
    nb = json.loads(Path(path).read_text())
    md = "".join(next(c for c in nb["cells"] if c["cell_type"] == "markdown")["source"])
    md = md.replace("\\$", "$").replace("  \n", "\n")
    title = re.match(r"# (.+)", md)[1]
    meta = dict(re.findall(r"\*\*(\w+):\*\* (.+)", md.split("###")[0]))
    found = [inline(x) for x in re.findall(r"^\d\. (.+)$", md, re.M)]
    do = inline(md.split("### What I would do")[1].strip().split("\n\n")[0])
    assert found and do and "{{" not in md, path
    return title, meta, found, do

def alts(n):
    """fig name -> chart title, read from the notebook source."""
    out = {}
    for block in (ROOT / f"src/{n}.txt").read_text().split("#%% ")[1:]:
        f = re.match(r"py fig=(\w+)", block)
        if f:
            t = re.findall(r'title(?:=|\()f?"([^"{]+)', block)
            out[f[1]] = ". ".join(t).strip() or f"Chart for project {n}"
    return out

def page(title, desc, body, up="", path="", image="img/og.png"):
    e = lambda s: html.escape(s, quote=True)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}/{path}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{SITE}/{path}"><meta property="og:image" content="{SITE}/{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230B0C0E'/%3E%3Cpath d='M8 24v-7M16 24V8M24 24V13' stroke='%235FA8FF' stroke-width='4' stroke-linecap='round'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Mona+Sans:wght@400..700&display=swap">
<link rel="stylesheet" href="{up}style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="name" href="{up}index.html">Satyaki Das</a>
<nav aria-label="Main"><a href="{up}index.html#projects">Projects</a><a href="{up}index.html#kaggle">Kaggle</a><a href="{up}index.html#method">Method</a><a href="{up}index.html#experience">Experience</a></nav></div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap"><h2>See the work, or say hello</h2>
<div class="btns"><a class="btn p" href="https://www.linkedin.com/in/satyaki-das-25593714a">LinkedIn</a><a class="btn s" href="{RESUME}">Resume</a><a class="btn s" href="{REPO}">GitHub</a><a class="btn s" href="https://www.kaggle.com/satyakidas07">Kaggle</a></div>
<p class="note">Satyaki Das, Kolkata. Every project figure on this site is computed in the linked notebooks. Data sources and licences are listed on each project.</p></div></footer>
</body>
</html>
"""

def img(n, fig, alt, up="", lazy=True):
    w, h = Image.open(ROOT / f"docs/img/{n}-{fig}.png").size
    return f'<img src="{up}img/{n}-{fig}.png" width="{w}" height="{h}" alt="{html.escape(alt, quote=True)}"{" loading=lazy" if lazy else ""}>'

nbs = {Path(f).name[:2]: f for f in sorted(glob.glob(str(ROOT / "notebooks/*.ipynb")))}
keys = list(P); cards = ""
(ROOT / "docs/projects").mkdir(parents=True, exist_ok=True)
for i, n in enumerate(keys):
    name, line, tools, groups, fig = P[n]; slug = Path(nbs[n]).stem; title, meta, found, do = summary(nbs[n]); alt = alts(n)
    cards += f"""<a class="card" href="projects/{slug}.html" data-g="{groups}"><div class="pic">{img(n, fig, alt[fig])}</div><div class="body"><h3>{name}</h3><p>{html.escape(line)}</p><p class="tags">{tools}</p></div></a>\n"""
    figs = "".join(f"<figure>{img(n, f, a, '../')}</figure>\n" for f, a in alt.items())
    k = f'<a class="btn s" href="{KAGGLE[n]}">Run it on Kaggle</a>' if n in KAGGLE else ""
    pre, nxt = keys[i - 1], keys[(i + 1) % 13]; h1, _, lede = title.partition(": ")
    body = f"""<div class="phead"><div class="wrap"><a class="back" href="../index.html#projects">&larr; All projects</a><h1>{html.escape(h1)}</h1><p class="lede">{html.escape(lede[:1].upper() + lede[1:])}</p></div></div>
<div class="wrap case"><div class="main"><h2>What I found</h2><ol>{"".join(f"<li>{x}</li>" for x in found)}</ol>
<h2>What I would do</h2><p class="do">{do}</p><h2>The evidence</h2>
{figs}</div>
<aside aria-label="Project details"><dl><dt>Written for</dt><dd>{inline(meta["Reader"][:1].upper() + meta["Reader"][1:])}</dd><dt>Data</dt><dd>{inline(meta["Data"])}</dd><dt>Tools</dt><dd>{tools}</dd></dl>
<a class="btn p" href="{REPO}/blob/main/notebooks/{slug}.ipynb">Read the notebook</a>{k}<a class="btn s" href="https://github.com/edusatyaki/DataAnalyticsProjrectIdeas">Get the data</a></aside></div>
<div class="wrap"><nav class="next" aria-label="More projects"><a href="{Path(nbs[pre]).stem}.html">&larr; {P[pre][0]}</a><a href="{Path(nbs[nxt]).stem}.html">{P[nxt][0]} &rarr;</a></nav></div>"""
    (ROOT / f"docs/projects/{slug}.html").write_text(page(f"{h1} | Satyaki Das", line, body, "../", f"projects/{slug}.html", f"img/{n}-{fig}.png"))

rows = "".join(f'<div class="claim"><p class="was">{a}</p><p class="is">{b}</p><a href="projects/{Path(nbs[n]).stem}.html">See the check</a></div>' for a, b, n in WRONG)
chips = "".join(f'<button type="button" data-f="{k}" aria-pressed="{"true" if k == "all" else "false"}">{v}</button>' for k, v in FILTERS)
def link(slug):  # a notebook listed under "github" in kaggle_profile.json opens the repo copy, not Kaggle
    return f'{REPO}/blob/main/{KP["github"][slug]}' if slug in KP["github"] else f"{KURL}/code/satyakidas07/{slug}"
def size(f):
    if f.endswith(".svg"): return tuple(int(x) for x in re.search(r'viewBox="0 0 (\d+) (\d+)"', (ROOT / "docs/img" / f).read_text()).groups())
    return Image.open(ROOT / "docs/img" / f).size
kcards = ""
for slug, name, line, tools, votes, f, alt in KP["notebooks"]:
    w, h = size(f)
    kcards += f'<a class="card" href="{link(slug)}"><div class="pic"><img src="img/{f}" width="{w}" height="{h}" alt="{html.escape(alt, quote=True)}" loading=lazy></div><div class="body"><h3>{name}</h3><p>{html.escape(line)}</p><p class="tags">{tools}. {"Notebook on GitHub" if slug in KP["github"] else f"{votes} upvotes"}</p></div></a>\n'
drows = "".join(f'<tr><th scope="row"><a href="{KURL}/datasets/satyakidas07/{slug}">{name}</a><span>{html.escape(line)}</span></th><td>{dl:,}</td><td>{v}</td></tr>' for slug, name, line, dl, v in KP["datasets"])
downloads = sum(d[3] for d in KP["datasets"]); nd = len(KP["datasets"]); nb_ = len(KP["badges"])
badges = "".join(f'<li><img src="img/badges/{f}.svg" width="72" height="72" alt="" loading=lazy><span>{name}</span></li>' for f, name in KP["badges"])
jobs = "".join(f'<li><h3>{a}</h3><p class="when">{b}. {c}</p><ul>{"".join(f"<li>{html.escape(x)}</li>" for x in d)}</ul></li>' for a, b, c, d in JOBS)
skills = "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in SKILLS)
home = f"""<div class="hero"><div class="wrap"><p class="kicker">Data analytics portfolio</p>
<h1>Thirteen business questions, <span>checked against the data</span></h1>
<p class="lede">I'm Satyaki Das, a BI and analytics engineer with five years in data and reporting. I build SQL pipelines, clean datasets and dashboards, first at TCS and now at Newton School of Technology. Each project here starts from a decision someone has to make and ends with what I would do.</p>
<div class="btns"><a class="btn p" href="#projects">See the projects</a><a class="btn s" href="#experience">My experience</a><a class="btn s" href="{REPO}">Browse the code</a></div></div></div>
<section class="block"><div class="wrap"><h2>Where the first answer was wrong</h2><p class="sub">Four numbers that looked ready to present, and what was left of them after checking.</p>
<div class="claim claimhead"><span>The first reading</span><span>After checking</span></div><div class="claims">{rows}</div></div></section>
<section class="block tint" id="projects"><div class="wrap"><h2>Projects</h2><p class="sub">Each one has a short write-up here and a full notebook with the code, tests and limits.</p>
<div class="filters" role="group" aria-label="Filter projects">{chips}</div><div class="grid" aria-live="polite">{cards}</div></div></section>
<section class="block" id="kaggle"><div class="wrap"><h2>More notebooks and datasets</h2><p class="sub">Earlier notebooks and the datasets I publish for people learning to clean and analyse data. Several use simulated data made for practice.</p>
<div class="grid kgrid">{kcards}</div>
<h3 class="minor">Datasets I publish</h3><p class="sub">{nd} public datasets, downloaded {downloads:,} times as of {KP["as_of"]}. The Retail Sales Dataset earned a Kaggle bronze medal.</p>
<table class="data"><thead><tr><th scope="col">Dataset</th><th scope="col">Downloads</th><th scope="col">Upvotes</th></tr></thead><tbody>{drows}</tbody></table>
<h3 class="minor" id="badges">Kaggle badges</h3><p class="sub">{nb_} badges earned so far, listed on <a href="{KURL}/satyakidas07">my Kaggle profile</a>.</p>
<ul class="badges">{badges}</ul></div></section>
<section class="block tint" id="method"><div class="wrap"><h2>How I work through a dataset</h2><p class="sub">The same 23-step checklist runs through all thirteen projects, in four phases.</p>
<ol class="steps"><li><h3>Inspect</h3><p>What is one row? What is missing, repeated or impossible? Is the data real or generated?</p></li><li><h3>Clean</h3><p>Fix types, duplicates and labels, and write down how many rows each decision removes.</p></li><li><h3>Analyse</h3><p>Test each claim, report the size of the effect, and look for a duller explanation.</p></li><li><h3>Report</h3><p>Lead with the answer, say what to do about it, and state what the data cannot show.</p></li></ol></div></section>
<section class="block" id="experience"><div class="wrap about"><div><h2>Experience</h2><div class="sub"><p>At TCS I built more than 40 custom SQL reports and 6 live dashboards across three platforms, for clients including AXA Mexico and AXA Gulf. At Newton School of Technology I do the same for a learning portal: agree what a metric means, build the dataset behind it, and explain what it shows.</p></div>
<div class="btns"><a class="btn p" href="{RESUME}">See my resume</a></div>
<h3 class="minor">Tools I use</h3><dl class="skills">{skills}</dl>
<h3 class="minor">Education</h3><dl class="skills"><dt>M.Tech, Computer Technology</dt><dd>Jadavpur University, 2021 to 2024</dd><dt>MCA</dt><dd>Techno Main Salt Lake, 2018 to 2021. Rank 3</dd><dt>BCA</dt><dd>Techno Main Salt Lake, 2015 to 2018. Rank 3</dd></dl>
<h3 class="minor">Awards and tests</h3><dl class="skills"><dt>TCS CodeVita 2020</dt><dd>World rank 848</dd><dt>GATE 2021</dt><dd>Qualified in computer science</dd><dt>TCS Gems</dt><dd>Continuous Feedback Star, 2022</dd></dl></div>
<ul class="jobs">{jobs}</ul></div></section>
<script>
(()=>{{const b=[...document.querySelectorAll('.filters button')],c=[...document.querySelectorAll('#projects .card')];
b.forEach(x=>x.addEventListener('click',()=>{{b.forEach(y=>y.setAttribute('aria-pressed',y===x));const f=x.dataset.f;c.forEach(k=>k.hidden=f!=='all'&&!k.dataset.g.split(' ').includes(f))}}))}})()
</script>"""
(ROOT / "docs/index.html").write_text(page("Satyaki Das | BI and Analytics Engineer", "Portfolio of Satyaki Das, BI and analytics engineer: thirteen projects in SQL, Python and statistics, each ending in a decision.", home))
(ROOT / "docs/.nojekyll").touch()
urls = [""] + [f"projects/{Path(nbs[n]).stem}.html" for n in keys]
(ROOT / "docs/sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}/{u}</loc></url>" for u in urls) + "</urlset>\n")
print(len(keys), "project pages,", len(KAGGLE), "with Kaggle links")
