"""
Tạo evidence GIẢ (FIXTURE, không phải dữ liệu thật) cho các URL của tin idx 600 và 601,
đúng định dạng scripts/collect_evidence.py. Không có request mạng nào.

Nhãn FIXTURE nằm ở field "_fixture" và README, KHÔNG nằm trong nội dung mà LLM đọc.
"""

import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from main import SMSPhishingDetector  # noqa: E402

OUT = Path(__file__).resolve().parent / "fixture_evidence"

# url trong SMS, final_url, nội dung trang, whois, các dòng chữ trên ảnh placeholder
PAGES = [
    ("lottogo.co/emaq", "https://lottogo.co/emaq",
     "Title: LottoGo - EuroMillions\n\nComplete your registration. 20 bets for GBP 2. "
     "Draw closes tonight 23:59. 18+ only. Terms and conditions apply.",
     "{'domain_name': 'LOTTOGO.CO', 'registrar': 'Example Registrar', 'creation_date': '2016-03-01'}",
     ["LottoGo", "EuroMillions draw tonight", "20 bets for GBP 2", "[ Register ]", "18+  T&C apply"]),
    ("https://tx.vc/o/b1a7b", "https://tx.vc/o/b1a7b",
     "Title: Unsubscribe\n\nYou have been opted out of marketing messages.",
     "{'domain_name': 'TX.VC', 'registrar': 'Example Registrar', 'creation_date': '2015-06-10'}",
     ["Unsubscribe", "You have been opted out."]),
    ("www.textcomp.com", "http://www.textcomp.com",
     "Title: TextComp\n\nWeekly GBP 250 prize draw. Text ENTER to 88877. 18+ only. "
     "Standard message rates apply.",
     "{'domain_name': 'TEXTCOMP.COM', 'registrar': 'Example Registrar', 'creation_date': '2012-01-20'}",
     ["TextComp", "Weekly GBP 250 draw", "Text ENTER to 88877", "18+"]),
]


def main():
    """Write the fake evidence (urls/, screens/, index.json, README) into fixture_evidence/."""
    (OUT / "urls").mkdir(parents=True, exist_ok=True)
    (OUT / "screens").mkdir(exist_ok=True)
    index = {}
    for url, final, text, whois, lines in PAGES:
        key = SMSPhishingDetector.url_key(url)
        rid = hashlib.sha1(key.encode()).hexdigest()[:16]
        img = Image.new("RGB", (768, 768), "white")
        draw = ImageDraw.Draw(img)
        for i, line in enumerate(lines):
            draw.text((60, 80 + i * 70), line, fill="black", font_size=36)
        img.save(OUT / "screens" / f"{rid}.png")
        rec = {
            "_fixture": "FIXTURE, không phải dữ liệu thật",
            "url": url,
            "normalized_url": url if "://" in url else "http://" + url,
            "final_url": final,
            "redirect_chain": [[final, 200]],
            "jina_content": text,
            "domain_info": whois,
            "screenshot": f"screens/{rid}.png",
            "collected_at": "FIXTURE",
        }
        (OUT / "urls" / f"{rid}.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        for k in (url, rec["normalized_url"], final):
            index[SMSPhishingDetector.url_key(k)] = rid
    (OUT / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    (OUT / "README.md").write_text(
        "# FIXTURE, không phải dữ liệu thật\n\n"
        "Nội dung trang, WHOIS, redirect và ảnh đều do `walkthrough/make_fixture.py` tự bịa để xem "
        "luồng chạy. Không URL nào được mở. Không dùng để đánh giá model.\n", encoding="utf-8")
    print("wrote", len(PAGES), "fixture records to", OUT)


if __name__ == "__main__":
    main()
