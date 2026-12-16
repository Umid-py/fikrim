# Fikrim — Loyiha arxitekturasi va infratuzilma qo‘llanmasi

**Fikrim** — shifoxona, kafe, restoran, o‘quv markazi, game center va boshqa tashkilotlar uchun QR kod orqali mijozlardan mutlaqo anonim fikr-mulohaza va rasm qabul qiluvchi, ularni Gemini AI yordamida avtomatik toifalarga ajratuvchi Django veb-ilovasi.

---

## 1. Umumiy arxitektura

```mermaid
flowchart LR
    Mijoz["Mijoz (Telefon / QR)"] -->|1. HTTPS so'rov| Vercel["Vercel (Django WSGI + CDN)"]
    Rahbar["Rahbar / Admin"] -->|1. HTTPS so'rov| Vercel

    Vercel -->|2. SQL so'rovlar / Pooler 6543| Supabase[("Supabase PostgreSQL")]
    Vercel -->|3. EXIF tozalangan JPEG yuklash| R2["Cloudflare R2 (Object Storage)"]
    Vercel -->|4. Matnni tasniflash| Gemini["Google Gemini API"]

    Rahbar -->|5. Rasmlarni to'g'ridan-to'g'ri ko'rish| R2
```

### Tizim qismlari va vazifalari

| Qism | Nima ish bajaradi? | Loyihadagi asosiy fayllar |
| :--- | :--- | :--- |
| **Django (Backend + UI)** | Autentifikatsiya, tashkilotlarni boshqarish, dinamik QR kod (PNG) generatsiyasi, rasmni EXIF/GPS dan tozalash, AI toifalashni boshqarish, Chart.js grafiklar uchun ma’lumot tayyorlash | [`core/settings.py`](core/settings.py), [`organizations/views.py`](organizations/views.py), [`organizations/models.py`](organizations/models.py), [`organizations/images.py`](organizations/images.py), [`organizations/utils.py`](organizations/utils.py) |
| **Vercel** | Django ilovasini **Fluid Compute** (Python serverless funksiya) sifatida ishlatadi, statik fayllarni (`static/logo.png`, CSS) CDN orqali tarqatadi, HTTPS va domenni (`*.vercel.app`) ta’minlaydi | [`core/wsgi.py`](core/wsgi.py), [`requirements.txt`](requirements.txt), [`runtime.txt`](runtime.txt) |
| **Supabase** | **PostgreSQL** ma’lumotlar bazasi vazifasini bajaradi: foydalanuvchilar, tashkilotlar (`Organization`), xonalar (`Room`), fikrlar (`Feedback`), rasm manzillari (`FeedbackImage`) va toifa natijalari (`category`, `classified_at`) shu yerda saqlanadi | [`core/settings.py`](core/settings.py) (`DATABASE_URL` / `POSTGRES_URL`) |
| **Cloudflare R2** | Mijoz yuborgan rasmlarni (faylning o‘zini) S3-mos API orqali saqlaydi va tashqi trafik to‘lovisiz (`pub-*.r2.dev`) brauzerga uzatadi. Vercel diski *read-only* bo‘lgani uchun rasmlar shu yerda saqlanadi | [`core/settings.py`](core/settings.py) (`S3Storage`), [`organizations/images.py`](organizations/images.py) |
| **Google Gemini API** | Fikr matnini 5 ta toifadan biriga ajratadi: `xodimlar`, `sharoit`, `asosiy`, `moliyaviy`, `boshqa`. `asosiy` — tashkilotning bosh xizmati, nomi va Gemini ko‘rsatmasi sohaga moslanadi (shifoxona — tibbiy xizmat, kafe — taom sifati, o‘quv markazi — ta’lim sifati) | [`organizations/utils.py`](organizations/utils.py) (`classify_feedback`), [`organizations/org_types.py`](organizations/org_types.py) |


### Tashkilot turlari

Turlar ro‘yxati [`organizations/org_types.py`](organizations/org_types.py) da, OKED (NACE Rev.2) ning mijozga xizmat ko‘rsatuvchi bo‘limlari asosida 12 ta sohaga guruhlangan: tibbiyot, umumiy ovqatlanish, ta’lim, ko‘ngilochar, go‘zallik va sport, savdo, mehmonxona, transport, bank va moliya, davlat xizmatlari, maishiy xizmatlar, boshqa. Yangi tur qo‘shish uchun shu faylga bitta qator yozish kifoya (migratsiya `choices` o‘zgargani uchun kerak bo‘ladi, lekin bazaga ta’sir qilmaydi).

