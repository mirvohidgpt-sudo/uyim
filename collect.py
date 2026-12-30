"""
E'lonlarni yig'ish va serverga yuklash. O'z kompyuteringizda ishga tushiriladi
(bepul PythonAnywhere tashqi saytlarga chiqa olmaydi, shuning uchun yig'ish serverda emas).

  python collect.py telegram result.json --username kanal_nomi   # Telegram Desktop eksporti (JSON)
  python collect.py csv elonlar.csv                              # Excel/CSV jadval
  python collect.py uybor --pages 5                              # Uybor.uz ochiq e'lonlari (sahifasiga 100 ta)
  python collect.py export data.json                             # serversiz rejim: ilova yonidagi fayl (GitHub Pages)
  python collect.py upload --url https://LOGIN.pythonanywhere.com --key IMPORT_KEY

Har bir buyruq natijani listings.json ga qo'shadi (takrorlar olib tashlanadi).
"""
import argparse
import csv
import hashlib
import json
import os
import sys
import time

from adparse import DISTRICTS, is_listing, parse_ad

OUT = "listings.json"


def load():
    return json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else []


def key(o):
    """Takrorni aniqlash: bir xil telefon + narx + maydon = bitta e'lon (turli kanallarda takrorlanadi)."""
    phone = (o.get("seller") or {}).get("phone", "")
    return (phone or o.get("id"), o.get("type"), round(o.get("price", 0)), o.get("area") or o.get("sot"))


