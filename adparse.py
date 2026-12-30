"""E'lon matnidan (o'zbek lotin/kirill, rus) maydonlarni ajratib oladi.
Toshkent e'lonlaridagi odatiy yozuvlar: "3/4/9" = xona/qavat/qavatlar, "68 кв", "6 соток", "$85 000", "ипотека", "евроремонт"...
"""
import hashlib
import re

RATE = 12100  # 1 $ = so'm; so'mdagi narxni dollarga o'tkazish uchun

DISTRICTS = {
    "yt": (41.300, 69.485, ["янги тошкент", "янги ташкент", "новый ташкент", "нового ташкента", "новом ташкенте", "yangi toshkent", "new tashkent"]),
    "yun": (41.365, 69.288, ["юнусабад", "юнусобод", "yunusobod", "yunusabad"]),
    "mul": (41.338, 69.337, ["мирзо улугбек", "мирзо-улугбек", "м.улугбек", "mirzo ulug", "мирзо улуғбек", "ттз", "ttz"]),
    "yash": (41.293, 69.345, ["яшнабад", "яшнобод", "yashnobod", "yashnabad", "хамза"]),
    "mir": (41.288, 69.290, ["мирабад", "миробод", "mirobod", "mirabad"]),
    "yak": (41.283, 69.252, ["яккасарай", "яккасарой", "yakkasaroy", "yakkasaray", "ракат", "rakat"]),
    "chi": (41.272, 69.205, ["чиланзар", "чилонзор", "chilonzor", "chilanzar"]),
    "uch": (41.298, 69.172, ["учтепа", "учтепин", "uchtepa"]),
    "shay": (41.325, 69.232, ["шайхантахур", "шайхонтохур", "шайхонтоҳур", "shayxontohur", "shayhontohur", "чорсу", "chorsu"]),
    "olm": (41.352, 69.215, ["алмазар", "олмазор", "olmazor", "almazar", "кора сарой", "қорасарой", "qorasaroy"]),
    "ser": (41.225, 69.215, ["сергели", "сергили", "sergeli", "sirg'ali", "сирғали"]),
    "yan": (41.195, 69.252, ["янгихаёт", "янги хаёт", "янги хайот", "янги ҳаёт", "yangihayot", "yangi hayot"]),
    "bek": (41.238, 69.337, ["бектемир", "bektemir"]),
}
LANDMARKS = {  # mo'ljal -> (lat, lng); ro'yxatni o'zingiz kengaytiring
    "чорсу": (41.3265, 69.2356), "chorsu": (41.3265, 69.2356), "ойбек": (41.2952, 69.2731), "oybek": (41.2952, 69.2731),
    "минор": (41.3345, 69.2829), "minor": (41.3345, 69.2829), "новза": (41.2925, 69.2235), "novza": (41.2925, 69.2235),
    "буюк ипак": (41.3270, 69.3290), "buyuk ipak": (41.3270, 69.3290), "беруний": (41.3445, 69.2060), "beruniy": (41.3445, 69.2060),
    "куйлюк": (41.2440, 69.3350), "qo'yliq": (41.2440, 69.3350), "бодомзор": (41.3380, 69.2850), "bodomzor": (41.3380, 69.2850),
    "тинчлик": (41.3385, 69.2150), "tinchlik": (41.3385, 69.2150), "дустлик": (41.2940, 69.3230), "do'stlik": (41.2940, 69.3230),
}
NEG = r"(?:нет|йук|йўқ|йуқ|yo'?q|без|not|кроме|olinmaydi|берилмайди|berilmaydi|не\s+подходит|не\s+проходит)"


def _flag(text, pattern):
    """True / False / None: so'z bor, inkor bilan bor, umuman yo'q."""
    m = re.search(pattern, text)
    if not m:
        return None
    # inkor faqat shu so'z turgan gap bo'lagi ichida qidiriladi ("ипотека бор, рассрочка йўқ")
    a = max(text.rfind(c, 0, m.start()) for c in ",.;!\n") + 1
    ends = [i for i in (text.find(c, m.end()) for c in ",.;!\n") if i != -1]
    clause = text[a: min(ends) if ends else len(text)]
    return not re.search(NEG, clause)


def _num(s):
    return float(re.sub(r"[^\d.,]", "", s).replace(",", ".") or 0)