---

## 2. Ishlar amalda qanday bajariladi?

### A. Rahbar tashkilot yaratishi va QR kod olishi
1. Rahbar Vercel’da ishlayotgan saytga kirib ro‘yxatdan o‘tadi (`/register/`) va tizimga kiradi.
2. Yangi tashkilot qo‘shadi (`/add/`) — ma’lumot **Supabase PostgreSQL** ga yoziladi.
3. Tashkilot sahifasida (`/org/<uuid>/`) QR kod so‘ralganda Django `organization_qr` view’i QR rasmni xotirada (`BytesIO`) generatsiya qilib PNG qaytaradi — QR fayli diskda yoki R2’da saqlanmaydi.

### B. Mijoz fikr va rasm yuborishi
1. Mijoz QR kodni skaner qiladi va `/feedback/<uuid>/` sahifasini ochadi (login talab qilinmaydi).
2. Matn va ixtiyoriy ravishda 10 tagacha rasm tanlab yuboradi.
3. **Anonimlashtirish va rasmni tayyorlash (`organizations/images.py`):**
   - `validate_images()` rasmlar soni (`MAX_IMAGES = 10`) va umumiy hajmini (`MAX_TOTAL_MB = 50`) tekshiradi *(eslatma: Vercel HTTP limiti 4.5 MB bo‘lgani uchun amalda yuklama 4.5 MB dan oshmasligi kerak)*.
   - `sanitize_image()` har bir rasmni Pillow orqali qayta chizib, **EXIF/GPS/telefon ma’lumotlarini o‘chiradi**, uzun tomonini `1600px` gacha kichraytiradi, JPEG (`quality=82`) ga aylantiradi va fayl nomini tasodifiy UUID ga almashtiradi.
4. **Saqlash:**
   - Fikr matni (`Feedback`) **Supabase PostgreSQL** ga yoziladi (dastlab `category='boshqa'`, `classified_at=NULL`).
   - Tayyorlangan JPEG fayl `django-storages` (`boto3`) orqali **Cloudflare R2** ga yuklanadi; uning fayl yo‘li `FeedbackImage` jadvaliga saqlanadi.
5. **AI toifalash (`organizations/utils.py`):**
   - `classify_feedback_async()` Gemini API (`gemini-3.5-flash`) ga so‘rov yuboradi va natijaga qarab `Feedback.category` hamda `classified_at` ni yangilaydi.
   - Agar chaqiruv yiqilsa yoki uzilib qolsa, `classified_at` `NULL` bo‘lib qoladi — bunday fikrlarni keyinroq `python manage.py classify_pending` buyrug‘i qayta tasniflaydi.

### C. Rahbar tahlilni ko‘rishi
1. Rahbar `/org/<uuid>/` sahifasini ochadi.
2. Django **Supabase** dan toifalar bo‘yicha statistika (`Count('id')`) va fikrlarni (`prefetch_related('images')`) oladi.
3. Rasmlar esa to‘g‘ridan-to‘g‘ri **Cloudflare R2** ommaviy URL’i orqali yuklanadi (Vercel’dan qo‘shimcha trafik ketmaydi).
4. Frontend’da **Chart.js** Donut va Bar diagrammalarni chizadi.


### D. Kabinet paneli va AI tavsiyalari
1. `/org/<uuid>/?davr=kun|oy|6oy|yil|hammasi` — davr bo'yicha statistika, oldingi teng davrga solishtirish, dinamika grafigi ([`organizations/periods.py`](organizations/periods.py)), fikrlarni qidirish (`q`), saralash (`tartib`) va 20 talab sahifalash.
2. "Tavsiya olish" tugmasi `POST /org/<uuid>/tavsiya/` ga yuboriladi. [`organizations/ai_advice.py`](organizations/ai_advice.py) davrdagi eng yangi 150 ta fikrni va toifa statistikasini Gemini'ga yuboradi va javobni qat'iy JSON tuzilmada (xulosa, muammolar, amallar, kuchli tomonlar) oladi.
3. Javob tekshirilib `Recommendation` jadvaliga saqlanadi. Davrda yangi fikr bo'lmasa qayta so'rov yuborilmaydi (kvota tejaladi); har davr uchun oxirgi 5 ta tavsiya saqlanadi.