def merge(new):
    items = load()
    seen = {key(o) for o in items}
    added = 0
    for o in new:
        if key(o) not in seen:
            seen.add(key(o))
            items.append(o)
            added += 1
    json.dump(items, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Qo'shildi: {added}, takror yoki to'liqmas: {len(new) - added}. Jami: {len(items)} -> {OUT}")


def flat(text):
    """Telegram eksportida matn satr yoki bo'laklar ro'yxati bo'ladi."""
    if isinstance(text, str):
        return text
    return "".join(p if isinstance(p, str) else p.get("text", "") for p in text or [])


def from_telegram(path, username, rate):
    data = json.load(open(path, encoding="utf-8"))
    name = username or data.get("name", "telegram")
    out, skipped = [], 0
    for m in data.get("messages", []):
        text = flat(m.get("text"))
        if m.get("type") != "message" or len(text) < 40:
            continue
        o = parse_ad(text, rate)
        if not is_listing(o):
            skipped += 1
            continue
        o["id"] = f"tg_{name}_{m['id']}"
        o["date"] = (m.get("date") or "")[:10]
        o["source"] = {"name": f"Telegram: @{username}" if username else "tg",
                       "url": f"https://t.me/{username}/{m['id']}" if username else ""}
        out.append(o)
    print(f"{path}: e'lon deb topildi {len(out)}, narx/joy/maydon aniqlanmadi {skipped}")
    return out


def truthy(v):
    v = str(v or "").strip().lower()
    return True if v in ("1", "ha", "да", "yes", "bor", "есть", "+") else False if v in ("0", "yo'q", "нет", "no", "-") else None


def from_csv(path, rate):
    """Ustunlar (hammasi shart emas): type, district, mahalla, lat, lng, price, area, sot, rooms, floor, floors, year,
    reno, market, material, mortgage, installment, barter, docs, lived, seller_type, seller_name, phone, source, url, desc"""
    out = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        sample = f.read(2048)
        f.seek(0)
        for i, r in enumerate(csv.DictReader(f, delimiter=";" if sample.count(";") > sample.count(",") else ",")):
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            o = parse_ad(" ".join(filter(None, [r.get("district"), r.get("desc")])), rate)   # tavsifdan topilganlari
            for k in ("type", "district", "mahalla", "reno", "market", "material", "desc"):
                if r.get(k):
                    o[k] = r[k]
            for k in ("lat", "lng", "price", "area", "sot", "rooms", "floor", "floors", "year"):
                if r.get(k):
                    try:
                        o[k] = float(r[k].replace(" ", "").replace(",", "."))
                        if k in ("rooms", "floor", "floors", "year"):
                            o[k] = int(o[k])
                    except ValueError:
                        pass
            if r.get("lat") and r.get("lng"):
                o.pop("approx", None)
            elif o.get("district") in DISTRICTS and "lat" not in o:
                o["lat"], o["lng"], o["approx"] = DISTRICTS[o["district"]][0], DISTRICTS[o["district"]][1], True
            for k in ("mortgage", "installment", "barter", "docs", "lived"):
                if truthy(r.get(k)) is not None:
                    o[k] = truthy(r.get(k))
            if r.get("phone") or r.get("seller_name"):
                o["seller"] = {"type": r.get("seller_type") or (o.get("seller") or {}).get("type"),
                               "name": r.get("seller_name", ""), "phone": r.get("phone", "")}
            o["source"] = {"name": r.get("source") or "site", "url": r.get("url", "")}
            o["id"] = "csv_" + hashlib.md5(json.dumps(r, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
            if is_listing(o):
                out.append(o)
            else:
                print(f"  {i + 2}-qator o'tkazib yuborildi: narx, joy yoki maydon yo'q")
    return out


UYBOR_API = "https://api.uybor.uz/api/v1/listings"
UYBOR_TYPES = {7: "apt", 8: "house", 11: "land"}          # sayt toifalari: kvartira, uy, yer uchastkasi
UYBOR_RENO = {"evro": "euro", "sredniy": "cos", "chernovaya": "box", "kapital": "cos", "custom": "des"}
UYBOR_MAT = {"kirpich": "brick", "panel": "panel", "monolit": "mono"}


def uybor_to_listing(o, rate=12100):
    """Uybor API yozuvini ilova formatiga o'tkazadi. Telefon API da yo'q (saytda tugma ortida) —
    faqat sotuvchi tavsifga o'zi yozgan bo'lsa olinadi; aks holda foydalanuvchi asl e'longa o'tadi."""
    typ = UYBOR_TYPES.get(o.get("categoryId") or (o.get("category") or {}).get("id"))
    price = (o.get("prices") or {}).get("usd") or (o.get("price") if o.get("priceCurrency") == "usd" else None)
    if not typ or not price or not o.get("lat") or not o.get("lng"):
        return None
    desc = (o.get("description") or "").strip()
    name = lambda x: ((x or {}).get("name") or {}).get("ru", "")
    extra = parse_ad(desc, rate)                                      # ipoteka, bo'lib to'lash, barter, hujjat...
    extra.pop("district", None)                                       # tavsifda qo'shni tuman tilga olinishi mumkin
    extra.update({k: v for k, v in parse_ad(name(o.get("district"))).items() if k == "district"})   # tuman — saytning o'z maydonidan
    r = {"id": f"uybor_{o['id']}", "type": typ, "lat": round(o["lat"], 5), "lng": round(o["lng"], 5), "price": float(price),
         "desc": desc[:1500], "date": (o.get("upAt") or o.get("createdAt") or "")[:10],
         "source": {"name": "Uybor", "url": f"https://uybor.uz/listings/{o['id']}"}}
    for k in ("district", "mortgage", "installment", "barter", "docs", "furniture", "lived", "year", "comm"):
        if k in extra:
            r[k] = extra[k]
    zone = name(o.get("zone"))
    if zone and not zone.lower().startswith("махаллинский сход"):
        r["mahalla"] = zone
    if o.get("squareGround"):
        r["sot"] = o["squareGround"]
    if typ != "land":
        r["area"] = o.get("square")
        room = str(o.get("room") or "")
        r["rooms"] = 1 if room == "studio" else int(room.rstrip("+")) if room.rstrip("+").isdigit() else None
        r["floors"] = o.get("floorTotal")
        if typ == "apt":
            r["floor"] = o.get("floor")
        r["reno"] = UYBOR_RENO.get(o.get("repair"))
        r["material"] = UYBOR_MAT.get(o.get("foundation"))
        r["market"] = "new" if o.get("isNewBuilding") else "sec"
    u = o.get("user") or {}
    org = (u.get("organization") or {}).get("name")
    who = org if isinstance(org, str) else (u.get("displayName") or "")
    phone = (extra.get("seller") or {}).get("phone", "")
    r["seller"] = {"type": "realtor" if u.get("role") == "agent" else "owner" if u.get("role") == "private" else None,
                   "name": "" if who == "Без имени" else who.strip(), "phone": phone}
    media = o.get("media") or []
    if media and media[0].get("url"):
        r["photo"] = media[0]["url"] + "?width=660&height=460"
    return {k: v for k, v in r.items() if v is not None} if (r.get("area") or r.get("sot")) else None


def from_uybor(pages, rate):
    """Saytning o'z ochiq API sidan o'qiydi: Toshkent shahri, sotuv. Sekin va oz so'rov bilan (sahifalar orasida 1.5 s)."""
    import requests
    out = []
    for cat in UYBOR_TYPES:
        for page in range(1, pages + 1):
            r = requests.get(UYBOR_API, timeout=30, headers={"User-Agent": "Mozilla/5.0"}, params={
                "mode": "search", "limit": 100, "page": page, "order": "upAt", "operationType__eq": "sale", "region__eq": 13,
                "category__eq": cat, "embed": "category,district,zone,media,user,user.organization"})
            r.raise_for_status()
            rows = r.json().get("results") or []
            out += [x for x in (uybor_to_listing(o, rate) for o in rows) if x]
            print(f"uybor: toifa {cat}, {page}-sahifa, {len(rows)} ta")
            if len(rows) < 100:
                break
            time.sleep(1.5)
    return out


def export(path, rate, minimum):
    """Ilova to'g'ridan-to'g'ri o'qiydigan fayl. Yig'ish muvaffaqiyatsiz bo'lsa (e'lon kam) eski fayl ustidan yozmaydi."""
    items = load()
    if len(items) < minimum:
        sys.exit(f"Faqat {len(items)} ta e'lon yig'ildi (kamida {minimum} kerak) — {path} o'zgartirilmadi.")
    for o in items:
        o["desc"] = (o.get("desc") or "")[:600]
    json.dump({"rate": rate, "updated": time.strftime("%Y-%m-%d"), "items": items}, open(path, "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(f"{path}: {len(items)} ta e'lon, {os.path.getsize(path) // 1024} KB")


def upload(url, secret):
    import requests
    items = load()
    for i in range(0, len(items), 300):
        r = requests.post(url.rstrip("/") + "/api/import", json=items[i:i + 300], headers={"X-Import-Key": secret}, timeout=60)
        r.raise_for_status()
        print("Yuklandi:", r.json())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("telegram"); a.add_argument("file"); a.add_argument("--username", default=""); a.add_argument("--rate", type=float, default=12100)
    a = sub.add_parser("csv"); a.add_argument("file"); a.add_argument("--rate", type=float, default=12100)
    a = sub.add_parser("uybor"); a.add_argument("--pages", type=int, default=3); a.add_argument("--rate", type=float, default=12100)
    a = sub.add_parser("export"); a.add_argument("file"); a.add_argument("--rate", type=float, default=12100); a.add_argument("--min", type=int, default=50)
    a = sub.add_parser("upload"); a.add_argument("--url", required=True); a.add_argument("--key", required=True)
    args = ap.parse_args()
    if args.cmd == "telegram":
        merge(from_telegram(args.file, args.username.lstrip("@"), args.rate))
    elif args.cmd == "uybor":
        merge(from_uybor(args.pages, args.rate))
    elif args.cmd == "export":
        export(args.file, args.rate, args.min)
    elif args.cmd == "csv":
        merge(from_csv(args.file, args.rate))
    else:
        upload(args.url, args.key)
