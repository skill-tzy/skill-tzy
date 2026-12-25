import email.utils
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BLOG_RSS_URL = "https://infosesepuh.blogspot.com/feeds/posts/default?alt=rss&max-results=5"
KEV_SUMMARY_URL = "https://raw.githubusercontent.com/skill-tzy/kev-epss-tracker/main/data/latest_summary.json"
README_PATH = Path(__file__).resolve().parent.parent / "README.md"


def http_get(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "skill-tzy-profile-updater/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def replace_section(content: str, marker: str, body: str) -> str:
    start = f"<!-- {marker}:START -->"
    end = f"<!-- {marker}:END -->"
    pattern = re.compile(rf"({re.escape(start)})(.*?)({re.escape(end)})", re.DOTALL)
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", content)


def fetch_blog_section() -> str | None:
    try:
        raw = http_get(BLOG_RSS_URL)
        root = ET.fromstring(raw)
        items = root.findall("./channel/item")[:5]
        if not items:
            return None

        lines: list[str] = []
        for item in items:
            title = (item.findtext("title") or "Untitled").strip()
            link = (item.findtext("link") or "").strip()
            pub_raw = (item.findtext("pubDate") or "").strip()
            date_label = ""
            if pub_raw:
                try:
                    dt = email.utils.parsedate_to_datetime(pub_raw)
                    date_label = f" ({dt.strftime('%Y-%m-%d')})"
                except Exception:
                    date_label = ""
            lines.append(f"- [{title}]({link}){date_label}")
        return "\n".join(lines)
    except Exception as err:
        print(f"[WARN] Gagal tarik RSS blog: {err}")
        return None


def fetch_kev_section() -> str | None:
    try:
        data = json.loads(http_get(KEV_SUMMARY_URL).decode("utf-8"))
        latest_5 = data.get("latest_5", [])
        if not latest_5:
            return None

        lines = [
            f"_Last synced: {data.get('updated_wib', '-')} WIB — Total KEV: **{data.get('total_kev', 0)}** ([full dataset](https://github.com/skill-tzy/kev-epss-tracker))_",
            "",
        ]
        for entry in latest_5:
            epss = f"{entry['epss']:.5f}" if entry.get("epss") is not None else "N/A"
            vendor = entry.get("vendor", "-")
            product = entry.get("product", "-")
            lines.append(
                f"- **`{entry['cve_id']}`** — {vendor} / {product} (added `{entry.get('date_added', '-')}`, EPSS `{epss}`)"
            )
        return "\n".join(lines)
    except Exception as err:
        print(f"[WARN] Gagal tarik summary KEV/EPSS: {err}")
        return None


def main() -> None:
    original = README_PATH.read_text(encoding="utf-8")
    updated = original

    blog_body = fetch_blog_section()
    if blog_body:
        updated = replace_section(updated, "BLOG-POST-LIST", blog_body)

    kev_body = fetch_kev_section()
    if kev_body:
        updated = replace_section(updated, "KEV-INTEL-LIST", kev_body)

    if updated != original:
        README_PATH.write_text(updated, encoding="utf-8")
        print("[OK] README profil diperbarui.")
    else:
        print("Tidak ada perubahan pada README profil.")


if __name__ == "__main__":
    main()