### E. Kirish va ro'yxatdan o'tish
1. [django-allauth](https://docs.allauth.org/) orqali: faqat email + parol yoki Google. Username yo'q.
2. Ro'yxatdan o'tganda emailga tasdiqlash kodi yuboriladi (Gmail SMTP, `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD`). Kod kiritilmaguncha hisobga kirib bo'lmaydi. Parolni tiklash ham kod orqali.
3. Google emaili tasdiqlangan hisoblanadi; shu email bilan ochilgan hisob bo'lsa, Google orqali kirish o'sha hisobga ulanadi.
4. Founder paneli `FOUNDER_EMAILS` dagi **tasdiqlangan** emailga ochiladi ([`organizations/founder.py`](organizations/founder.py), `is_founder`). Tasdiqlanmagan email hech qanday huquq bermaydi.
5. Sahifa shablonlari: `templates/account/`, `templates/socialaccount/`, umumiy maket `templates/allauth/layouts/base.html`, xatlar `templates/account/email/`.

---

## 3. Vercel + Supabase + Cloudflare R2 qanday ulanadi?

- **Vercel ↔ Supabase:**
  - Vercel Functions **IPv4** tarmog‘ida ishlaydi, Supabase’ning oddiy *Direct connection* manzili (`db.<ref>.supabase.co:5432`) esa ko‘pincha IPv6 bo‘ladi.
  - Shu sabab Vercel’dagi `DATABASE_URL` ga Supabase’ning **Connection Pooler** manzili (`...pooler.supabase.com:6543`) qo‘yiladi.
  - [`core/settings.py`](core/settings.py) ichidagi `_db_from_url()` port `6543` (Transaction Pooler / PgBouncer) ekanini aniqlab, avtomatik ravishda `DISABLE_SERVER_SIDE_CURSORS = True`, `CONN_MAX_AGE = 0` va `sslmode = 'require'` ni yoqadi.
- **Vercel ↔ Cloudflare R2:**
  - `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_NAME`, `R2_ENDPOINT_URL`, `R2_PUBLIC_DOMAIN` o‘zgaruvchilari to‘ldirilganda Django barcha `ImageField` yuklamalarini avtomatik R2 bucket’ga yuboradi.

---

## 4. Free planlardagi limitlar (2026 holatiga ko‘ra)

### 1) Vercel — **Hobby (Free)** plan
| Ko‘rsatkich | Bepul limit | Izoh / Loyihaga ta’siri |
| :--- | :--- | :--- |
| **Function Invocations** | **1,000,000 ta / oy** | Har bir dinamik sahifa/POST so‘rovi 1 ta chaqiruv |
| **Active CPU Time** | **4 CPU-soat / oy** | Faqat Python kod hisob-kitob qiladigan vaqt o‘lchanadi (DB/API kutish vaqti hisoblanmaydi) |
| **Provisioned Memory** | **360 GB-soat / oy** | Hobby’da funksiya **1 vCPU / 2 GB RAM** da ishlaydi |
| **Execution Timeout** | **300 soniya** (5 daqiqa) | Gemini + R2 so‘rovlari uchun bemalol yetadi |
| **Python Bundle hajmi** | **500 MB** (ochilgan holda) | Django + Pillow + boto3 + qrcode bemalol sig‘adi |
| **HTTP Request/Response Body** | **4.5 MB** | **Muhim cheklov:** bitta so‘rovda 4.5 MB dan katta rasm(lar) yuborilsa `413` xato beradi |
| **Fast Data Transfer (Egress)** | **100 GB / oy** | CDN so‘rovlari: **1,000,000 / oy**, Fast Origin Transfer: **10 GB / oy** |
| **Limit tugasa nima bo‘ladi?** | Qat’iy to‘xtaydi | Qo‘shimcha pul yechilmaydi; keyingi billing oyida tiklanadi |

### 2) Supabase — **Free** plan
| Ko‘rsatkich | Bepul limit | Izoh / Loyihaga ta’siri |
| :--- | :--- | :--- |
| **PostgreSQL hajmi** | **500 MB** | Rasmlar R2’da saqlangani uchun bazada faqat matn yozuvlari turadi — yuz minglab fikrga yetadi |
| **Hisoblash resursi** | Shared CPU, **500 MB RAM** | Kichik va o‘rta yuklama uchun yetarli |
| **Egress (trafik)** | **5 GB** standart + **5 GB** cached / oy | DB so‘rovlari matn bo‘lgani uchun odatda kam sarflanadi |
| **Faol loyihalar** | Maks. **2 ta** loyiha | Bir tashkilot (organization) hisobida |
| **Faolsizlik pauzasi** | **7 kun (1 hafta)** | 7 kun hech qanday so‘rov kelmasa baza avtomatik **Pause** bo‘ladi (ma’lumotlar o‘chmaydi, dashboard’dan qayta yoqiladi) |
| **Supabase Storage** *(ishlatilsa)* | **1 GB** hajm, bitta fayl maks. **50 MB** | Agar R2 o‘rniga Supabase Storage ishlatilsa amal qiladi |

### 3) Cloudflare R2 — **Free Tier** (doimiy oylik kvota)
| Ko‘rsatkich | Bepul limit | Izoh / Loyihaga ta’siri |
| :--- | :--- | :--- |
| **Saqlash hajmi (Standard)** | **10 GB / oy** | `sanitize_image()` rasmni ~200–400 KB qilgani uchun bu **~25,000 – 50,000 ta rasm** degani |
| **Class A operatsiyalar** | **1,000,000 ta / oy** | Yozish, yuklash, ro‘yxat olish (`PUT`, `POST`, `LIST`) |
| **Class B operatsiyalar** | **10,000,000 ta / oy** | O‘qish, rasm ochish (`GET`, `HEAD`) |
| **Egress (chiqish trafiki)** | **Cheksiz bepul ($0)** | Rasmlar necha marta ko‘rilsa ham trafik uchun pul olinmaydi |

### 4) Google Gemini API — **Free Tier**
| Ko‘rsatkich | Cheklov | Izoh / Loyihaga ta’siri |
| :--- | :--- | :--- |
| **RPM (daqiqalik so‘rov)** | Modelga qarab ~**10–15 RPM** (Flash) | Bir vaqtda ko‘p mijoz yuborsa `429` qaytishi mumkin |
| **TPM (daqiqalik token)** | **250,000 input token / min** | Fikr matnlari qisqa bo‘lgani uchun juda katta zaxira bor |
| **RPD (kunlik so‘rov)** | Model versiyasiga bog‘liq (cheklangan) | Jonli limitlarni `aistudio.google.com/rate-limit` dan tekshirish kerak |
| **Maxfiylik** | Ma’lumotlar modelni o‘qitishda ishlatilishi mumkin | Shu sabab mijoz fikrida shaxsiy ma’lumot yozmaslik eslatmasi saqlanishi kerak |

---

## 5. Free planlarda amaliy e’tibor beriladigan 4 ta nuqta

1. **Vercel `4.5 MB` so‘rov limiti:** Hozir [`organizations/images.py`](organizations/images.py) da `MAX_TOTAL_MB = 50` turibdi. Telefondagi asl rasm 5–10 MB bo‘lsa, Vercel Django’ga yetib bormasdan bloklashi mumkin — shuning uchun kelajakda brauzerda yuborishdan oldin kichraytirish yoki to‘g‘ridan-to‘g‘ri R2 pre-signed URL orqali yuklash qo‘shish foydali.
2. **Vercel’da fon oqimi (`threading.Thread`):** [`organizations/utils.py`](organizations/utils.py) dagi `classify_feedback_async()` javob qaytganidan keyin serverless funksiya to‘xtatilishi sababli ba’zan ulgurmay qolishi mumkin (bunday fikrlar `classified_at = NULL` bo‘lib qoladi).
3. **Supabase 7 kunlik pauza:** Agar loyihada 1 hafta davomida umuman trafik bo‘lmasa, Supabase bazasi uyquga ketadi va sayt xato beradi; kichik monitoring/cron ping orqali faol ushlab turish mumkin.
4. **R2 majburiyligi:** Vercel’da diskka fayl saqlab bo‘lmagani uchun `R2_*` o‘zgaruvchilari bo‘sh qolsa rasm yuklash ishlamaydi.
