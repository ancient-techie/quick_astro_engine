"""Names of Panchangam elements in English/Sanskrit and Tamil transliteration (T).

Sanskrit names follow the order fixed by the Surya Siddhanta and the
Wikipedia articles cited in docs/research/02 sec. 5.  Tamil transliterations
are the conventional Latin spellings used by Tamil almanacs; spellings vary
between publishers (e.g. "Thiruvathirai" / "Thiruvadhirai"), so they are for
display only and never used as keys.  UNVERIFIED: Tamil spellings have not
been checked against the owner's chosen almanac; they are the common forms
known to the author and should be aligned with the almanac's pages.
"""

from __future__ import annotations

#: Weekdays, index 0 = Sunday (Meeus convention used by the engine).
VARA_NAMES: tuple[str, ...] = (
    "Sunday",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
)
VARA_SANSKRIT: tuple[str, ...] = (
    "Ravivara",
    "Somavara",
    "Mangalavara",
    "Budhavara",
    "Guruvara",
    "Shukravara",
    "Shanivara",
)
VARA_TAMIL: tuple[str, ...] = (
    "Nyayiru",
    "Thingal",
    "Sevvai",
    "Budhan",
    "Viyazhan",
    "Velli",
    "Sani",
)

#: Tithi names 1..15 (the same names repeat in Krishna paksha, with 15
#: Purnima in Shukla and 30 Amavasya in Krishna).  Surya Siddhanta 2.66.
TITHI_NAMES: tuple[str, ...] = (
    "Pratipada",
    "Dwitiya",
    "Tritiya",
    "Chaturthi",
    "Panchami",
    "Shashthi",
    "Saptami",
    "Ashtami",
    "Navami",
    "Dashami",
    "Ekadashi",
    "Dwadashi",
    "Trayodashi",
    "Chaturdashi",
    "Purnima",
)
TITHI_TAMIL: tuple[str, ...] = (
    "Prathamai",
    "Dhvitiyai",
    "Thrithiyai",
    "Chathurthi",
    "Panchami",
    "Shashti",
    "Sapthami",
    "Ashtami",
    "Navami",
    "Dasami",
    "Ekadasi",
    "Dhvadasi",
    "Thrayodasi",
    "Chathurdasi",
    "Pournami",
)
AMAVASYA = "Amavasya"
AMAVASYA_TAMIL = "Amavasai"

PAKSHA_NAMES: tuple[str, str] = ("Shukla", "Krishna")
PAKSHA_TAMIL: tuple[str, str] = ("Valarpirai", "Theipirai")

NAKSHATRA_TAMIL: tuple[str, ...] = (
    "Aswini",
    "Bharani",
    "Karthigai",
    "Rohini",
    "Mirugaseerisham",
    "Thiruvathirai",
    "Punarpoosam",
    "Poosam",
    "Ayilyam",
    "Magam",
    "Pooram",
    "Uthiram",
    "Hastham",
    "Chithirai",
    "Swathi",
    "Visakam",
    "Anusham",
    "Kettai",
    "Moolam",
    "Pooradam",
    "Uthiradam",
    "Thiruvonam",
    "Avittam",
    "Sathayam",
    "Poorattathi",
    "Uthirattathi",
    "Revathi",
)

#: 27 nitya yogas (Surya Siddhanta 2.65; https://en.wikipedia.org/wiki/Nityayoga).
YOGA_NAMES: tuple[str, ...] = (
    "Vishkambha",
    "Priti",
    "Ayushman",
    "Saubhagya",
    "Shobhana",
    "Atiganda",
    "Sukarma",
    "Dhriti",
    "Shula",
    "Ganda",
    "Vriddhi",
    "Dhruva",
    "Vyaghata",
    "Harshana",
    "Vajra",
    "Siddhi",
    "Vyatipata",
    "Variyan",
    "Parigha",
    "Shiva",
    "Siddha",
    "Sadhya",
    "Shubha",
    "Shukla",
    "Brahma",
    "Indra",
    "Vaidhriti",
)
YOGA_TAMIL: tuple[str, ...] = (
    "Vishkambam",
    "Preethi",
    "Ayushman",
    "Saubhagyam",
    "Sobhanam",
    "Athigandam",
    "Sukarmam",
    "Dhrithi",
    "Soolam",
    "Gandam",
    "Vriddhi",
    "Dhruvam",
    "Vyaghatham",
    "Harshanam",
    "Vajram",
    "Siddhi",
    "Vyatheepatham",
    "Variyan",
    "Parigam",
    "Sivam",
    "Siddham",
    "Sadhyam",
    "Subham",
    "Subhram",
    "Brahmam",
    "Indhram",
    "Vaidhruthi",
)

#: Seven movable karanas (cycle) and four fixed ones (Surya Siddhanta 2.67-69;
#: https://en.wikipedia.org/wiki/Karana_(pancanga)).
MOVABLE_KARANAS: tuple[str, ...] = (
    "Bava",
    "Balava",
    "Kaulava",
    "Taitila",
    "Gara",
    "Vanija",
    "Vishti",
)
MOVABLE_KARANAS_TAMIL: tuple[str, ...] = (
    "Bavam",
    "Balavam",
    "Kaulavam",
    "Thaithilam",
    "Garasai",
    "Vanasai",
    "Bhadrai",
)
KIMSTUGHNA = ("Kimstughna", "Kimsthugnam")
SHAKUNI = ("Shakuni", "Sakuni")
CHATUSHPADA = ("Chatushpada", "Chathushpadam")
NAGA = ("Naga", "Nagavam")

