NAME_QUESTION = {
    "type": "text",
    "keyboard_type": "normal",
    "text": {"hu": "Mi a neve?", "en": "Whats your name?"},
    "answer_label": {"hu": "Beteg neve", "en": "Patient's name"},
    "error_label": {"hu": "Adja meg a nevét", "en": "Enter your name"},
    "placeholder": "Adja meg a nevét",
    "required": True,
}

TAJSZAM_QUESTION = {
    "id": "TAJSZAM",
    "type": "text",
    "keyboard_type": "number",
    "text": {"hu": "Adja meg a TAJ számát", "en": "Input your TAJ number"},
    "answer_label": {"hu": "Beteg TAJ száma", "en": "Patient's TAJ number"},
    "error_label": {"hu": "Adja meg a TAJ számát (9 számjegy)", "en": "Enter your TAJ number (9 numbers)"},
    "check_error_label": {
        "hu": "A TAJ szám nem tűnik helyesnek. Kérjük, ellenőrizze, és írja be újra.",
        "en": "This TAJ number does not look correct. Please check it and enter it again.",
    },
    "placeholder": "Adja meg a TAJ számát",
    "required": True,
    "validate": {"length": 9, "digits_only": True, "check_digit": True},
}

EVSZAM_QUESTION = {
    "type": "text",
    "keyboard_type": "date",
    "text": {"hu": "Adja meg a születési dátumát", "en": "Input your date of birth"},
    "answer_label": {"hu": "Beteg születési dátuma", "en": "Patient's date of birth"},
    "error_label": {"hu": "Adja meg a születési dátumát", "en": "Enter your date of birth"},
    "range_error_label": {"hu": "A dátum 1900 és a mai nap közé essen",
                          "en": "The date must be between 1900 and today"},
    "placeholder": "Adja meg a születési dátumát",
    "required": True,
    "validate": {"length": 8, "digits_only": True, "date_format": "%Y%m%d",
                 "min_year": 1900, "not_future": True},
}

YES_NO_OPTIONS = [
    {"hu": "Igen", "en": "Yes"},
    {"hu": "Nem", "en": "No"},
]

# Step 1 of every questionnaire.
PERSONAL_DATA = [NAME_QUESTION, TAJSZAM_QUESTION, EVSZAM_QUESTION]

# Step 3 of every questionnaire: start button, then the measurement.
BP_STEP = [
    {
        "type": "button",
        "text": {
            "hu": "Helyezze fel a vérnyomásmérőt és oxigenmérőt, majd nyomja meg a gombot.",
            "en": "Put on the blood pressure and oxygen meter, then press the button.",
        },
        "label": {"hu": "Mérés indítása", "en": "Start measurement"},
        "value": {"hu": "Elindítva", "en": "Started"},
        "answer_label": {"hu": "Vérnyomásmérés", "en": "Blood pressure measurement"},
        "report": False,   # not written to the PDF
    },
    {
        "type": "measurement",
        "text": {
            "hu": "Mérés folyamatban, kérjük, maradjon mozdulatlanul.",
            "en": "Measuring, please keep still.",
        },
        "device": "bp",
        "answer_label": {"hu": "Vérnyomás", "en": "Blood pressure"},
    },
]


def questionnaire(title, symptoms, **extra):
    """Every questionnaire: personal data, then symptoms, then blood pressure."""
    return {
        "type": "questionnaire",
        "title": title,
        "questions": PERSONAL_DATA + symptoms + BP_STEP,
        "end": "CLOSING",
        **extra,
    }


