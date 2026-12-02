"""Halloween HTML and CSS decorations for the two Streamlit apps."""

from __future__ import annotations


def inject_theme(variant: str) -> str:
    """Return the complete themed HTML/CSS for a Halloween app variant."""
    is_mansion = variant == "mansion"
    accent = "#69ff85" if is_mansion else "#ff9f43"
    secondary = "#a41313" if is_mansion else "#8f5cff"
    variant_name = "mansion" if is_mansion else "library"
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Creepster&family=Eater&family=Special+Elite&display=swap');

:root {{
  --halloween-accent: {accent};
  --halloween-secondary: {secondary};
  --halloween-ink: #fff4e5;
}}

/* Global Halloween scene */
html, body, [data-testid="stAppViewContainer"] {{
  min-height: 100%;
}}
[data-testid="stAppViewContainer"] {{
  background:
    radial-gradient(circle at 78% 10%, rgba(255,244,229,.16) 0 1.5%, transparent 1.7%),
    linear-gradient(180deg, #090312 0%, #12081d 72%, #08050d 100%);
  background-attachment: fixed;
}}
[data-testid="stHeader"] {{
  background: rgba(8,3,16,.72);
  backdrop-filter: blur(8px);
}}
[data-testid="stMainBlockContainer"] {{
  max-width: 1180px;
  padding-bottom: 15rem;
}}

/* Typographic horror */
h1 {{
  font-family: "Creepster", "Chiller", "Old English Text MT", fantasy;
  letter-spacing: .04em;
  color: var(--halloween-ink);
  text-shadow: 0 0 10px {accent}, 0 0 28px {secondary};
  animation: titleFlicker 7s infinite;
  position: relative;
}}
h1::after {{
  content: "";
  display: block;
  width: 11rem;
  height: .35rem;
  margin-top: .15rem;
  background: linear-gradient(90deg, #a41313, #ff4d4d, transparent);
  border-radius: 50%;
  filter: drop-shadow(0 3px 2px #6b0000);
}}
h2, h3 {{
  font-family: "Eater", "Creepster", fantasy;
  color: var(--halloween-ink);
  text-shadow: 0 0 12px {secondary};
}}
p, label, span, button, input, textarea {{
  font-family: "Special Elite", Georgia, serif;
}}
::selection {{
  background: {secondary};
  color: #fff;
}}

/* Hero banner and moon */
.halloween-hero {{
  position: relative;
  height: 190px;
  margin: 1rem 0 1.2rem;
  overflow: hidden;
  border: 1px solid {accent};
  border-radius: 1.4rem;
  background:
    radial-gradient(circle at 76% 28%, #fff2c7 0 34px, #d8c58a 35px 38px, transparent 39px),
    linear-gradient(180deg, rgba(38,10,67,.92), rgba(9,3,18,.96));
  box-shadow: inset 0 0 40px rgba(0,0,0,.8), 0 0 24px {secondary};
  pointer-events: none;
}}
.halloween-hero::before {{
  content: "";
  position: absolute;
  left: -5%;
  right: -5%;
  bottom: -55px;
  height: 130px;
  background: #09050f;
  clip-path: polygon(0 80%,12% 32%,24% 70%,38% 24%,52% 72%,66% 38%,78% 68%,90% 25%,100% 76%,100% 100%,0 100%);
}}
.halloween-hero .hero-title {{
  position: absolute;
  left: 7%;
  bottom: 18%;
  z-index: 2;
  font-family: "Creepster", fantasy;
  font-size: clamp(2rem, 6vw, 4.8rem);
  color: #fff4e5;
  text-shadow: 0 0 12px {accent}, 0 0 30px {secondary};
}}
.halloween-hero .hero-bats {{
  position: absolute;
  right: 12%;
  top: 18%;
  color: {accent};
  font-size: 1.5rem;
  letter-spacing: 1.2rem;
  animation: batDrift 8s ease-in-out infinite;
}}

/* Small fixed scene decorations */
.halloween-fog,
.halloween-graveyard,
.halloween-decoration {{
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 30;
}}
.halloween-fog {{
  z-index: 6;
  opacity: .13;
  background:
    radial-gradient(ellipse at 20% 75%, #c4b5da 0 12%, transparent 13%),
    radial-gradient(ellipse at 70% 82%, #b9a4c9 0 16%, transparent 17%);
  transform: translateZ(0);
  animation: fogDrift 18s ease-in-out infinite alternate;
}}
.halloween-graveyard {{
  z-index: 5;
  top: auto;
  bottom: 0;
  height: 150px;
  opacity: .74;
  background:
    linear-gradient(155deg, transparent 0 46%, #050309 47% 100%) 12% 100% / 24px 70px no-repeat,
    linear-gradient(25deg, transparent 0 46%, #050309 47% 100%) 25% 100% / 34px 90px no-repeat,
    linear-gradient(155deg, transparent 0 46%, #050309 47% 100%) 88% 100% / 40px 110px no-repeat,
    linear-gradient(0deg, #050309 0 22%, transparent 23%);
}}
.halloween-graveyard::before {{
  content: "†   ⚰   †       †   ⚰   †";
  position: absolute;
  right: 2%;
  bottom: 18px;
  color: #17121c;
  font-size: clamp(1.2rem, 4vw, 3rem);
  text-shadow: 0 8px 0 #050309;
}}
.halloween-decoration {{
  z-index: 31;
}}
.halloween-bat {{
  position: absolute;
  top: 14%;
  left: -30px;
  color: {accent};
  font-size: 1.25rem;
  animation: flyAcross 14s linear infinite;
}}
.halloween-bat:nth-child(2) {{ top: 28%; animation-delay: -5s; animation-duration: 18s; }}
.halloween-bat:nth-child(3) {{ top: 42%; animation-delay: -9s; animation-duration: 21s; }}
.halloween-spider {{
  position: absolute;
  right: 5%;
  top: 0;
  width: 1px;
  height: 110px;
  background: #c7b7d6;
  animation: spiderSway 4s ease-in-out infinite;
}}
.halloween-spider::after {{
  content: "🕷";
  position: absolute;
  left: -10px;
  bottom: -18px;
  font-size: 1.4rem;
}}
.halloween-cobweb {{
  position: absolute;
  width: 130px;
  height: 130px;
  border: 1px solid rgba(220,210,230,.28);
  border-radius: 100% 0 0 0;
  border-right: 0;
  border-bottom: 0;
  opacity: .55;
}}
.halloween-cobweb.left {{ left: 0; top: 70px; }}
.halloween-cobweb.right {{ right: 0; top: 70px; transform: scaleX(-1); }}
.halloween-candle {{
  position: absolute;
  bottom: 6%;
  left: 2%;
  font-size: 2.2rem;
  filter: drop-shadow(0 0 12px #ff9f43);
  animation: candleFlicker 2.3s infinite;
}}
.halloween-candle.two {{ left: auto; right: 4%; animation-delay: -1.1s; }}
.halloween-ghost {{
  position: absolute;
  right: 9%;
  bottom: 18%;
  font-size: 2.2rem;
  opacity: .5;
  animation: ghostFloat 7s ease-in-out infinite;
}}

/* Streamlit component selectors */
[data-testid="stSidebar"] {{
  background:
    repeating-linear-gradient(135deg, rgba(255,255,255,.025) 0 16px, transparent 16px 32px),
    linear-gradient(180deg, #19101f, #0c0712);
  border-right: 2px solid {accent};
  box-shadow: 16px 0 32px rgba(0,0,0,.38);
}}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
  color: var(--halloween-ink);
}}
[data-baseweb="tab-list"] {{
  gap: .45rem;
  overflow-x: auto;
}}
[data-baseweb="tab"] {{
  min-height: 54px;
  border: 1px solid {accent};
  border-radius: 14px 14px 4px 4px;
  background: linear-gradient(180deg, {secondary}, #211123);
  color: var(--halloween-ink) !important;
  box-shadow: inset 0 -6px 0 rgba(0,0,0,.28), 0 6px 12px rgba(0,0,0,.25);
}}
[data-baseweb="tab"][aria-selected="true"] {{
  box-shadow: 0 0 18px {accent}, inset 0 -6px 0 rgba(0,0,0,.28);
}}
[data-testid="stButton"] button,
[data-testid="stFormSubmitButton"] button {{
  border: 2px solid {accent};
  border-radius: 999px 999px 42% 42%;
  background: radial-gradient(circle at 50% 25%, #ffb14a, {secondary} 68%, #241123);
  color: #fff !important;
  font-weight: 700;
  box-shadow: 0 0 14px {accent}, inset 0 -5px 8px rgba(0,0,0,.28);
  transition: transform .16s ease, box-shadow .16s ease;
}}
[data-testid="stButton"] button:hover,
[data-testid="stFormSubmitButton"] button:hover {{
  transform: rotate(-1deg) translateY(-2px);
  box-shadow: 0 0 24px {accent};
  animation: pumpkinShake .28s 1;
}}
[data-testid="stMetric"] {{
  border: 2px solid {accent};
  border-radius: 50% 50% 42% 42%;
  background: radial-gradient(circle at 50% 20%, rgba(255,159,67,.18), #12091a 70%);
  box-shadow: inset 0 0 24px {secondary}, 0 0 18px rgba(0,0,0,.5);
  padding: 1rem;
}}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {{
  color: var(--halloween-ink) !important;
}}
[data-testid="stContainer"], [data-testid="stExpander"] {{
  border: 1px solid {accent};
  border-radius: 22px 22px 12px 12px;
  background: rgba(21,10,31,.88);
  box-shadow: inset 0 12px 24px rgba(0,0,0,.28), 0 8px 20px rgba(0,0,0,.28);
}}
[data-testid="stExpander"] summary {{
  color: var(--halloween-ink);
}}
[data-baseweb="input"] > div,
[data-baseweb="base-input"] {{
  border-radius: 12px;
  border-color: {accent} !important;
  background: #160d20 !important;
}}
input:focus, textarea:focus, [role="combobox"]:focus-within {{
  box-shadow: 0 0 14px {accent} !important;
}}
[data-testid="stProgress"] > div > div > div > div {{
  background: linear-gradient(90deg, {secondary}, {accent});
  box-shadow: 0 0 12px {accent};
}}
[data-testid="stDataFrame"], [data-testid="stTable"] {{
  border: 1px solid {accent};
  border-radius: 14px;
  overflow: hidden;
  background: #13091b;
}}
[data-testid="stToast"] {{
  border: 1px solid {accent};
  border-radius: 14px;
  background: #1b0d24;
  box-shadow: 0 0 18px {accent};
}}

::-webkit-scrollbar {{ width: 10px; height: 10px; }}
::-webkit-scrollbar-track {{ background: #090312; }}
::-webkit-scrollbar-thumb {{
  background: linear-gradient({accent}, {secondary});
  border-radius: 999px;
}}

@keyframes titleFlicker {{
  0%, 18%, 22%, 62%, 64%, 100% {{ opacity: 1; }}
  20%, 63% {{ opacity: .72; }}
}}
@keyframes fogDrift {{
  from {{ transform: translateX(-2%) scale(1); }}
  to {{ transform: translateX(3%) scale(1.08); }}
}}
@keyframes batDrift {{
  0%,100% {{ transform: translateY(0) translateX(0); }}
  50% {{ transform: translateY(-12px) translateX(-18px); }}
}}
@keyframes flyAcross {{
  0% {{ transform: translateX(-10vw) translateY(0); }}
  50% {{ transform: translateX(55vw) translateY(-18px); }}
  100% {{ transform: translateX(110vw) translateY(8px); }}
}}
@keyframes spiderSway {{
  0%,100% {{ transform: translateX(-4px) rotate(-2deg); }}
  50% {{ transform: translateX(5px) rotate(2deg); }}
}}
@keyframes candleFlicker {{
  0%,100% {{ opacity: 1; transform: scale(1); }}
  40% {{ opacity: .72; transform: scale(.96) rotate(-2deg); }}
  70% {{ opacity: .92; transform: scale(1.04) rotate(2deg); }}
}}
@keyframes ghostFloat {{
  0%,100% {{ transform: translateY(18px) translateX(0); opacity: .35; }}
  50% {{ transform: translateY(-24px) translateX(-18px); opacity: .68; }}
}}
@keyframes pumpkinShake {{
  0%,100% {{ transform: rotate(0) translateY(-2px); }}
  33% {{ transform: rotate(-2deg) translateY(-2px); }}
  66% {{ transform: rotate(2deg) translateY(-2px); }}
}}

{'.halloween-hero::after { content: \"\"; position:absolute; inset:0; background: linear-gradient(110deg, transparent 20%, rgba(255,255,255,.12) 21%, transparent 22%); animation: lightning 9s infinite; } @keyframes lightning { 0%,91%,94%,100% { opacity:0 } 92%,93% { opacity:1 } }' if is_mansion else ''}

@media (max-width: 700px) {{
  [data-testid="stMainBlockContainer"] {{ padding-bottom: 8rem; }}
  .halloween-hero {{ height: 132px; }}
  .halloween-hero .hero-title {{ font-size: 2rem; }}
  .halloween-cobweb {{ width: 70px; height: 70px; }}
  .halloween-graveyard {{ height: 95px; }}
  .halloween-ghost {{ display: none; }}
  [data-baseweb="tab"] {{ min-height: 44px; }}
}}

@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{
    animation: none !important;
    transition: none !important;
  }}
}}
</style>
"""


def decoration_markup(variant: str) -> str:
    """Return small pointer-free Halloween scene decorations."""
    title = "The Haunted Library" if variant == "library" else "The Haunted Mansion"
    hero_icon = "📚🕯️" if variant == "library" else "🏚️🩸"
    mansion_extra = '<div class="halloween-ghost">👻</div>' if variant == "mansion" else ""
    return f"""
<div class="halloween-hero">
  <div class="hero-title">{title}</div>
  <div class="hero-bats">🦇 🦇 🦇</div>
</div>
<div class="halloween-fog"></div>
<div class="halloween-graveyard"></div>
<div class="halloween-decoration">
  <div class="halloween-bat">🦇</div>
  <div class="halloween-bat">🦇</div>
  <div class="halloween-bat">🦇</div>
  <div class="halloween-spider"></div>
  <div class="halloween-cobweb left"></div>
  <div class="halloween-cobweb right"></div>
  <div class="halloween-candle">🕯️</div>
  <div class="halloween-candle two">🕯️</div>
  {mansion_extra}
</div>
"""
