"""DebugMate Quest: a game-style UI. Run: streamlit run frontend.py  (API must be running)."""
import html
import os

import requests
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000") + "/api"
st.set_page_config(page_title="DebugMate Quest", layout="wide", initial_sidebar_state="expanded")

STYLE = """<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=Pixelify+Sans:wght@400;700&display=swap');
.stApp {background:radial-gradient(#ffffff1f 1.5px,transparent 2px) 0 0/18px 18px,
  linear-gradient(180deg,#0B0A1C 55%,#2A1650 85%,#4B2A7A)}
.stApp p,.stApp label,.stApp input,.stApp textarea,.stApp button {font-family:'Pixelify Sans',sans-serif;font-size:1.05rem}
.stApp h3 {font:1rem/1.6 'Press Start 2P',monospace;color:#37E89A}
[data-testid="stSidebar"] {background:#141130;border-right:4px solid #6C6CFF}
.stButton button,.stFormSubmitButton button {border:3px solid #F6EFFF;box-shadow:5px 5px 0 #6C6CFF;transition:transform .1s}
.stButton button:hover {transform:translate(-2px,-2px)} .stButton button:active {transform:translate(4px,4px);box-shadow:none}
button[kind="primary"],button[kind="primaryFormSubmit"] {background:linear-gradient(#FF7AC8,#E62E97);color:#190B2A}
[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stForm"] {background:#19163Acc}
.hero {border:4px solid #37E89A;box-shadow:8px 8px 0 #6C6CFF;padding:1.8rem 1rem;text-align:center;margin-bottom:1.5rem;
  background:linear-gradient(160deg,#121033,#3A1B5C)}
.hero h1 {font:clamp(1.3rem,3.6vw,2.6rem)/1.5 'Press Start 2P',monospace;color:#FF4FB3;text-shadow:4px 4px 0 #37E89A55;margin:0;padding:0}
.hero p {color:#FFE66D;margin:.6rem 0 0}
.ribbon {background:#6C6CFF;color:#FFE66D;white-space:nowrap;overflow:hidden;font:.6rem 'Press Start 2P';padding:.6rem 0;margin-top:1rem}
.ribbon span {display:inline-block;animation:slide 18s linear infinite}
.floor {height:110px;background:repeating-linear-gradient(90deg,#FF4FB366 0 2px,transparent 2px 40px),
  repeating-linear-gradient(0deg,#FF4FB366 0 2px,transparent 2px 22px);transform:perspective(220px) rotateX(55deg)}
.card {border:3px solid #FF9BD5;background:linear-gradient(#FFD1EC,#FFB0DD);color:#2A0F3A;box-shadow:6px 6px 0 #00000080;
  padding:.8rem;display:flex;gap:1rem;align-items:center;margin-top:.6rem}
.card b {font-size:1.25rem;display:block}
.chip {display:inline-block;background:#2A0F3A;color:#FFE66D;padding:0 .5rem;margin:.2rem .3rem 0 0}
.bar {height:16px;border:3px solid #F6EFFF;background:#000}
.bar i {display:block;height:100%;background:linear-gradient(90deg,#37E89A,#FFE66D)}
.badge {border:3px solid #FFE66D;text-align:center;padding:1rem .5rem;background:#2A1650;min-height:9rem}
.locked {filter:grayscale(1);opacity:.45}
.float {animation:float 2.4s ease-in-out infinite}
@keyframes float {50% {transform:translateY(-8px)}}
@keyframes slide {to {transform:translateX(-50%)}}
@media (prefers-reduced-motion:reduce) {.float,.ribbon span {animation:none}}
</style>"""

