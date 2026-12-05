"""Tashkilot turlari va sohalari.

Ro'yxat O'zbekistonning iqtisodiy faoliyat turlari tasniflagichi (OKED,
xalqaro NACE Rev.2 ga mos) ning mijozga bevosita xizmat ko'rsatadigan
bo'limlari asosida tuzilgan:

    Q — sog'liqni saqlash            I — joylashtirish va ovqatlanish
    P — ta'lim                        R — san'at, ko'ngilochar va dam olish
    G — savdo                         S — boshqa shaxsiy xizmatlar
    H — transport                     K — moliya va sug'urta
    O — davlat boshqaruvi             N — ma'muriy va yordamchi xizmatlar

Har bir tur bitta sohaga tegishli. Soha ikki joyda ishlatiladi:
  1) Ro'yxatdan tashkilot tanlanganda turlar soha bo'yicha guruhlanadi.
  2) Gemini'ga fikr yuborilganda "asosiy xizmat" toifasi sohaga mos
     tushuntiriladi (kafe uchun — taom sifati, o'quv markazi uchun —
     dars sifati va h.k.), shuningdek panelda shu toifa nomi ham
     sohaga moslashadi.

Yangi tur qo'shish uchun faqat shu fayldagi SECTORS ga qator qo'shish
kifoya. Mavjud kalitlarni o'zgartirmang — ular bazada saqlanadi.
"""

