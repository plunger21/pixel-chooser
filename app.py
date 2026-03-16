import re
import sys
import os
import requests
from datetime import date
from urllib.parse import quote_plus
from flask import Flask, request, jsonify, render_template
from bs4 import BeautifulSoup

# Locate templates whether running normally or as a PyInstaller bundle
if getattr(sys, "frozen", False):
    _base = sys._MEIPASS
else:
    _base = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, template_folder=os.path.join(_base, "templates"))

TODAY = date.today()

MONTH_MAP = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}

# Fallback dates if scraping fails (as of early 2026)
FALLBACK_DATES = {
    "Pixel 6a":       ("August 2027",   date(2027, 8, 1)),
    "Pixel 7":        ("October 2026",  date(2026, 10, 1)),
    "Pixel 7a":       ("May 2028",      date(2028, 5, 1)),
    "Pixel 7 Pro":    ("October 2026",  date(2026, 10, 1)),
    "Pixel 8":        ("October 2028",  date(2028, 10, 1)),
    "Pixel 8a":       ("May 2029",      date(2029, 5, 1)),
    "Pixel 8 Pro":    ("October 2028",  date(2028, 10, 1)),
    "Pixel 9":        ("August 2031",   date(2031, 8, 1)),
    "Pixel 9 Pro":    ("August 2031",   date(2031, 8, 1)),
    "Pixel 9 Pro XL": ("August 2031",   date(2031, 8, 1)),
    "Pixel 9 Pro Fold": ("August 2031", date(2031, 8, 1)),
}

# Static device specs (hardware doesn't change)
DEVICES = {
    "Pixel 6a":       {"screen": "compact",  "camera": 2, "price": (130, 260), "available_new": False},
    "Pixel 7":        {"screen": "standard", "camera": 3, "price": (170, 290), "available_new": False},
    "Pixel 7a":       {"screen": "compact",  "camera": 3, "price": (220, 370), "available_new": True},
    "Pixel 7 Pro":    {"screen": "large",    "camera": 4, "price": (260, 430), "available_new": False},
    "Pixel 8":        {"screen": "compact",  "camera": 4, "price": (349, 499), "available_new": True},
    "Pixel 8a":       {"screen": "compact",  "camera": 4, "price": (299, 449), "available_new": True},
    "Pixel 8 Pro":    {"screen": "large",    "camera": 5, "price": (450, 699), "available_new": True},
    "Pixel 9":        {"screen": "standard", "camera": 5, "price": (649, 799), "available_new": True},
    "Pixel 9 Pro":    {"screen": "standard", "camera": 5, "price": (799, 999), "available_new": True},
    "Pixel 9 Pro XL": {"screen": "large",    "camera": 5, "price": (899, 1099), "available_new": True},
    "Pixel 9 Pro Fold": {"screen": "large",  "camera": 5, "price": (1400, 1799), "available_new": True},
}

BUDGET_RANGES = {
    "Under $200":  (0, 200),
    "$200–$350":   (200, 350),
    "$350–$500":   (350, 500),
    "$500–$700":   (500, 700),
    "$700+":       (700, 99999),
}

LONGEVITY_YEARS = {
    "1–2 years": 2,
    "3–4 years": 4,
    "5+ years":  6,
}

CAMERA_NEED = {
    "Not important":     1,
    "Somewhat important": 3,
    "Very important":    5,
}

SCREEN_PREF = {
    "Compact (small, one-hand friendly)": "compact",
    "Standard":      "standard",
    "Large":         "large",
    "No preference": None,
}


