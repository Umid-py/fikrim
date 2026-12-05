---
name: Fikrim
description: Mijozlardan QR kod orqali anonim fikr, sun'iy intellekt tahlili
colors:
  concrete: "#E2E2DE"
  concrete-block: "#D1D0C9"
  concrete-edge: "#A4A299"
  slab: "#F2F2EF"
  field: "#FBFAF8"
  shade: "#131209"
  shade-raised: "#24221A"
  ink: "#1A1914"
  ink-secondary: "#4F4C43"
  ink-tertiary: "#5F5C53"
  on-shade: "#F4F3EF"
  on-shade-secondary: "#B9B4A6"
  sky-tile: "#1F5FA8"
  sky-tile-deep: "#174A85"
  sky-tile-soft: "#DCE6F2"
  sun: "#E0A526"
  sun-soft: "#F3E2B8"
  sun-ink: "#5C4004"
  qr-paper: "#FFFFFF"
  danger: "#B3261E"
  danger-soft: "#F4DEDB"
  success: "#1F7A55"
  cat-xodimlar: "#9A6A08"
  cat-sharoit: "#1F5FA8"
  cat-asosiy: "#1F7A55"
  cat-moliyaviy: "#A9432B"
  cat-boshqa: "#5E636C"
typography:
  heading-1:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "60px"
    fontWeight: 600
    lineHeight: "60px"
    letterSpacing: "-0.03em"
  heading-4:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 600
    lineHeight: "36px"
    letterSpacing: "-0.02em"
  heading-5:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "24px"
    fontWeight: 600
    lineHeight: "32px"
  heading-6:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "20px"
    fontWeight: 600
    lineHeight: "28px"
  title:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 500
    lineHeight: "28px"
  body:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: "24px"
  body-small:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: "20px"
  caption:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: "16px"
  numeral:
    fontFamily: "Geist Mono, ui-monospace, monospace"
    fontSize: "48px"
    fontWeight: 600
    lineHeight: "48px"
rounded:
  xs: "2px"
  sm: "4px"
  md: "6px"
  lg: "8px"
  xl: "12px"
  2xl: "16px"
spacing:
  25: "2px"
  50: "4px"
  75: "8px"
  100: "12px"
  200: "16px"
  300: "24px"
  400: "32px"
  500: "40px"
  600: "48px"
  700: "64px"
  800: "80px"
  900: "96px"
  cell: "80px"
  cell-mobile: "56px"
components:
  button-primary:
    backgroundColor: "{colors.sky-tile}"
    textColor: "#FFFFFF"
    rounded: "{rounded.md}"
    padding: "8px 12px"
  button-primary-hover:
    backgroundColor: "{colors.sky-tile-deep}"
  button-quiet:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "8px 12px"
  button-danger-solid:
    backgroundColor: "{colors.danger}"
    textColor: "#FFFFFF"
    rounded: "{rounded.md}"
  slab:
    backgroundColor: "{colors.slab}"
    rounded: "{rounded.xl}"
    padding: "24px"
  input:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "12px"
  appbar:
    backgroundColor: "{colors.shade}"
    textColor: "{colors.on-shade}"
    height: "64px"
  chip:
    backgroundColor: "{colors.concrete-block}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
---

# Design System: Fikrim

## Overview

**Creative North Star: "Toshkent panjarasi"**

Fikrim Toshkent modernizmi binolaridagi beton quyosh-panjarasidan (breeze block) qurilgan. Panjara ortidan yorug'lik va ovoz o'tadi, yuz esa ko'rinmaydi: mahsulotning asosiy va'dasi, anonimlik, shu bitta shaklda ko'rinadi. Sahifalar kunduzgi yorug'likdagi kulrang beton ustida turadi; chuqur soya katta maydonlarni egallaydi, teshiklardan quyosh oxrasi tushadi, harakat rangi esa osmon-sopol ko'k.

Landing (Persuade) dunyoni to'liq ko'rsatadi: devor butun birinchi ekranni egallaydi, sarlavha devorning teshilmagan qismiga yozilgan. Kabinet va formalar (Operate) dunyodan faqat to'rt narsa oladi: shrift, palitra, zichlik va bitta imzo harakati, "fikrlar devori" (har fikr bitta blok). Navigatsiya va boshqaruv elementlari standart veb elementlar bo'lib qoladi.

Rad etilgan: ko'k gradientli SaaS shabloni, chat pufakchalari, o'ngda dashboard skrinshoti, bir xil ikona-sarlavha-matn kartalari qatori, krem fon.

