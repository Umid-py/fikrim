# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Tashkilot egasi / rahbari (asosiy xaridor).** Xususiy klinika, kafe, restoran, o'quv markazi, game center, go'zallik saloni va shu kabi xizmat ko'rsatuvchi joy egasi. Mijozlari nima deyotganini janjal yoki ijtimoiy tarmoqdagi shikoyatga aylanmasdan oldin bilmoqchi. Kabinetga kiradi, QR kodni chiqarib joyiga qo'yadi, fikrlarni va toifalar bo'yicha diagrammani ko'radi.
- **Mijoz / bemor / o'quvchi (fikr yozuvchi).** Joyda turib, telefonida QR kodni skanerlaydi. Ro'yxatdan o'tmaydi, ilova o'rnatmaydi. Fikrini yozadi, xohlasa rasm qo'shadi va ~30 soniyada ketadi. Asosiy hissi — xavotir: "yozganimni bilib qolishmaydimi?".
- **Bosh sahifa mehmoni.** Fikrim haqida eshitgan, sinab ko'rishni o'ylayotgan tashkilot egasi.

## Product Purpose

Har qanday xizmat ko'rsatuvchi tashkilotga mijozlardan to'liq anonim fikr yig'ish va uni sun'iy intellekt yordamida tartibga solish imkonini beradi. Muvaffaqiyat: mijoz qo'rqmasdan rost gapiradi, rahbar muammoni erta, arzon bosqichda biladi.

## Positioning

Anonimlik va'da emas, texnik kafolat: akkaunt yo'q, xom IP saqlanmaydi (faqat tuzlangan hash), rasmdan EXIF/GPS o'chiriladi, fayl nomi tasodifiyga almashtiriladi. Fikrni faqat tashkilot egasi ko'radi. Gemini har bir fikrni 5 toifaga ajratadi, "asosiy" toifa tashkilot sohasiga moslashadi.

## Operating Context

- Mijoz tomoni: telefon, ko'pincha joyda (shifoxona xonasi, kafe stoli, o'quv xonasi), bir qo'l bilan, tez.
- Rahbar tomoni: kompyuter yoki telefon, kabinet sahifasi; QR PNG yuklab olinadi va chop etiladi.
- QR odati aholida to'lov tizimlari orqali shakllangan.

## Capabilities and Constraints

- Django + server-rendered shablonlar; Vercel (Hobby), Supabase PostgreSQL, Cloudflare R2, Gemini API.
- Til: o'zbek (lotin). Boshqa tillar hozircha yo'q.
- Tashkilot turlari: 12 soha, ~90 tur (`organizations/org_types.py`).
- Toifalar: xodimlar, sharoit, asosiy (sohaga mos nom), moliyaviy, boshqa.
- Rasm: 10 tagacha; Vercel so'rov limiti 4.5 MB.
- Rejada (hali yo'q, va'da qilinmasin): har xona uchun alohida QR, bildirishnomalar, PDF hisobot, menejer rollari, filiallar, fikrim.uz domeni.

## Brand Commitments

- Nom: **Fikrim**. Shior: "you say we do". Logo belgisi va ranglari qayta chizilishi mumkin (foydalanuvchi tasdiqlagan: faqat nom majburiy).
- Narx: **hozircha bepul** — saytda shunday aniq yozish mumkin.
- Ovoz: oddiy, samimiy o'zbekcha; texnik kafolatni aniq faktlar bilan aytadi, hype yo'q.

## Evidence on Hand

- `Fikrim-taqdimot.pdf` — muammo, yechim, anonimlik kafolatlari, AI toifalash, biznes model.
- `fikrim.jpg`, `static/logo.png` — eski logo.
- Mijozlar, foydalanuvchi soni, sharhlar, hamkor logolari **yo'q** — o'ylab topilmasin. Diagrammadagi raqamlar faqat "namuna" deb belgilangan holda ishlatiladi.

## Product Principles

1. Mijozning xavfsizligi birinchi: anonimlik har ekranda his qilinsin.
2. Mijoz uchun 30 soniya: hech qanday ortiqcha qadam yo'q.
3. Rahbar uchun aniqlik: muammo qayerda ekanini bir qarashda ko'rsatish.
4. Har qanday soha uchun: matn va toifalar shifoxonaga bog'lanib qolmasin.

## Accessibility & Inclusion

Mijoz tomoni turli yoshdagi odamlar uchun, ko'pincha past sifatli telefonlarda: katta bosish maydonlari, yuqori kontrast, sekin internetda ham yengil sahifa.