def fetch_grapheneos_dates():
    """Scrape grapheneos.org/faq for device support end dates."""
    try:
        resp = requests.get(
            "https://grapheneos.org/faq",
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0 (compatible; GrapheneOS Advisor)"},
        )
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        text = soup.get_text(" ", strip=True)

        dates = {}
        date_pattern = re.compile(
            r"(January|February|March|April|May|June|July|August|"
            r"September|October|November|December)\s+(20\d\d)",
            re.IGNORECASE,
        )

        for device in DEVICES:
            # Search for device name with a date within 300 chars after it
            idx = text.find(device)
            if idx == -1:
                continue
            snippet = text[idx: idx + 300]
            m = date_pattern.search(snippet)
            if m:
                month_name, year = m.group(1), int(m.group(2))
                month_num = MONTH_MAP[month_name.lower()]
                label = f"{m.group(1)} {year}"
                dates[device] = (label, date(year, month_num, 1))

        # Fall back per-device if not found on page
        for device, fallback in FALLBACK_DATES.items():
            if device not in dates:
                dates[device] = fallback

        return dates, "https://grapheneos.org/faq"

    except Exception as e:
        return FALLBACK_DATES, None


def search_ddg(query):
    """Search DuckDuckGo lite and return top result links + snippets."""
    results = []
    try:
        resp = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers={
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
            },
            timeout=10,
        )
        soup = BeautifulSoup(resp.text, "html.parser")
        for result in soup.select(".result")[:5]:
            link_el = result.select_one(".result__a")
            snippet_el = result.select_one(".result__snippet")
            if not link_el:
                continue
            href = link_el.get("href", "")
            # DDG wraps links — extract actual URL
            url_match = re.search(r"uddg=([^&]+)", href)
            if url_match:
                from urllib.parse import unquote
                href = unquote(url_match.group(1))
            title = link_el.get_text(strip=True)
            snippet = snippet_el.get_text(strip=True) if snippet_el else ""
            if href.startswith("http"):
                results.append({"url": href, "title": title, "snippet": snippet})
    except Exception:
        pass
    return results


def score_and_rank(form_data, support_dates):
    """Score each device against the user's profile and return ranked list."""
    budget_key = form_data.get("budget", "")
    budget_min, budget_max = BUDGET_RANGES.get(budget_key, (0, 99999))

    longevity_key = form_data.get("longevity", "")
    min_years = LONGEVITY_YEARS.get(longevity_key, 3)
    min_eol = date(TODAY.year + min_years, TODAY.month, 1)

    camera_key = form_data.get("camera", "")
    camera_need = CAMERA_NEED.get(camera_key, 1)

    screen_key = form_data.get("screen_size", "")
    screen_want = SCREEN_PREF.get(screen_key)

    condition_key = form_data.get("condition", "")
    new_only = condition_key == "New only"
    used_ok = condition_key in ("Used is fine", "Best value — either new or used")

    scored = []
    for name, specs in DEVICES.items():
        eol_label, eol_date = support_dates.get(name, FALLBACK_DATES.get(name, ("Unknown", date(2099, 1, 1))))

        # Hard filters
        if eol_date < min_eol:
            continue  # not enough support life left
        price_lo, price_hi = specs["price"]
        if price_hi < budget_min or price_lo > budget_max:
            continue  # out of budget
        if new_only and not specs["available_new"]:
            continue

        score = 0

        # Budget fit: reward devices closer to budget midpoint
        budget_mid = (budget_min + budget_max) / 2
        device_mid = (price_lo + price_hi) / 2
        score += max(0, 10 - abs(device_mid - budget_mid) / 50)

        # Longevity bonus: more support life = higher score
        months_left = (eol_date.year - TODAY.year) * 12 + (eol_date.month - TODAY.month)
        score += min(20, months_left / 6)

        # Camera fit
        camera_gap = abs(specs["camera"] - camera_need)
        if camera_need >= 4:
            score += (5 - camera_gap) * 4  # strongly penalise low camera
        else:
            score += (5 - camera_gap) * 1

        # Screen size match
        if screen_want and specs["screen"] == screen_want:
            score += 8
        elif screen_want is None:
            score += 4

        # Prefer "new" availability when condition is "new only"
        if specs["available_new"] and not new_only:
            score += 3

        scored.append({
            "model": name,
            "score": score,
            "eol_label": eol_label,
            "eol_date": eol_date,
            "price_lo": price_lo,
            "price_hi": price_hi,
            "available_new": specs["available_new"],
            "screen": specs["screen"],
            "camera_tier": specs["camera"],
        })

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:3]  # top 3