def parse_ad(text, rate=RATE):
    raw = text or ""
    t = re.sub(r"[ʻʼ‘’`]", "'", raw.lower()).replace("\u00a0", " ")
    o = {"desc": raw.strip()[:1500]}

    # tur
    if re.search(r"участок|участка|uchastka|yer\s+sotil|ер\s+сотил|земл", t) and not re.search(r"квартир|kvartira|дом\b|hovli|ховли|ҳовли", t):
        o["type"] = "land"
    elif re.search(r"\bдом\b|hovli|ховли|ҳовли|коттедж|kottej|участок\s+с\s+домом", t):
        o["type"] = "house"
    else:
        o["type"] = "apt"

    # 3/4/9 -> xona / qavat / qavatlar
    m = re.search(r"(?<![\d/.])(\d)\s*/\s*(\d{1,2})\s*/\s*(\d{1,2})(?![\d/.])", t)
    if m and int(m.group(2)) <= int(m.group(3)):
        o["rooms"], o["floor"], o["floors"] = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.search(r"(\d)\s*[- ]?(?:х\s*)?(?:комн|xona|хона)", t)
        if m:
            o["rooms"] = int(m.group(1))
        m = re.search(r"(\d{1,2})\s*[- ]?(?:этаж|qavat|қават)\w*\s*(?:из|/)?\s*(\d{1,2})?", t)
        if m:
            o["floor"] = int(m.group(1))
            if m.group(2):
                o["floors"] = int(m.group(2))

    m = re.search(r"(\d{1,3}(?:[.,]\d)?)\s*(?:сот|sot)", t)
    if m:
        o["sot"] = _num(m.group(1))
    m = re.search(r"(\d{2,4}(?:[.,]\d)?)\s*(?:квадрат|kvadrat|кв(?!арт)\.?\s*м?|м2|м²|m2|m²|kv(?!art)\.?\s*m?)", t)
    if m:
        o["area"] = _num(m.group(1))

    # narx
    m = re.search(r"(?:\$\s*([\d][\d\s.,]{2,}))|(?:([\d][\d\s.,]{2,})\s*(?:\$|у\.?\s?е|y\.?\s?e\b|usd|доллар|dollar))", t)
    if m:
        v = re.sub(r"[^\d]", "", m.group(1) or m.group(2))
        if v:
            o["price"] = int(v)
    if "price" not in o:
        m = re.search(r"(\d{1,3})\s*(?:минг|ming|тыс)\w*\s*(?:\$|у\.?\s?е|y\.?\s?e|доллар|dollar)?", t)
        if m and re.search(r"\$|у\.?\s?е|y\.?e|доллар|dollar", t[m.start(): m.end() + 12]):
            o["price"] = int(m.group(1)) * 1000
    if "price" not in o:
        m = re.search(r"([\d][\d\s]{6,})\s*(?:сум|сўм|so'm|sum\b|uzs)", t)
        if m:
            o["price"] = round(int(re.sub(r"\D", "", m.group(1))) / rate / 100) * 100
            o["price_from_uzs"] = True
        else:
            m = re.search(r"(\d+(?:[.,]\d+)?)\s*(млрд|mlrd|млн|mln)\s*(?:сум|сўм|so'm|sum)?", t)
            if m:
                o["price"] = round(_num(m.group(1)) * (1e9 if m.group(2) in ("млрд", "mlrd") else 1e6) / rate / 100) * 100
                o["price_from_uzs"] = True

    # tuman va joy
    for did, (lat, lng, keys) in DISTRICTS.items():
        if any(k in t for k in keys):
            o["district"] = did
            break
    pos = next((c for k, c in LANDMARKS.items() if k in t), None)
    if pos is None and "district" in o:
        pos = DISTRICTS[o["district"]][:2]
    if pos:
        h = hashlib.md5(raw.encode()).digest()  # bir xil e'lon doim bir joyga tushadi
        o["lat"] = round(pos[0] + (h[0] / 255 - .5) * .012, 5)
        o["lng"] = round(pos[1] + (h[1] / 255 - .5) * .016, 5)
        o["approx"] = True

    # ta'mir
    for key, pat in (("des", r"дизайнер|dizayner|авторск"), ("euro", r"евро|yevro|evro\s*remont|euro"),
                     ("box", r"коробка|korobka|qora\s+suvoq|кора\s+сувок|черновая|без\s+отделки"),
                     ("none", r"без\s+ремонта|ta'mirsiz|таъмирсиз|ремонтсиз|remontsiz|требует\s+ремонта|ta'mir\s+talab"),
                     ("cos", r"средн\w+\s+ремонт|o'rta\w*\s+(?:ta'mir|remont)|урта\s+ремонт|ўрта\s+таъмир|косметич|жилое\s+состояние")):
        if re.search(pat, t):
            o["reno"] = key
            break

    o["mortgage"] = _flag(t, r"ипотек(?!а\s*банк)|ipoteka(?!\s*bank)")   # "Ипотека банк" — bank nomi, shart emas
    o["installment"] = _flag(t, r"рассрочк|rassrochka|bo'lib\s+to'la|бўлиб\s+тўла|булиб\s+тула|muddatli\s+to'lov")
    o["barter"] = _flag(t, r"бартер|barter|обмен|ayirbosh|айирбош")
    o["furniture"] = _flag(t, r"мебел|mebel")
    if re.search(r"документы\s+готов|hujjat\w*\s+tayyor|ҳужжат\w*\s+тайёр|кадастр\s+(?:есть|бор|готов)|kadastr\w*\s+(?:bor|tayyor)", t):
        o["docs"] = True

    if re.search(r"новостройк|yangi\s+bino|янги\s+бино|\bжк\b|\btjm\b", t):
        o["market"] = "new"
    elif re.search(r"вторич|ikkilamchi|иккиламчи", t):
        o["market"] = "sec"
    if re.search(r"никто\s+не\s+жи[лв]|не\s+жили|yashalmagan|яшалмаган|hech\s+kim\s+yashamagan", t):
        o["lived"] = False
    elif re.search(r"жилая|жилое|yashab\s+turib|яшаб", t):
        o["lived"] = True
    for key, pat in (("brick", r"кирпич|g'isht|ғишт|гишт"), ("panel", r"панел|panel"), ("mono", r"монолит|monolit")):
        if re.search(pat, t):
            o["material"] = key
            break
    m = re.search(r"((?:19[5-9]|20[0-2])\d)\s*[- ]?(?:год|г\.|yil|йил)", t)
    if m:
        o["year"] = int(m.group(1))

    if o["type"] != "apt":
        comm = {"gas": bool(re.search(r"\bгаз|\bgaz", t)), "water": bool(re.search(r"\bвода|\bsuv\b|\bсув\b", t)),
                "el": bool(re.search(r"\bсвет|электр|elektr|svet", t)), "sew": bool(re.search(r"канализ|kanaliz", t))}
        if any(comm.values()):  # hech biri tilga olinmagan bo'lsa — "ko'rsatilmagan"
            o["comm"] = comm

    # sotuvchi
    phones = []
    for m in re.finditer(r"(?:\+?998[\s\-()]*)?\(?(\d{2})\)?[\s\-]*(\d{3})[\s\-]*(\d{2})[\s\-]*(\d{2})(?!\d)", raw):
        p = "+998 %s %s-%s-%s" % m.groups()
        if p not in phones and m.group(1) in ("20", "33", "50", "55", "70", "71", "77", "78", "88", "90", "91", "93", "94", "95", "97", "98", "99"):
            phones.append(p)
    stype = "owner" if re.search(r"собственник|хозяин|хозяйка|egasi|эгаси|o'zimniki|без\s+посредник|vositachisiz", t) else \
        "realtor" if re.search(r"риэлтор|риелтор|агентств|makler|маклер|rieltor", t) else \
        "dev" if re.search(r"застройщик|quruvchi|отдел\s+продаж", t) else None
    if phones or stype:
        o["seller"] = {"type": stype, "name": "", "phone": phones[0] if phones else "", "phones": phones}
    return {k: v for k, v in o.items() if v is not None}


def is_listing(o):
    """Xaritaga chiqarish uchun yetarlimi: narx, joy va maydon."""
    return bool(o.get("price") and o.get("lat") and (o.get("area") or o.get("sot")))


if __name__ == "__main__":
    import json, sys
    print(json.dumps(parse_ad(sys.stdin.read()), ensure_ascii=False, indent=1))