# Soha kaliti -> sozlamalar
#   label        — guruh nomi (ro'yxatda ko'rinadi)
#   asosiy_label — "asosiy xizmat" toifasining shu sohadagi nomi
#   asosiy_izoh  — Gemini uchun: bu toifaga nimalar kiradi
#   turlar       — (kalit, nom) juftliklari
SECTORS = {
    'tibbiyot': {
        'label': "Tibbiyot va sog'liqni saqlash",
        'asosiy_label': "Tibbiy xizmat va dori-darmon",
        'asosiy_izoh': (
            "davolash sifati, tashxis, ko'rik, dori-darmon, laboratoriya "
            "tahlillari, operatsiya, muolajalar, tibbiy xatolik"
        ),
        'turlar': [
            # Dastlabki uchta kalit eski yozuvlar uchun o'zgarmasdan qoldirilgan
            ('davlat_shifoxonasi', "Davlat shifoxonasi"),
            ('xususiy_kasalxona', "Xususiy kasalxona"),
            ('xususiy_klinika', "Xususiy klinika"),
            ('poliklinika', "Oilaviy poliklinika / QVP"),
            ('stomatologiya', "Stomatologiya"),
            ('diagnostika_markazi', "Diagnostika markazi / laboratoriya"),
            ('tugruqxona', "Tug'ruqxona / perinatal markaz"),
            ('dorixona', "Dorixona"),
            ('optika', "Optika"),
            ('sanatoriy', "Sanatoriy / reabilitatsiya markazi"),
            ('veterinariya', "Veterinariya klinikasi"),
        ],
    },
    'ovqatlanish': {
        'label': "Umumiy ovqatlanish",
        'asosiy_label': "Taom va ichimliklar sifati",
        'asosiy_izoh': (
            "taomning ta'mi, yangiligi, porsiya hajmi, menyu, ichimliklar, "
            "buyurtma to'g'ri kelgani, taom tayyorlanish va yetkazish tezligi"
        ),
        'turlar': [
            ('restoran', "Restoran"),
            ('kafe', "Kafe"),
            ('choyxona', "Choyxona / milliy taomlar"),
            ('fastfud', "Fast-fud"),
            ('kofexona', "Kofexona"),
            ('qandolatxona', "Qandolatxona / novvoyxona"),
            ('oshxona', "Oshxona / stolovaya"),
            ('yetkazib_berish', "Ovqat yetkazib berish xizmati"),
            ('toyxona', "To'yxona / banket zali"),
        ],
    },
    'talim': {
        'label': "Ta'lim",
        'asosiy_label': "Ta'lim sifati va o'quv jarayoni",
        'asosiy_izoh': (
            "darslar sifati, o'quv dasturi, tushuntirish usuli, uy vazifalari, "
            "baholash, imtihonlar, o'quv materiallari, natija va bilim darajasi"
        ),
        'turlar': [
            ('oquv_markazi', "O'quv markazi"),
            ('til_markazi', "Chet tili markazi"),
            ('it_akademiya', "IT akademiya / dasturlash kurslari"),
            ('maktab', "Davlat maktabi"),
            ('xususiy_maktab', "Xususiy maktab"),
            ('bogcha', "Bog'cha (MTT)"),
            ('xususiy_bogcha', "Xususiy bog'cha"),
            ('oliy_talim', "Universitet / institut"),
            ('texnikum', "Kollej / texnikum"),
            ('avtomaktab', "Avtomaktab"),
            ('repetitorlik', "Repetitorlik markazi"),
        ],
    },
    'kongilochar': {
        'label': "Ko'ngilochar va dam olish",
        'asosiy_label': "O'yinlar va ko'ngilochar xizmat",
        'asosiy_izoh': (
            "o'yinlar, attraksionlar, kino/seans, dastur, tadbir sifati, "
            "o'yin kompyuterlari va konsollarning ishlashi, internet tezligi, "
            "qiziqarlilik"
        ),
        'turlar': [
            ('game_center', "Game center / kompyuter klubi"),
            ('playstation_klub', "PlayStation klubi"),
            ('kinoteatr', "Kinoteatr"),
            ('bouling_bilyard', "Bouling / bilyard"),
            ('bolalar_markazi', "Bolalar o'yin markazi"),
            ('istirohat_bogi', "Istirohat bog'i / attraksionlar"),
            ('akvapark', "Akvapark / basseyn"),
            ('kvest', "Kvest xonasi"),
            ('karaoke', "Karaoke"),
            ('teatr_muzey', "Teatr / muzey / konsert zali"),
        ],
    },
    'gozallik_sport': {
        'label': "Go'zallik va sport",
        'asosiy_label': "Xizmat va mashg'ulot sifati",
        'asosiy_izoh': (
            "soch turmagi, manikyur, kosmetik muolaja natijasi, massaj, "
            "trener mashg'ulotlari, mashg'ulot dasturi, natija"
        ),
        'turlar': [
            ('gozallik_saloni', "Go'zallik saloni"),
            ('sartaroshxona', "Sartaroshxona / barbershop"),
            ('spa', "SPA / massaj saloni"),
            ('fitnes', "Fitnes klub / sport zal"),
            ('sport_seksiya', "Sport seksiyasi / maktabi"),
            ('stadion_maydon', "Sport maydoni / stadion"),
        ],
    },
    'savdo': {
        'label': "Savdo",
        'asosiy_label': "Mahsulot sifati va assortiment",
        'asosiy_izoh': (
            "mahsulot sifati, yangiligi, yaroqlilik muddati, assortiment, "
            "kerakli tovar borligi, almashtirish va qaytarish, kafolat"
        ),
        'turlar': [
            ('supermarket', "Supermarket / gipermarket"),
            ('dokon', "Do'kon / minimarket"),
            ('savdo_markazi', "Savdo markazi"),
            ('bozor', "Bozor"),
            ('elektronika', "Elektronika / maishiy texnika do'koni"),
            ('kiyim', "Kiyim-kechak do'koni"),
            ('qurilish_mollari', "Qurilish mollari do'koni"),
            ('internet_dokon', "Internet-do'kon"),
        ],
    },
    'mehmonxona': {
        'label': "Mehmonxona va turizm",
        'asosiy_label': "Yashash va sayohat xizmati",
        'asosiy_izoh': (
            "xona/nomer holati, bron qilish, joylashtirish, nonushta, "
            "tur dasturi, gid, transfer, sayohat tashkil etilishi"
        ),
        'turlar': [
            ('mehmonxona', "Mehmonxona"),
            ('hostel', "Hostel / mehmon uyi"),
            ('dam_olish_maskani', "Dam olish maskani"),
            ('turagentlik', "Turagentlik"),
        ],
    },
    'transport': {
        'label': "Transport va avto xizmatlar",
        'asosiy_label': "Ta'mirlash va transport xizmati",
        'asosiy_izoh': (
            "ta'mirlash sifati, ehtiyot qismlar, moyka sifati, yonilg'i "
            "sifati, yo'nalish, qatnov jadvali, haydovchi harakati, yuk butunligi"
        ),
        'turlar': [
            ('avtoservis', "Avtoservis / STO"),
            ('avtomoyka', "Avtomoyka"),
            ('yoqilgi_shoxobchasi', "Yoqilg'i quyish shoxobchasi (AYOQSH/AGZS)"),
            ('taksi', "Taksi xizmati"),
            ('jamoat_transporti', "Jamoat transporti / avtobus park"),
            ('vokzal_aeroport', "Vokzal / aeroport"),
            ('kuryer_pochta', "Kuryerlik / pochta xizmati"),
            ('avtosalon', "Avtosalon"),
        ],
    },
    'moliya': {
        'label': "Bank va moliya",
        'asosiy_label': "Bank va moliyaviy operatsiyalar",
        'asosiy_izoh': (
            "kredit, depozit, karta, o'tkazma, ilova va bankomat ishlashi, "
            "hisob raqam, sug'urta to'lovi, operatsiyalar tezligi va aniqligi"
        ),
        'turlar': [
            ('bank', "Bank filiali"),
            ('mikromoliya', "Mikromoliya tashkiloti / lombard"),
            ('sugurta', "Sug'urta kompaniyasi"),
            ('tolov_shoxobchasi', "To'lov shoxobchasi"),
        ],
    },
    'davlat': {
        'label': "Davlat va kommunal xizmatlar",
        'asosiy_label': "Davlat xizmati va hujjatlar",
        'asosiy_izoh': (
            "hujjat rasmiylashtirish, ariza ko'rib chiqilishi, muddatlar, "
            "byurokratiya, kommunal xizmat (suv, gaz, elektr) ta'minoti, "
            "talab qilinadigan hujjatlar"
        ),
        'turlar': [
            ('davlat_xizmatlari', "Davlat xizmatlari markazi"),
            ('hokimiyat', "Hokimiyat / mahalla"),
            ('notarius', "Notarius"),
            ('kommunal', "Kommunal xizmat (suv, gaz, elektr)"),
            ('soliq_inspeksiya', "Soliq inspeksiyasi"),
            ('ichki_ishlar', "IIB / migratsiya / YHXB"),
        ],
    },
    'maishiy': {
        'label': "Maishiy va boshqa xizmatlar",
        'asosiy_label': "Bajarilgan ish sifati",
        'asosiy_izoh': (
            "bajarilgan ish natijasi, ta'mir sifati, buyurtma to'g'ri "
            "bajarilgani, muddatga rioya qilinishi, kafolat"
        ),
        'turlar': [
            ('telefon_tamiri', "Telefon / texnika ta'miri"),
            ('kimyoviy_tozalash', "Kimyoviy tozalash / kir yuvish"),
            ('tikuvchilik', "Tikuvchilik / poyabzal ta'miri"),
            ('fotostudiya', "Fotostudiya"),
            ('kopirovka', "Kopirovka / poligrafiya"),
            ('mobil_aloqa', "Mobil aloqa / internet provayder ofisi"),
            ('kovorking', "Kovorking / ofis markazi"),
        ],
    },
    'boshqa': {
        'label': "Boshqa",
        'asosiy_label': "Asosiy xizmat sifati",
        'asosiy_izoh': (
            "tashkilot ko'rsatadigan asosiy xizmat yoki mahsulotning sifati "
            "va natijasi"
        ),
        'turlar': [
            ('boshqa', "Boshqa tashkilot"),
        ],
    },
}

DEFAULT_SECTOR = 'boshqa'

# Django `choices` guruhli formatda: <select> ichida <optgroup> bo'lib chiqadi
ORG_TYPE_CHOICES = [
    (soha['label'], soha['turlar']) for soha in SECTORS.values()
]

# Tur kaliti -> soha kaliti
TYPE_TO_SECTOR = {
    tur_kalit: soha_kalit
    for soha_kalit, soha in SECTORS.items()
    for tur_kalit, _ in soha['turlar']
}


def sector_for(org_type):
    """Tashkilot turi bo'yicha soha kalitini qaytaradi."""
    return TYPE_TO_SECTOR.get(org_type, DEFAULT_SECTOR)


def sector_config(org_type):
    """Tashkilot turi bo'yicha soha sozlamalarini qaytaradi."""
    return SECTORS[sector_for(org_type)]