APP = {
    "LANGUAGE": {
        "title": "Select language / Nyelvválasztás",
        "type": "language",
    },

    "MAIN": {
        "title": {"hu": "Vezető panasz", "en": "Leading complaint"},
        "type": "menu",
        "layout": {"cols": 2},
        "hidden_from_search": True,
        "buttons": [
            ({"hu": "Fül-orr-gégészeti", "en": "Ear, nose, and throat"}, "FULORRGEGESZET"),
            ({"hu": "Szemészeti", "en": "Ophthalmology"}, None),
            ({"hu": "Légzési", "en": "Respiratory"}, None),
            ({"hu": "Keringési", "en": "Circulatory"}, None),
            ({"hu": "Sérülés", "en": "Injury"}, None),
            ({"hu": "Idegrendszeri", "en": "Neurological"}, None),
            ({"hu": "Hasi/Emésztési", "en": "Abdominal/Digestive"}, None),
            ({"hu": "Nőgyógyászati", "en": "Gynecological"}, None),
            ({"hu": "Fájdalom/Láz", "en": "Pain/Fever"}, "FAJDALOMLAZ_MENU"),
            ({"hu": "Mellkasi", "en": "Chest"}, "MELLKASI_FAJDALOM"),
            ({"hu": "Egyéb", "en": "Other"}, None),
            ({"hu": "Keresés", "en": "Search"}, "KERESES"),
        ],
    },

    "FULORRGEGESZET": {
        "title": {"hu": "Fül-orr-gégészet", "en": "ear, nose, and throat"},
        "type": "menu",
        "buttons": [
            ({"hu": "Orr", "en": "Nose"}, "ORR_MENU"),
            ({"hu": "Fül", "en": "Ear"}, "FUL_MENU"),
            ({"hu": "Torok/Gége", "en": "Throat/Larynx"}, None),
            ({"hu": "Száj", "en": "Mouth"}, None),
            ({"hu": "Nyak", "en": "Neck"}, None),
        ],
        "keywords": {
            "hu": ["fül", "orr", "gége", "teszt"],
            "en": ["ear", "nose", "throat", "test"],
        },
    },

    "ORR_MENU": {
        "title": {"hu": "Orr", "en": "Nose"},
        "type": "menu",
        "buttons": [
            ({"hu": "Orrvérzés", "en": "Nose bleed"}, "ORR_VERZES"),
            ({"hu": "Orrdugulás, szénanátha", "en": "Nasal congestion, hay fever"}, None),
            ({"hu": "Idegentest", "en": "Foreign Body"}, None),
            ({"hu": "Felső légúti fertőzés", "en": "Upper respiratory infection"}, None),
            ({"hu": "Orr sérülés", "en": "Nose injury"}, None),
        ],
    },

    "ORR_VERZES": questionnaire(
        {"hu": "Orrvérzés", "en": "Nose bleed"},
        keywords={
            "hu": ["orrvérzés", "orr", "vérzés", "vérzékenység"],
            "en": ["nosebleed", "nose bleed", "bleeding"],
        },
        symptoms=[
            {
                "id": "ORR_VERZEKENYSEG",
                "type": "choice",
                "text": {
                    "hu": "Ismert-e vérzékenység?",
                    "en": "Do you have a known bleeding disorder?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
            {
                "id": "ORR_INTENZIV",
                "type": "choice",
                "text": {
                    "hu": "Kezelték-e vérzékenységgel intenzív osztályon?",
                    "en": "Have you been treated in intensive care for a bleeding disorder?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
            {
                "id": "ORR_CSILLAPITHATO",
                "type": "choice",
                "text": {
                    "hu": "Nyomásra csillapítható-e az orrvérzés?",
                    "en": "Can the nosebleed be controlled with pressure?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
            {
                "id": "ORR_JELENLEG_VERZIK",
                "type": "choice",
                "text": {
                    "hu": "Jelenleg vérzik-e az orra?",
                    "en": "Is your nose currently bleeding?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
            {
                "id": "ORR_ELSO_ALKALOM",
                "type": "choice",
                "text": {
                    "hu": "Első alkalommal jelentkezik-e orrvérzés?",
                    "en": "Is this the first time you have had a nosebleed?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
        ],
    ),

    "FUL_MENU": {
        "title": {"hu": "Fül", "en": "Ear"},
        "type": "menu",
        "buttons": [
            ({"hu": "Fülfájás", "en": "Ear pain"}, None),
            ({"hu": "Idegentest a fülben", "en": "Foreign body in ear"}, None),
            ({"hu": "Hallásvesztés/Süketség", "en": "Hearing loss/Deafness"}, "HALLASVESZTES"),
            ({"hu": "Fülzúgás", "en": "Tinnitus"}, "FULZUGAS"),
            ({"hu": "Fülfolyás", "en": "Ear discharge"}, None),
            ({"hu": "Fül sérülés", "en": "Ear injury"}, None),
        ],
    },

    "HALLASVESZTES": questionnaire(
        {"hu": "Hallásvesztés/Süketség", "en": "Hearing loss/Deafness"},
        symptoms=[
            {
                "type": "choice",
                "text": {"hu": "Hallásvesztés/Süketség", "en": "Hearing loss/Deafness"},
                "options": [
                    {"hu": "Hirtelen kezdet", "en": "Sudden onset"},
                    {"hu": "Fokozatos kezdet", "en": "Gradual onset"},
                ],
            },
        ],
    ),

    "FULZUGAS": questionnaire(
        {"hu": "Fülzúgás", "en": "Tinnitus"},
        show_info=True,
        symptoms=[
            {
                "type": "choice",
                "text": {"hu": "Fülzúgás", "en": "Tinnitus"},
                "options": [
                    {"hu": "Nagy mennyiségű (4+ tbl/24 óra) Aspirint szedett be az elmúlt 48 órában?", "en": "Have you taken large amounts (4+ tablets/24 hours) of Aspirin in the past 48 hours?"},
                    {"hu": "Nem szedett Aspirint", "en": "Didn't take aspirin"},
                ],
            },
        ],
    ),

    "FAJDALOMLAZ_MENU": {
        "title": {"hu": "Fájdalom/Láz", "en": "Pain/Fever"},
        "type": "menu",
        "buttons": [
            ({"hu": "Fájdalom, sérülés nem érte", "en": "Pain, no injury."}, None),
            ({"hu": "Fájdalom, sérülés nem érte és légszomj", "en": "Pain, no injury, and shortness of breath"}, None),
            ({"hu": "Fájdalom, sérülés érte", "en": "Pain, suffered injury"}, "FAJDALOM"),
            ({"hu": "Fájdalom és Láz", "en": "Pain and fever"}, "LAZ"),
            ({"hu": "Láz", "en": "Fever"}, "LAZ"),
        ],
    },

    "FAJDALOM": questionnaire(
        {"hu": "Fájdalom", "en": "Pain"},
        symptoms=[
            {
                "type": "bodymap",
                "text": {"hu": "Hol fáj?", "en": "Where does it hurt?"},
                "images": [
                    {
                        "image": "images/untitled.png",
                        "image_position": [100, 50],
                        "regions": [
                            {"name": {"hu": "Fej első kép", "en": "Head (first image)"},
                             "rect": [100, 25, 208, 135]},
                            {"name": {"hu": "Jobb kar", "en": "Right arm"},
                             "rect": [27, 180, 86, 390]},
                            {"name": {"hu": "Jobb kéz", "en": "Right hand"},
                             "rect": [26, 391, 77, 462]},
                        ],
                    },
                    {
                        "image": "images/untitled.png",
                        "image_position": [1800, 50],
                        "regions": [
                            {"name": {"hu": "Fej másik kép", "en": "Head (second image)"},
                             "rect": [100, 25, 208, 135]},
                        ],
                    },
                ],
            },
        ],
    ),

    "LAZ": questionnaire(
        {"hu": "Láz", "en": "Fever"},
        keywords={
            "hu": ["láz", "hőemelkedés", "kiütés"],
            "en": ["fever", "temperature", "rash"],
        },
        symptoms=[
            {
                "id": "LAZ_KIUTES",
                "type": "choice",
                "text": {
                    "hu": "Van-e kiütése?",
                    "en": "Do you have a rash?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
            {
                "id": "LAZ_DAGANAT_IMMUN",
                "type": "choice",
                "text": {
                    "hu": "Ismert-e daganatos betegsége, vérképzőszervi betegsége vagy kap-e kemoterápiát vagy immunszupresszív kezelést?",
                    "en": "Do you have a known cancer or blood disorder, or are you receiving chemotherapy or immunosuppressive therapy?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
            {
                "id": "LAZ_HOMERSEKLET",
                "type": "measurement",
                "text": {
                    "hu": "Kérem helyezze a kezét a hőmérőre.",
                    "en": "Please place your hand on the thermometer.",
                },
                "device": "thermometer",
                "answer_label": {"hu": "Testhőmérséklet", "en": "Body temperature"},
            },
        ],
    ),

    "MELLKASI_FAJDALOM": questionnaire(
        {"hu": "Mellkasi fájdalom", "en": "Chest pain"},
        keywords={
            "hu": ["mellkas", "mellkasi fájdalom", "szív", "szívinfarktus", "szorító"],
            "en": ["chest", "chest pain", "heart", "heart attack"],
        },
        symptoms=[
            {
                "id": "MELLKAS_KARDIOLOGIA",
                "type": "choice",
                "text": {
                    "hu": "Volt-e már szívinfarktusa vagy kezelték-e szívpanaszokkal kardiológián?",
                    "en": "Have you ever had a heart attack or been treated in cardiology for heart complaints?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
            {
                "id": "MELLKAS_EROSSEG",
                "type": "choice",
                "text": {
                    "hu": "1-től 10-es skálán hogyan értékeli a fájdalom erősségét?",
                    "en": "On a scale of 1 to 10, how do you rate the intensity of the pain?",
                },
                "layout": {"cols": 1},
                "options": [
                    {"hu": "8 és 10 között", "en": "Between 8 and 10"},
                    {"hu": "4 és 7 között", "en": "Between 4 and 7"},
                    {"hu": "4 alatt", "en": "Below 4"},
                ],
            },
            {
                "id": "MELLKAS_KET_HET",
                "type": "choice",
                "text": {
                    "hu": "Több, mint két hete jelen van-e a fájdalom?",
                    "en": "Has the pain been present for more than two weeks?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
            {
                "id": "MELLKAS_MELYEN",
                "type": "choice",
                "text": {
                    "hu": "A teste belsejében, mélyen érzi a fájdalmat?",
                    "en": "Do you feel the pain deep inside your body?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
            {
                "id": "MELLKAS_NYOMO",
                "type": "choice",
                "text": {
                    "hu": "Nyomó vagy feszítő jellegű-e a fájdalom?",
                    "en": "Is the pain pressing or tight in nature?",
                },
                "layout": {"cols": 2},
                "options": YES_NO_OPTIONS,
            },
        ],
    ),

    "BP_MEASURE": questionnaire(
        {"hu": "Vérnyomásmérés", "en": "Blood pressure"},
        symptoms=[],
    ),

    "KERESES": {
        "title": {"hu": "Keresés", "en": "Search"},
        "type": "search",
        "layout": {"cols": 2},
        "hidden_from_search": True,
    },

    "CLOSING": {
        "type": "closing",
        "hidden_from_search": True,
        "title": {"hu": "Köszönjük", "en": "Thank you"},
        "message": {
            "hu": "Válaszait rögzítettük. Kérjük, kövesse a személyzet útmutatását.",
            "en": "Your answers have been recorded. Please follow the instructions of the staff.",
        },
        "button": {"hu": "Kész", "en": "Done"},
    },
}