def build_pros_cons(device, form_data, support_dates):
    specs = DEVICES[device["model"]]
    eol_date = device["eol_date"]
    months_left = (eol_date.year - TODAY.year) * 12 + (eol_date.month - TODAY.month)

    pros, cons = [], []

    # Longevity
    if months_left > 60:
        pros.append(f"Long GrapheneOS support until {device['eol_label']} ({months_left // 12}+ years)")
    elif months_left > 36:
        pros.append(f"Solid support remaining until {device['eol_label']}")
    else:
        cons.append(f"Support ends {device['eol_label']} — only ~{months_left} months left")

    # Camera
    camera_need = CAMERA_NEED.get(form_data.get("camera", ""), 1)
    tier_labels = {1: "basic", 2: "good", 3: "great", 4: "excellent", 5: "top-tier"}
    cam_label = tier_labels.get(specs["camera"], "good")
    if specs["camera"] >= camera_need:
        pros.append(f"{cam_label.capitalize()} camera — matches your needs")
    else:
        cons.append(f"Camera ({cam_label}) may disappoint given your requirements")

    # Screen
    screen_want = SCREEN_PREF.get(form_data.get("screen_size", ""))
    screen_labels = {"compact": "compact/small", "standard": "standard", "large": "large"}
    if screen_want and specs["screen"] == screen_want:
        pros.append(f"{screen_labels[specs['screen']].capitalize()} screen matches your preference")
    elif screen_want and specs["screen"] != screen_want:
        cons.append(f"Screen is {screen_labels[specs['screen']]} — you wanted {screen_labels.get(screen_want, screen_want)}")

    # Availability
    if specs["available_new"]:
        pros.append("Still sold new — easier to source and warranty options available")
    else:
        cons.append("No longer sold new — used/refurbished market only")

    # Use case specific
    use_case = form_data.get("use_case", "")
    if "Bitcoin" in use_case and specs["camera"] >= 3:
        cons.append("High-spec camera is overkill for a Bitcoin-only device — consider a cheaper option")
    if "Travel" in use_case and specs["screen"] == "large":
        cons.append("Large screen may be less convenient for travel use")

    return pros, cons


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/recommend", methods=["POST"])
def recommend():
    form_data = request.json

    # 1. Fetch live GrapheneOS support dates
    support_dates, grapheneos_source = fetch_grapheneos_dates()

    # 2. Score and rank devices
    top_devices = score_and_rank(form_data, support_dates)

    if not top_devices:
        return jsonify({
            "error": "No devices matched your criteria. Try relaxing your budget or longevity requirements."
        }), 200

    # 3. Search for prices of the top pick
    top_model = top_devices[0]["model"]
    price_query = f"buy {top_model} price site:swappa.com OR site:ebay.com OR site:bestbuy.com OR site:store.google.com"
    price_results = search_ddg(f"{top_model} buy price 2025")

    # 4. Build buy links (always reliable fallback)
    def buy_links(model):
        q = quote_plus(model)
        return {
            "Google Store": f"https://store.google.com/us/category/phones?q={q}",
            "Swappa (used)": f"https://swappa.com/buy/google-{model.lower().replace(' ', '-')}",
            "eBay":          f"https://www.ebay.com/sch/i.html?_nkw={q}+unlocked",
            "Best Buy":      f"https://www.bestbuy.com/site/searchpage.jsp?st={q}",
        }

    # 5. Assemble results
    results = []
    for d in top_devices:
        pros, cons = build_pros_cons(d, form_data, support_dates)
        results.append({
            "model":          d["model"],
            "eol_label":      d["eol_label"],
            "price_range":    f"${d['price_lo']}–${d['price_hi']}",
            "available_new":  d["available_new"],
            "screen":         d["screen"],
            "camera_tier":    d["camera_tier"],
            "pros":           pros,
            "cons":           cons,
            "buy_links":      buy_links(d["model"]),
        })

    sources = []
    if grapheneos_source:
        sources.append({"title": "GrapheneOS FAQ — Supported Devices", "url": grapheneos_source})
    sources += price_results[:4]

    return jsonify({
        "results":  results,
        "sources":  sources,
        "scraped":  grapheneos_source is not None,
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