MOTION = """<script>
(() => {
  const page = "__PAGE__";
  const load = src => new Promise(ok => {
    if (document.querySelector(`script[src="${src}"]`)) return setTimeout(ok, 300);
    const s = Object.assign(document.createElement("script"), {src, onload: ok});
    document.head.appendChild(s);
  });
  Promise.all([load("https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/gsap.min.js"),
               load("https://cdn.jsdelivr.net/npm/lenis@1.3.11/dist/lenis.min.js")]).then(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const wrapper = document.querySelector('[data-testid="stMain"]');
    if (wrapper && window.dmWrapper !== wrapper && window.Lenis) {
      window.dmWrapper = wrapper;
      new Lenis({wrapper, content: wrapper.firstElementChild, autoRaf: true, allowNestedScroll: true});
    }
    if (window.dmPage === page || !window.gsap) return;
    window.dmPage = page;
    gsap.from(".card, .badge", {scale: .8, y: 20, duration: .45, ease: "back.out(2)", stagger: .07});
  });
})();
</script>"""

SPRITE = ["..k......k..", "...k....k...", "..kkkkkkkk..", ".kccccccccck", "kccwkccwkcck",
          "kcckkcckkcck", "kpcccccccpck", "kccckkkkccck", ".kccccccccck", "..kkkkkkkk..", ".k.k....k.k."]
SEVERITY = {"LOW": ("#37E89A", 1), "MEDIUM": ("#FFE66D", 2), "HIGH": ("#FF9F5A", 3),
            "CRITICAL": ("#FF4F6D", 4)}
STATE = {"OPEN": "Wild", "RESOLVED": "Defeated", "IGNORED": "Snoozed"}


def sprite(color="#FF4FB3", size=72):
    """Original pixel bug, drawn as SVG squares."""
    fill = {"k": "#190B2A", "c": color, "w": "#fff", "p": "#FF7AC8"}
    cells = "".join(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{fill[v]}"/>'
                    for y, row in enumerate(SPRITE) for x, v in enumerate(row) if v in fill)
    return (f'<svg class="float" width="{size}" height="{size}" viewBox="0 0 12 11" '
            f'shape-rendering="crispEdges">{cells}</svg>')


def md(markup):
    st.markdown(markup, unsafe_allow_html=True)


def hero(title, subtitle):
    md(f'<div class="hero">{sprite()}<h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>')