**Key Characteristics:**
- Panjara katakchasi (`--cell`, 80px, mobilda 56px) devorlar va unga yopishgan plitalar uchun asosiy o'lchov.
- Bitta shrift oilasi (Geist), raqamlar uchun Geist Mono.
- Soyali maydonlar va yorug' beton almashib keladi; urg'u ranglar kam, lekin aniq vazifali.
- Animatsiya faqat transform va opacity, `cubic-bezier(0.22, 1, 0.36, 1)`.

## Colors

Kulrang beton, chuqur soya, osmon-sopol ko'k va quyosh oxrasi.

### Primary
- **Osmon-sopol ko'k** (`#1F5FA8`): yagona harakat rangi: asosiy tugmalar, havolalar, fokus halqasi. Hover holatida `#174A85`.

### Secondary
- **Quyosh oxrasi** (`#E0A526`): panjara teshiklaridan tushgan yorug'lik, logo teshigi, soyali maydondagi urg'u so'zlar, matn belgilash (`::selection`). Hech qachon oq fonda matn rangi sifatida ishlatilmaydi.

### Neutral
- **Beton** (`#E2E2DE`) sahifa foni; **blok** (`#D1D0C9`) panjara va bosilgan sirtlar; **plita** (`#F2F2EF`) ko'tarilgan kartalar; **maydon** (`#FBFAF8`) kiritish maydonlari.
- **Soya** (`#131209`) ilova sarlavhasi, shior bo'limi, anonimlik eslatmasi; ustidagi matn `#F4F3EF` / `#B9B4A6`.
- **Siyoh** (`#1A1914`), ikkinchi darajali `#4F4C43`, izohlar `#5F5C53` (betonda 5.2:1).

### Toifa ranglari
Har biri betonda 4.5:1 dan yuqori, devor, belgi va filtrda bir xil: xodimlar `#9A6A08`, sharoit `#1F5FA8`, asosiy `#1F7A55`, moliyaviy `#A9432B`, boshqa `#5E636C`.

