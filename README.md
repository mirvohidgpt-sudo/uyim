# Uyim — to'liq tekin variant (GitHub)

Server yo'q, to'lov yo'q, kompyuter yoniq turishi shart emas.
- **GitHub Pages** mini-ilovani (`index.html`) tarqatadi.
- **GitHub Actions** har kuni soat 06:00 da Uybor.uz e'lonlarini yig'ib, `data.json` ni yangilaydi.
- **Telegram bot** tugmasi shu sahifani ochadi.

## O'rnatish (15 daqiqa)
1. github.com da ro'yxatdan o'ting (bepul).
2. **New repository** → nomi `uyim` → **Public** → Create repository.
3. «uploading an existing file» havolasini bosing → shu papkadagi **hamma fayl va papkalarni** sudrab tashlang → Commit changes.
   `.github` papkasi yuklanmagan bo'lsa: Add file → Create new file → nomiga `.github/workflows/kunlik.yml` deb yozing →
   `kunlik-nusxa.txt` ichidagini nusxalab qo'ying → Commit.
4. **Settings → Pages** → Source: «Deploy from a branch» → Branch: `main`, papka `/ (root)` → Save.
   1–2 daqiqadan so'ng ilova manzili: `https://LOGIN.github.io/uyim/`
5. **Actions** bo'limi → (so'rasa, workflowlarni yoqing) → «Kunlik yangilash» → **Run workflow**.
   Yashil belgi chiqsa — e'lonlar to'liq yangilandi va bundan keyin har kuni o'zi yangilanadi.
6. Telegram: @BotFather → `/newbot` → nom bering. Keyin `/setmenubutton` → botni tanlang →
   manzil: `https://LOGIN.github.io/uyim/` → tugma nomi: `Uy qidirish`.
   Bot chatidagi menyu tugmasi ilovani ochadi.

## 5-qadam qizil chiqsa
Uybor GitHub serverlariga javob bermagan bo'lishi mumkin (ular chet elda). Ilova baribir ishlaydi — oxirgi muvaffaqiyatli
`data.json` qoladi. Yechim: e'lonlarni o'z kompyuteringizda yig'ib (`python collect.py uybor --pages 25`, so'ng
`python collect.py export data.json`), `data.json` ni GitHub'ga qo'lda yuklash.

## Bu variantda nima yo'q
Server bo'lmagani uchun: «mos e'lon chiqsa xabar berish», «e'lon berish» va «shikoyat» tugmalari yashirilgan,
bot `/start` ga javob yozmaydi (faqat menyu tugmasi ishlaydi). Bular kerak bo'lsa — `uyim-bot.zip` dagi server varianti.

## Eslatma
E'lon ma'lumotlari va rasmlari Uybor.uz niki (rasmlar ularning serveridan ko'rsatiladi). Ommaga keng chiqarishdan oldin
ularning qoidalarini ko'ring yoki ruxsat so'rang. Telefon raqami faqat sotuvchi tavsifga yozgan bo'lsa chiqadi —
qolganida foydalanuvchi «E'lonning o'ziga o'tish» orqali saytda ko'radi.