def call(method, path, **kwargs):
    """Returns the data field, or shows the API's error and returns None."""
    token = st.session_state.get("token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        res = requests.request(method, API + path, headers=headers, timeout=90, **kwargs)
        body = res.json()
    except (requests.RequestException, ValueError):
        st.error("The game server is offline. Start it with: uvicorn app:app --reload")
        return None
    if body.get("success"):
        return body["data"]
    if res.status_code == 401 and token:
        st.session_state.clear()
        st.rerun()
    error = body["error"]
    details = "; ".join(f"{d['field']}: {d['message']}" for d in error.get("details", []))
    st.error(details or error["message"])


def go(view, report_id=None):
    st.session_state.view = view
    if report_id:
        st.session_state.selected = report_id


def xp_of(s):
    return s["totalReports"] * 10 + s["totalAnalyses"] * 15 + s["resolvedReports"] * 40


def bug_cards(reports, empty):
    if not reports:
        st.info(empty)
    for r in reports:
        color, stars = SEVERITY[r["severity"]]
        chips = "".join(f'<span class="chip">{html.escape(t)}</span>' for t in
                        (r["language"], STATE[r["status"]], "★" * stars))
        md(f'<div class="card">{sprite(color, 56)}<div><b>{html.escape(r["title"])}</b>{chips}</div></div>')
        st.button("Enter battle", key=r["id"], on_click=go, args=("Battle", r["id"]))


def all_reports():
    data = call("get", "/errors", params={"limit": 100})
    return data["reports"] if data else []


def start_screen():
    hero("DEBUGMATE QUEST", "Catch bugs. Earn XP. Become a legend.")
    _, middle, _ = st.columns([1, 2, 1])
    with middle:
        mode = st.radio("Choose", ["Continue game", "New player"], horizontal=True)
        new = mode == "New player"
        with st.form("auth"):
            name = st.text_input("Player name") if new else None
            email = st.text_input("Email")
            password = st.text_input("Password (8+ characters)", type="password")
            if st.form_submit_button("PRESS START", type="primary", width="stretch"):
                body = {"email": email, "password": password, **({"name": name} if new else {})}
                data = call("post", "/auth/register" if new else "/auth/login", json=body)
                if data:
                    st.session_state.token = data["accessToken"]
                    st.session_state.player = data["user"]["name"]
                    st.rerun()
    md('<div class="floor"></div>')


def lair():
    hero("BUG LAIR", "Every bug you have caught. Pick one to fight.")
    reports = all_reports()
    choice = st.segmented_control("Show", ["All", *STATE.values()], default="All")
    bug_cards([r for r in reports if choice in ("All", None, STATE[r["status"]])],
              "No bugs here. Use Catch a bug to add one.")


def catch():
    hero("CATCH A BUG", "+10 XP for the catch, +15 XP when its secret is revealed")
    title = st.text_input("Name your bug", placeholder="The vanishing role key")
    a, b = st.columns(2)
    language = a.text_input("Language", value="python")
    severity = b.select_slider("Danger level", list(SEVERITY), value="MEDIUM")
    log_file = st.file_uploader("Drop a log file (up to 20 KB)", type=["log", "txt"])
    raw = st.text_area("Or paste the error here", height=200, disabled=log_file is not None)
    if st.button("Throw the net", type="primary"):
        if log_file:  # the upload endpoint has no severity field
            data = call("post", "/errors/upload", data={"title": title, "language": language},
                        files={"file": (log_file.name, log_file.getvalue())})
        else:
            data = call("post", "/errors", json={"title": title, "language": language,
                        "severity": severity, "rawError": raw})
        if data:
            st.session_state.notice = ("You have met this bug before. Its secret is reused."
                                       if data["duplicateOf"] else "Gotcha! +10 XP")
            go("Battle", data["id"])
            st.rerun()


def battle():
    report_id = st.session_state.get("selected")
    r = report_id and call("get", f"/errors/{report_id}")
    if not r:
        hero("NO OPPONENT", "Pick a bug from the lair first.")
        return
    hero(r["title"], f"{STATE[r['status']]} {r['severity'].lower()} bug")
    if notice := st.session_state.pop("notice", None):
        st.success(notice)
    x = r["analysis"]
    hp = 0 if r["status"] == "RESOLVED" else 50 if x else 100
    md(f'Bug HP {hp}/100<div class="bar"><i style="width:{hp}%"></i></div>')
    a, b, c = st.columns(3)
    if r["status"] != "RESOLVED":
        if a.button("Defeat bug (+40 XP)", type="primary",
                    help="Press after you have fixed it in your code"):
            if call("patch", f"/errors/{report_id}", json={"status": "RESOLVED"}):
                st.session_state.notice = "Victory! +40 XP"
                st.balloons()
                st.rerun()
        if r["status"] == "OPEN" and b.button("Snooze"):
            if call("patch", f"/errors/{report_id}", json={"status": "IGNORED"}):
                st.rerun()
    if r["status"] != "OPEN" and b.button("Wake it up"):
        if call("patch", f"/errors/{report_id}", json={"status": "OPEN"}):
            st.rerun()
    with c.popover("Release bug"):
        st.write("This deletes the report and its XP.")
        if st.button("Yes, delete it") and call("delete", f"/errors/{report_id}"):
            go("Bug lair")
            st.rerun()
    st.code(r["rawError"], language=None, wrap_lines=True)
    if not x:
        st.button("Refresh")
        if st.button("Reveal weakness", type="primary"):
            with st.spinner("The oracle is thinking"):
                if call("post", f"/errors/{report_id}/analyze"):
                    st.rerun()
        return
    sections = {"Weak spot": x["rootCause"], "Lore": x["explanation"],
                "Attack moves": "\n".join(f"{n}. {t}" for n, t in enumerate(x["fixes"], 1)),
                "Shield spells": "\n".join(f"{n}. {t}" for n, t in enumerate(x["prevention"], 1))}
    for heading, text in sections.items():
        with st.container(border=True):
            st.subheader(heading)
            st.text(text)  # AI output is never rendered as markup
    st.caption(f"Oracle confidence {x['confidence']}%. Test the fix before you trust it.")


def trophies():
    hero("TROPHY ROOM", "Show off your badges and fallen foes")
    s = call("get", "/analytics")
    if not s:
        return
    badges = [("First catch", s["totalReports"], 1), ("Bug hunter", s["totalReports"], 5),
              ("First victory", s["resolvedReports"], 1), ("Exterminator", s["resolvedReports"], 5),
              ("Oracle friend", s["totalAnalyses"], 3), ("Detective", s["totalSearches"], 5)]
    columns = st.columns(3)
    for i, (name, have, need) in enumerate(badges):
        done = have >= need
        columns[i % 3].markdown(
            f'<div class="badge {"" if done else "locked"}">{sprite("#FFE66D" if done else "#888", 44)}'
            f'<br>{name}<br>{min(have, need)}/{need}</div><br>', unsafe_allow_html=True)
    st.subheader("Hall of fallen bugs")
    bug_cards([r for r in all_reports() if r["status"] == "RESOLVED"], "Defeat a bug to fill the hall.")
    st.subheader("Your card")
    card = (f"{st.session_state.get('player', 'Player')}: level {xp_of(s) // 100 + 1}, {xp_of(s)} XP, "
            f"{s['resolvedReports']} of {s['totalReports']} bugs defeated")
    st.code(card, language=None)  # st.code gives a copy button for sharing


def radar():
    hero("BUG RADAR", "Track down a bug you have seen before")
    q = st.text_input("Search by title, description, error, language or framework")
    if q.strip():
        found = call("get", "/search", params={"q": q.strip()})
        if found is not None:
            bug_cards(found, "Nothing on the radar.")
    with st.expander("Recent scans"):
        history = call("get", "/search/history") or []
        st.text("\n".join(dict.fromkeys(h["query"] for h in history)) or "None yet")


def stats():
    hero("PLAYER STATS", "Your adventure in numbers")
    s = call("get", "/analytics")
    if not s:
        return
    total = max(s["totalReports"], 1)
    for label, key in (("Defeated", "resolvedReports"), ("Still wild", "openReports"),
                       ("Snoozed", "ignoredReports"), ("Secrets revealed", "totalAnalyses")):
        md(f'{label}: {s[key]}<div class="bar"><i style="width:{100 * s[key] / total}%"></i></div><br>')
    a, b, c = st.columns(3)
    a.metric("Radar scans", s["totalSearches"])
    b.metric("Mana spent (tokens)", f"{s['totalTokens']:,}")
    c.metric("Oracle time", f"{s['totalProcessingTimeMs'] / 1000:.1f} s")


PAGES = {"Bug lair": (lair, "pest_control"), "Catch a bug": (catch, "add_circle"),
         "Battle": (battle, "swords"), "Trophy room": (trophies, "trophy"),
         "Bug radar": (radar, "radar"), "Player stats": (stats, "bar_chart")}

st.html(STYLE)
if "token" not in st.session_state:
    view = "start"
    start_screen()
else:
    view = st.session_state.setdefault("view", "Bug lair")
    PAGES[view][0]()
    # drawn after the page so XP includes whatever this run just changed
    with st.sidebar:
        s = call("get", "/analytics")
        if s:
            xp = xp_of(s)
            md(f'<div style="text-align:center">{sprite(size=90)}<h3>LEVEL {xp // 100 + 1}</h3>'
               f'{html.escape(st.session_state.get("player", ""))}</div>'
               f'{xp % 100}/100 XP to next level<div class="bar"><i style="width:{xp % 100}%"></i></div><br>')
        for name, (_, icon) in PAGES.items():
            st.button(name, icon=f":material/{icon}:", on_click=go, args=(name,), width="stretch",
                      type="primary" if name == view else "secondary")
        if st.button("Save and quit", icon=":material/logout:", width="stretch"):
            st.session_state.clear()
            st.rerun()
    md('<div class="ribbon"><span>' + "CATCH ★ SQUASH ★ LEVEL UP ★ " * 12 + '</span></div>')
st.html(MOTION.replace("__PAGE__", view), unsafe_allow_javascript=True)
