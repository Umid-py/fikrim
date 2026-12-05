---
version: 1
slug: "templates-organizations-landing-html"
primary_target: "templates/organizations/landing.html"
related_targets: ["templates/base.html","templates/organizations/org_detail.html","templates/organizations/submit_feedback.html"]
---

# Fikrim landing (/) va ilova sahifalari

Scope: landing `/` (Persuade), plus app surfaces (kabinet, tashkilot sahifasi, fikr yuborish, auth) in Operate mode sharing one world.
Audience: tashkilot egalari (klinika, kafe, o'quv markazi, game center). Action: "Bepul boshlash" (ro'yxatdan o'tish). Proof: texnik anonimlik kafolatlari, AI toifalash, 30 soniya. Hozircha bepul. Hech qanday mijoz, raqam, sharh o'ylab topilmaydi; namuna ma'lumot "namuna" deb belgilanadi.
Binding skills: landing-page-design rules (Geist only, Tailwind type/spacing/radius scales, hero heading text gradient, flat backgrounds, Phosphor icons, floating blurred nav, tagline reveal section, no hyphens in copy).

## Direction contract

THESIS: Ovoz panjara ortidan o'tadi, yuz o'tmaydi. Toshkent modernizmining beton quyosh-panjarasi anonimlikni ko'rinadigan qiladi; rad etiladigan shablon: ko'k gradient, chat pufakchalari, o'ng tomonda dashboard skrinshoti, bir xil kartalar qatori.
OWN-WORLD: quyosh tushgan och beton (#E2E2DE yer, #D1D0C9 blok), chuqur soya #131209 katta maydonlarda, osmon-sopol ko'k #1F5FA8 harakat rangi, quyosh oxrasi #E0A526 teshiklardan tushgan yorug'lik. Geist bitta shrift, Geist Mono faqat raqamlarda. Bloklar to'rtburchak, radius 4–6px, chuqur ofsetli yumshoq soya.
STORY: mehmon tushunadi: mijozlar qo'rqib gapirmaydi; ishonadi: anonimlik texnik jihatdan yopilgan; qiladi: bepul ro'yxatdan o'tadi va birinchi QR ni oladi.
FIRST VIEWPORT: to'liq kenglikda panjara devori (beton bloklar, har birida yulduz-teshik) soya ustida; teshiklar orqasida namuna fikr parchalari yorug'likda o'tadi. Devor ichida o'ng tomonda yechib olingan katta maydon: Heading 1 sarlavha, subheading, "Bepul boshlash" tugmasi va "hozircha bepul · ro'yxatdan o'tish 1 daqiqa" isboti. Tepada suzuvchi xira nav.
FORM: Toshkent panjarasi (breeze-block sun screen), my ordered list #1, chosen by user over assigned #4 Rishton. seed:a14b44db049639a5. Signature interaction: kursor ostidagi bloklar "quyosh"da yorishadi; kabinetda toifalar "fikrlar devori" (har fikr bitta blok) bo'lib chiziladi.
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