#: Rasis in Tamil transliteration, index 0 = Mesha (Aries).
SIGNS_TAMIL: tuple[str, ...] = (
    "Mesham",
    "Rishabam",
    "Mithunam",
    "Kadagam",
    "Simmam",
    "Kanni",
    "Thulam",
    "Viruchigam",
    "Dhanusu",
    "Magaram",
    "Kumbam",
    "Meenam",
)

#: Tamil solar months; month i begins when the sidereal Sun enters sign i
#: (Chithirai = Mesha).  https://en.wikipedia.org/wiki/Tamil_calendar
TAMIL_MONTHS: tuple[str, ...] = (
    "Chithirai",
    "Vaikasi",
    "Aani",
    "Aadi",
    "Aavani",
    "Purattasi",
    "Aippasi",
    "Karthigai",
    "Margazhi",
    "Thai",
    "Maasi",
    "Panguni",
)

#: Amanta lunar months, index 0 = Chaitra (docs/research/02 sec. 5).
LUNAR_MONTHS: tuple[str, ...] = (
    "Chaitra",
    "Vaishakha",
    "Jyeshtha",
    "Ashadha",
    "Shravana",
    "Bhadrapada",
    "Ashvina",
    "Kartika",
    "Margashirsha",
    "Pausha",
    "Magha",
    "Phalguna",
)

#: The 60 samvatsaras from Prabhava (https://en.wikipedia.org/wiki/Samvatsara),
#: Sanskrit form and the Tamil almanac form.
SAMVATSARA_NAMES: tuple[str, ...] = (
    "Prabhava",
    "Vibhava",
    "Shukla",
    "Pramoda",
    "Prajapati",
    "Angirasa",
    "Shrimukha",
    "Bhava",
    "Yuva",
    "Dhatri",
    "Ishvara",
    "Bahudhanya",
    "Pramathi",
    "Vikrama",
    "Vrisha",
    "Chitrabhanu",
    "Svabhanu",
    "Tarana",
    "Parthiva",
    "Vyaya",
    "Sarvajit",
    "Sarvadhari",
    "Virodhi",
    "Vikriti",
    "Khara",
    "Nandana",
    "Vijaya",
    "Jaya",
    "Manmatha",
    "Durmukhi",
    "Hevilambi",
    "Vilambi",
    "Vikari",
    "Sharvari",
    "Plava",
    "Shubhakrit",
    "Shobhakrit",
    "Krodhi",
    "Vishvavasu",
    "Parabhava",
    "Plavanga",
    "Kilaka",
    "Saumya",
    "Sadharana",
    "Virodhikrit",
    "Paridhavi",
    "Pramadi",
    "Ananda",
    "Rakshasa",
    "Nala",
    "Pingala",
    "Kalayukti",
    "Siddharthi",
    "Raudri",
    "Durmati",
    "Dundubhi",
    "Rudhirodgari",
    "Raktakshi",
    "Krodhana",
    "Akshaya",
)
SAMVATSARA_TAMIL: tuple[str, ...] = (
    "Prabhava",
    "Vibhava",
    "Sukla",
    "Pramodhootha",
    "Prajorpathi",
    "Aangirasa",
    "Srimukha",
    "Bhava",
    "Yuva",
    "Dhaathu",
    "Eswara",
    "Vehudhanya",
    "Pramaathi",
    "Vikrama",
    "Vishu",
    "Chitrabhanu",
    "Subhanu",
    "Thaarana",
    "Paarthiba",
    "Viya",
    "Sarvajith",
    "Sarvadhari",
    "Virodhi",
    "Vikruthi",
    "Kara",
    "Nandhana",
    "Vijaya",
    "Jaya",
    "Manmatha",
    "Dhunmuki",
    "Hevilambi",
    "Vilambi",
    "Vikari",
    "Sarvari",
    "Plava",
    "Subakruthu",
    "Sobakruthu",
    "Krodhi",
    "Visuvavasu",
    "Parabhava",
    "Plavanga",
    "Keelaka",
    "Saumya",
    "Sadharana",
    "Virodhikruthu",
    "Paridhabi",
    "Pramadhisa",
    "Aanandha",
    "Rakshasa",
    "Nala",
    "Pingala",
    "Kalayukthi",
    "Siddharthi",
    "Raudhri",
    "Dhunmathi",
    "Dhundubhi",
    "Rudhrodhgari",
    "Raktakshi",
    "Krodhana",
    "Akshaya",
)

#: Six ritus (seasons), Sanskrit and Tamil.  Index 0 = Vasanta / Ilavenil.
#: UNVERIFIED (Tamil names from memory of the Tamil "perumpozhuthu" list).
RITU_NAMES: tuple[str, ...] = ("Vasanta", "Grishma", "Varsha", "Sharad", "Hemanta", "Shishira")
RITU_TAMIL: tuple[str, ...] = (
    "Ilavenil",
    "Mudhuvenil",
    "Kaar",
    "Koothir",
    "Munpani",
    "Pinpani",
)

AYANA_NAMES: tuple[str, str] = ("Uttarayana", "Dakshinayana")
AYANA_TAMIL: tuple[str, str] = ("Uttharayanam", "Dhakshinayanam")


def tithi_names(number: int) -> tuple[str, str]:
    """(T) (Sanskrit, Tamil) name of tithi ``number`` in 1..30."""
    if not 1 <= number <= 30:
        raise ValueError("tithi number must be 1..30")
    if number == 30:
        return AMAVASYA, AMAVASYA_TAMIL
    i = (number - 1) % 15
    return TITHI_NAMES[i], TITHI_TAMIL[i]