**The Shade Rule.** Soya rangi kichik bezak emas, butun maydonlarni egallaydi (sarlavha paneli, shior bo'limi). Yorug' beton va soya almashinuvi sahifa ritmini beradi.

## Typography

**Shrift:** Geist (Google Fonts), raqamli ma'lumot uchun Geist Mono.

**Character:** qat'iy, me'moriy grotesk; landing-page-design qoidalariga ko'ra bitta shrift oilasi, kursiv yo'q, eng qalin og'irlik 700.

### Hierarchy
Har bir matn nomlangan uslubdan foydalanadi (`heading-1` … `caption-5`), o'lchamlar faqat Tailwind shkalasidan:
- **Heading 1** (600, 60/60): faqat hero va shior. Mobilda 36/40.
- **Heading 2–4** (600, 48/48, 36/40, 30/36): bo'lim va sahifa sarlavhalari.
- **Heading 5–6** (600, 24/32, 20/28): karta va panel sarlavhalari.
- **Title 1–5** (500): ro'yxat elementlari, savollar, navigatsiya.
- **Body 1–6** (16/24 va 14/20): matn; asosiy matn 65–75 belgi kengligida.
- **Caption 1–5**: vaqt, izoh, belgi.
- **Raqam** (Geist Mono 600, 48/48): faqat ketma-ketlik ma'no tashiganda (qadamlar, 404).

**Hero sarlavha qoidasi.** Landing hero sarlavhasi chapdan o'ngga `#000000 → #666666` gradientli matn (landing-page-design B5). Boshqa joyda gradient matn yo'q.

## Layout

- Konteyner: 1200px, yon oraliq 24px (mobilda 16px).
- Oraliqlar faqat shkaladan: 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96.
- Panjara ustidagi plitalar katakchaga yopishadi: chap chekka va balandlik `--cell` ga karrali, shunda hech bir teshik yarmidan kesilmaydi.
- Landing bo'limlari orasida 96px (mobilda 64px). Ilova sahifalari: 40px yuqori, 80px pastki oraliq.
- Tashkilot sahifasi: 8/4 ustun (asosiy / QR paneli), 960px dan pastda bitta ustun.
- Kesilish nuqtalari: 1100px, 960px, 860px (mobil), 560px.

## Elevation & Depth

Quyosh yuqoridan tushadi, soya pastga. Ikki daraja, ikkalasida ham ofset va yumshoq xiralik:
- `--shadow-1`: oddiy plitalar.
- `--shadow-2`: suzuvchi navigatsiya, hover holatidagi karta, mijoz formasining kartasi.

Chegara va soya birga ishlatilmaydi. Panjara teshiklari chuqurligi ikkinchi niqoblangan qatlam (`--concrete-edge`, 5px/7px siljigan) bilan beriladi.

## Shapes

- Panjara bloki: kvadrat, ichida to'rt uchli botiq yulduz teshik. Logo shu blokning o'zi.
- Burchaklar: belgi 4px, tugma va maydon 6px, ichki blok 8px, plita 12px, mijoz kartasi 16px.
- Ichma-ich shakllarda: ichki radius = tashqi radius − oraliq (natija 2 dan katta bo'lsa).
- Bir tomonlama chegara (chap chiziq) ishlatilmaydi.

## Components

### Panjara (`.panjara`)
Qatlamlar: soya foni → yorug'lik (`.sun`, `.fragments`) → blok qalinligi → beton devor. Landing hero, yakuniy chaqiruv, auth sahifasi chap paneli, mijoz sahifasi tepasi, 404 va bo'sh kabinetda ishlatiladi. Hero'da quyosh kursor ortidan yuradi, fikr parchalari faqat sahifa aylantirilganda siljiydi (o'z-o'zidan aylanmaydi).

### Kabinet paneli (`org_detail.html`)
Davr tanlagich (Bugun / 30 kun / 6 oy / 1 yil / Hammasi) segmentli tugmalar: faol tugma soya rangida. Ko'rsatkichlar bitta plitada, ichki chiziqlar bilan to'rtga bo'lingan (alohida kartalar emas). Ikki ustun: chapda dinamika va fikrlar ro'yxati, o'ngda AI maslahati, devor va QR. 1060px dan pastda bitta ustun: maslahat, dinamika, devor, ro'yxat, QR.

### Dinamika grafigi
Ustunlar toifa bloklaridan yig'iladi (2px radius, bloklar orasida 2px), xuddi devordagidek. Bo'laklar: bugun — soat, 30 kun — kun, 6 oy — hafta, yil va hammasi — oy. Eng yuqori qiymat uzuq chiziq bilan belgilanadi; ustun ustiga kelganda soya rangli maslahat chiqadi. Yorliqlar eng yangi ustundan boshlab teng oraliqda.

### AI maslahati (`partials/advice.html`)
Xulosa beton fonli blokda; "Diqqat talab qiladi" ro'yxatida muhimlik belgisi (yuqori — danger-soft, o'rta — sun-soft va sun-ink matn, past — blok rangi), toifa belgisi va necha fikrda uchragani. "Nima qilish kerak" — haqiqiy belgilash katakchalari, holati shu brauzerda saqlanadi. Yuklanayotganda skelet chiziqlar (aylanuvchi belgi emas). Eskirgan tavsiya sun-soft ogohlantirish bilan.

### Fikrlar devori (`partials/wall.html`)
Har toifa bir qator, har fikr 12px blok (radius 2px). Eng uzun qator 60 blokdan oshsa bitta blok bir nechta fikrni bildiradi va pastda yoziladi. Kabinetda qatorlar filtr havolasi.

### Tugmalar
Asosiy (ko'k), quiet (chegarali shaffof), ghost, danger (chegarali), danger-solid, sun. O'lchamlar: sm 14/20, md 16/24 (8/12 padding), lg 18/28. Hover: fon almashadi; active: `translateY(1px) scale(0.98)`; fokus: 2px ko'k halqa.

### Maydonlar
Oq-beton fon, 1px chegara, fokusda ko'k chegara va 3px yumshoq halqa. Select o'z strelkasi bilan (Phosphor caret).

### Belgi va chip
`.badge`: rangli kvadrat + toifa nomi (rang yolg'iz ma'no tashimaydi). `.chip`: tashkilot turi, "namuna ma'lumot".

### Ikonalar
Phosphor (regular), `templates/partials/icons.html` dagi SVG sprite: `<svg class="ic"><use href="#i-NOM"/></svg>`.

## Do's and Don'ts

- **Do** namuna raqamlarni "Namuna ma'lumot" deb belgilang; mijoz, sharh yoki statistika o'ylab topmang.
- **Do** matnda defis ishlatmang (landing-page-design B1): "7-kompyuter" emas, "yettinchi kompyuter".
- **Do** yangi plita panjara ustiga qo'yilsa uni katakchaga yopishtiring.
- **Don't** panjarani kabinet ichidagi ish maydonlariga olib kirmang: ilovada dunyo faqat shrift, palitra va fikrlar devori orqali ko'rinadi.
- **Don't** fon gradienti, glassmorphism bezagi, qattiq ofset soya, kicker/eyebrow yozuvlar.
- **Don't** quyosh oxrasini oq yoki beton fonda matn rangi qilmang.

### Ma'lum kelishuvlar
Detektor ikki ogohlantirishni beradi va ular ataylab qoldirilgan: Geist shrifti va hero sarlavhasidagi gradient matn. Ikkalasini ham foydalanuvchi chaqirgan landing-page-design qoidalari majburiy qiladi.
