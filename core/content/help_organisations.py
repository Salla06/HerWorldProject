"""The Help page's organisations, from the team's guide "Support services in Armenia" (29 Dec 2026).

English and Armenian are the team's text; Russian was drafted by AI and needs a native review.
`seed_content` adds the entries that are missing and never changes one that exists, so edits made in
the admin are kept. Logos are the ones the team put in the guide; an entry without one shows its name only.
"""
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage


def store_logo(name):
    """Copy a logo from core/content/logos/ to the uploaded files, unless it is there. Returns its path."""
    path = f"logos/{name}.png"  # several entries share a logo: one file is enough
    if not default_storage.exists(path):
        default_storage.save(path, ContentFile((Path(__file__).parent / path).read_bytes()))
    return path


def O(category, name, description, url="", phone="", logo=""):
    """One organisation. Texts are (English, Russian, Armenian)."""
    def texts(values):
        return dict(zip(("en", "ru", "hy"), values, strict=True))

    return {"category": category, "name": texts(name), "description": texts(description), "url": url, "phone": phone,
            "logo": logo}


UNHCR = "https://help.unhcr.org/armenia/"

ORGANISATIONS = [
    # --- One directory for everything -------------------------------------------------------
    O("directory", ("Spyur", "Спюр (Spyur)", "Սփյուռ"),
      ("Search by service and town, such as “polyclinic Gyumri”. From Armenia, dial 113 to ask for a phone number, address and opening hours. Other number: +374 11 331 331.",
       "Ищите по услуге и городу, например «поликлиника Гюмри». Из Армении позвоните 113, чтобы узнать телефон, адрес и часы работы. Другой номер: +374 11 331 331.",
       "Որոնեք ըստ ծառայության և քաղաքի, օրինակ՝ «պոլիկլինիկա Գյումրի»։ Հայաստանից զանգահարեք 113՝ հեռախոսահամարը, հասցեն ու աշխատանքային ժամերը ճշտելու համար։ Այլ համար՝ +374 11 331 331։"),
      "https://www.spyur.am/", "113", "spyur"),

    # --- Safety and protection --------------------------------------------------------------
    O("safety", ("Police and rescue", "Полиция и спасатели", "Ոստիկանություն և փրկարար ծառայություն"),
      ("In immediate danger, give your location or a nearby landmark first, then explain what is happening.",
       "При непосредственной опасности сначала назовите адрес или ближайший ориентир, затем объясните, что происходит.",
       "Անմիջական վտանգի դեպքում նախ հայտնեք հասցեն կամ մոտակա հայտնի վայրը, ապա նկարագրեք վտանգը։"),
      "https://mia.gov.am/en/emergency-call-management", "112"),
    O("safety", ("Ambulance", "Скорая помощь", "Շտապ բժշկական օգնություն"),
      ("Call 103 for urgent medical assistance. If the call does not connect, dial 112.",
       "Звоните 103, если нужна срочная медицинская помощь. Если не удаётся дозвониться, наберите 112.",
       "Շտապ բժշկական օգնության համար զանգահարեք 103։ Եթե զանգը չի միանում, հավաքեք 112։"),
      "https://english.hartak.am/guides/medical-care-in-armenia/", "103"),
    O("safety", ("Women’s Support Center", "Центр поддержки женщин (Women’s Support Center)", "Կանանց աջակցման կենտրոն"),
      ("For domestic abuse, ask about safety planning, shelter availability and options for you and your children.",
       "При домашнем насилии спросите о плане безопасности, местах в убежище и вариантах для вас и ваших детей.",
       "Ընտանեկան բռնության դեպքում հարցրեք անվտանգության պլանի, ապաստարանի և երեխայի հետ ապահով տեղ տեղափոխվելու մասին։"),
      "https://www.womensupportcenter.org/", "+374 99 887 808", "womens-support-center"),
    O("safety", ("Sexual Assault Crisis Center", "Кризисный центр помощи при сексуальном насилии (SACC)", "Սեռական բռնության ճգնաժամային կենտրոն"),
      ("The 24-hour line offers a starting point for psychological, social and legal support after sexual violence.",
       "Круглосуточная линия: первый шаг к психологической, социальной и юридической помощи после сексуального насилия.",
       "Շուրջօրյա թեժ գիծ։ Կարող եք դիմել հոգեբանական, սոցիալական և իրավական աջակցության համար։"),
      "https://saccarmenia.org/en_us/", "+374 77 991 280", "sacc"),
    O("safety", ("Regional support centres", "Центры поддержки в регионах", "Աջակցության կենտրոններ մարզերում"),
      ("Find your region in the ministry’s archived list. Confirm by phone or through the Women’s Support Center before travelling.",
       "Найдите свой регион в архивном списке министерства. Перед поездкой уточните по телефону или через Центр поддержки женщин.",
       "Նախարարության ցանկում գտեք ձեր մարզը։ Ցանկն արխիվային է․ նախ զանգահարեք կամ ճշտեք Կանանց աջակցման կենտրոնից։"),
      "https://old.mlsa.am/?page_id=19928"),

    # --- Social support and housing ---------------------------------------------------------
    O("support", ("Armenian Association of Social Workers (AASW)", "Ассоциация социальных работников Армении (AASW)", "Հայաստանի սոցիալական աշխատողների ասոցիացիա"),
      ("Ask for a local social worker or psychosocial support. Office: +374 60 540 150. The number below is the hotline listed by UNHCR.",
       "Спросите о социальном работнике рядом с вами или о психосоциальной поддержке. Офис: +374 60 540 150. Ниже указана горячая линия из списка УВКБ ООН.",
       "Խնդրեք ուղղորդել մոտակա սոցիալական աշխատանքի կենտրոն։ Գրասենյակ՝ +374 60 540 150։ Ստորև՝ ՄԱԿ ՓԳՀ-ի նշած թեժ գիծը։"),
      "https://www.aasw.org/en", "+374 95 605 600", "aasw"),
    O("support", ("Unified Social Service", "Единая социальная служба", "Միասնական սոցիալական ծառայություն"),
      ("Ask which territorial centre serves you and what documents you need for benefits or employment support.",
       "Узнайте, какой территориальный центр вас обслуживает и какие документы нужны для пособий или помощи с трудоустройством.",
       "Ճշտեք ձեր տարածքային կենտրոնը, նպաստների պայմանները, գրանցման կարգը և անհրաժեշտ փաստաթղթերը։"),
      "https://socservice.am/", "114"),
    O("support", ("Armenian Red Cross Society", "Армянское общество Красного Креста", "Հայկական Կարմիր խաչի ընկերություն"),
      ("Ask about humanitarian programmes currently available in your region and the nearest branch.",
       "Спросите, какие гуманитарные программы сейчас действуют в вашем регионе и где ближайшее отделение.",
       "Հարցրեք՝ ձեր մարզում ինչ մարդասիրական ծրագրեր են գործում և որտեղ է մոտակա մասնաճյուղը։"),
      "https://www.redcross.am/en/contacts.html", "8184", "red-cross"),
    O("support", ("Mission Armenia", "Миссия Армения", "«Առաքելություն Հայաստան»"),
      ("Ask about temporary accommodation, home care, psychosocial support or referral to a health facility.",
       "Спросите о временном жилье, уходе на дому, психосоциальной поддержке или направлении в медицинское учреждение.",
       "Հարցրեք ժամանակավոր կացարանի, տնային խնամքի, հոգեբանական աջակցության կամ բուժհաստատություն ուղղորդման մասին։"),
      UNHCR + "partners-and-contact-info/", "+374 10 444 792"),
    O("support", ("Housing support programme", "Программа жилищной поддержки", "Բնակարանային ապահովման ծրագիր"),
      ("For families displaced from Nagorno-Karabakh. Check current application windows and eligibility before preparing documents.",
       "Для семей, перемещённых из Нагорного Карабаха. Прежде чем готовить документы, проверьте сроки подачи и условия участия.",
       "Լեռնային Ղարաբաղից տեղահանված ընտանիքների համար։ Նախ ստուգեք՝ արդյոք ընդունվում են դիմումներ, և ովքեր կարող են դիմել։"),
      "https://housing.socservice.am/", "114"),

    # --- Migration and documentation --------------------------------------------------------
    O("migration", ("UNHCR Armenia: Help", "УВКБ ООН в Армении: помощь", "ՄԱԿ-ի Փախստականների հարցերով գերագույն հանձնակատար"),
      ("Ask about asylum, documents and referrals in Armenian, Russian or English. UNHCR services are free.",
       "Спросите об убежище, документах и направлениях на армянском, русском или английском языке. Услуги УВКБ ООН бесплатны.",
       "Ապաստան, փաստաթղթեր, ուղղորդում։ Սպասարկում՝ հայերեն, ռուսերեն և անգլերեն։ ՄԱԿ ՓԳՀ-ի ծառայություններն անվճար են։"),
      UNHCR, "0 8000 0025", "unhcr"),
    O("migration", ("Migration and Citizenship Service", "Служба миграции и гражданства", "Միգրացիայի և քաղաքացիության ծառայություն"),
      ("Check residence, citizenship, replacement documents or employment-based residence requirements.",
       "Уточните требования по виду на жительство, гражданству, замене документов или проживанию на основании работы.",
       "Ճշտեք կացության, քաղաքացիության, փաստաթղթի փոխարինման կամ աշխատանքի հիմքով կացության հարցերը։"),
      "https://migration.mia.gov.am/", "84-22", "republic-of-armenia"),
    O("migration", ("Temporary protection", "Временная защита", "Ժամանակավոր պաշտպանություն"),
      ("Read the official notice for people displaced from Nagorno-Karabakh. Confirm whether the decision applies to you.",
       "Прочитайте официальное сообщение для людей, перемещённых из Нагорного Карабаха. Уточните, распространяется ли решение на вас.",
       "Լեռնային Ղարաբաղից տեղահանված անձանց վերաբերյալ պաշտոնական հաղորդագրություն։ Ճշտեք՝ որոշումը տարածվո՞ւմ է ձեզ վրա։"),
      "https://migration.mia.gov.am/articles/news/070-1", "84-22", "republic-of-armenia"),
    O("migration", ("Hartak: National Services Gateway", "Hartak: единая платформа госуслуг", "Պետական ծառայությունների միասնական հարթակ"),
      ("Look up a public service and check how to apply, what documents are needed and whether there is a fee.",
       "Найдите государственную услугу и узнайте, как подать заявление, какие нужны документы и есть ли плата.",
       "Գտեք պետական ծառայության ընթացակարգը։ Ստուգեք դիմելու եղանակը, պահանջվող փաստաթղթերն ու վճարները։"),
      "https://hartak.am/"),
    O("migration", ("UNHCR partner directory", "Справочник партнёров УВКБ ООН", "ՄԱԿ ՓԳՀ-ի գործընկերների տեղեկատու"),
      ("Use the directory for addresses, hotlines and referral routes, including social work and legal assistance.",
       "В справочнике есть адреса, горячие линии и контакты для направления, в том числе социальная и юридическая помощь.",
       "Այստեղ գտեք կազմակերպությունների հասցեներն ու թեժ գծերը, այդ թվում՝ սոցիալական և իրավական աջակցության համար։"),
      UNHCR + "partners-and-contact-info/", "", "unhcr"),

    # --- Legal help and workplace rights ----------------------------------------------------
    O("legal", ("Public Defender’s Office", "Офис общественного защитника", "Հանրային պաշտպանի գրասենյակ"),
      ("Check eligibility for free legal advice or representation. 7-2 Zakyan St, 2nd floor, Yerevan. Ask for a regional contact.",
       "Узнайте, можете ли вы получить бесплатную юридическую консультацию или представительство. Ереван, ул. Закяна 7-2, 2 этаж. Спросите контакт в вашем регионе.",
       "Հարցրեք անվճար իրավաբանական օգնության պայմանների մասին։ Երևան, Զաքյան 7-2, 2-րդ հարկ։ Մարզում խնդրեք տեղական կապ։"),
      "https://www.hpg.am/", "+374 10 600 714", "public-defender"),
    O("legal", ("Human Rights Defender of Armenia", "Защитник прав человека Армении", "Մարդու իրավունքների պաշտպան"),
      ("If a public authority may have violated your rights, ask how to file a complaint. Alternative number: +374 96 116 100.",
       "Если государственный орган мог нарушить ваши права, спросите, как подать жалобу. Другой номер: +374 96 116 100.",
       "Եթե պետական կամ տեղական մարմինը խախտել է ձեր իրավունքները, հարցրեք՝ ինչպես բողոք ներկայացնել։ Այլ համար՝ +374 96 116 100։"),
      "https://ombuds.am/", "116"),
    O("legal", ("Health and Labour Inspection Body", "Инспекция по здравоохранению и труду", "Առողջապահական և աշխատանքի տեսչական մարմին"),
      ("Ask how to report unpaid wages, probation concerns or unsafe conditions at work.",
       "Узнайте, как сообщить о невыплаченной зарплате, проблемах с испытательным сроком или опасных условиях труда.",
       "Չվճարված աշխատավարձի, փորձաշրջանի կամ աշխատանքի անվտանգության խնդրի դեպքում ճշտեք դիմելու կարգը։"),
      "https://www.hlib.am/hotline/", "8107"),
    O("legal", ("UNHCR: Legal assistance", "УВКБ ООН: юридическая помощь", "Իրավական օգնություն փախստականներին"),
      ("Asylum seekers and refugees can check legal aid options and ask where to find a lawyer.",
       "Ищущие убежища и беженки могут узнать о вариантах юридической помощи и о том, где найти адвоката.",
       "Ապաստան հայցողների և փախստականների համար։ Ճշտեք խորհրդատվության և իրավաբանի ուղղորդման հնարավորությունը։"),
      UNHCR + "topics/legal-assistance/", "0 8000 0025", "unhcr"),
    O("legal", ("ARLIS: Armenian Labour Code", "ARLIS: Трудовой кодекс Армении", "ՀՀ աշխատանքային օրենսգիրք"),
      ("Consult the current text on workplace harassment (Art. 3.3), contract terms (Art. 84) and probation (Art. 91).",
       "Действующий текст о домогательствах на работе (ст. 3.3), условиях договора (ст. 84) и испытательном сроке (ст. 91).",
       "Աշխատավայրում ոտնձգություն՝ հոդ․ 3․3, պայմանագրի բովանդակություն՝ հոդ․ 84, փորձաշրջան՝ հոդ․ 91։"),
      "https://www.arlis.am/hy/acts/208687/latest", "", "arlis"),

    # --- Hospitals and medical centres ------------------------------------------------------
    O("health", ("Erebuni Medical Center", "Медицинский центр «Эребуни»", "«Էրեբունի» բժշկական կենտրոն"),
      ("14 Titogradyan St, Yerevan. Call to locate the right department or arrange a specialist appointment.",
       "Ереван, ул. Титоградян 14. Позвоните, чтобы найти нужное отделение или записаться к специалисту.",
       "Երևան, Տիտոգրադյան 14։ Զանգահարեք անհրաժեշտ բաժանմունքը կամ մասնագետի ընդունելության ժամը ճշտելու համար։"),
      "https://www.erebunimed.com/eng/contact-us", "+374 10 47 11 00", "erebuni"),
    O("health", ("Maternal and Child Health Research Center", "Научно-исследовательский центр охраны здоровья матери и ребёнка", "«Մարգարյան» ծննդատուն"),
      ("22 Mashtots Ave, Yerevan. Ask about antenatal appointments, maternity care and gynaecology.",
       "Ереван, пр. Маштоца 22. Спросите о наблюдении беременности, родах и гинекологии.",
       "Երևան, Մաշտոցի պող․ 22։ Հղիության հսկողություն, ծննդօգնություն և գինեկոլոգիական ծառայություններ։"),
      "https://morevmankan.am/arm/10/Contacts", "+374 60 68 58 48", "maternal-child-health"),
    O("health", ("Arabkir Medical Center: children and adolescents", "Медицинский центр «Арабкир»: дети и подростки", "«Արաբկիր» բժշկական համալիր"),
      ("30 Mamikonyants St, Yerevan. Give the child’s age and ask which paediatric department to contact.",
       "Ереван, ул. Мамиконянц 30. Назовите возраст ребёнка и спросите, в какое отделение обратиться.",
       "Երևան, Մամիկոնյանց 30։ Նշեք երեխայի տարիքը և ճշտեք՝ որ բաժանմունք դիմել։"),
      "https://arabkirmc.am/en/how/contact", "+374 15 400 300", "arabkir"),
    O("health", ("Gyumri Medical Center", "Гюмрийский медицинский центр", "Գյումրու բժշկական կենտրոն"),
      ("3/3 G. Nzhdeh St, Gyumri. Confirm specialist availability, appointment time and entrance.",
       "Гюмри, ул. Г. Нжде 3/3. Уточните, принимает ли специалист, время приёма и вход.",
       "Գյումրի, Գ․ Նժդեհի 3/3։ Ճշտեք մասնագետի առկայությունը, ընդունելության ժամն ու մուտքը։"),
      "https://www.gyumrimc.am/eng/41/Contact-Us/division.html", "+374 312 30311", "gyumri-medical-center"),
    O("health", ("Vanadzor Medical Center", "Ванадзорский медицинский центр", "Վանաձորի բժշկական կենտրոն"),
      ("2/42 G. Nzhdeh St, Vanadzor. Ask about outpatient appointments or hospital departments.",
       "Ванадзор, ул. Г. Нжде 2/42. Спросите об амбулаторном приёме или отделениях больницы.",
       "Վանաձոր, Գ․ Նժդեհի 2/42։ Հարցրեք ամբուլատոր ընդունելության և հիվանդանոցային ծառայությունների մասին։"),
      "https://www.vanmc.am/contact", "+374 322 23658", "vanadzor-medical-center"),

    # --- Family, health and education -------------------------------------------------------
    O("family", ("Hartak: Medical care in Armenia", "Hartak: медицинская помощь в Армении", "Բուժօգնության ուղեցույց"),
      ("Read about primary care. Ask the local clinic how to register with a family doctor and what to bring.",
       "Узнайте о первичной медицинской помощи. Спросите в поликлинике, как прикрепиться к семейному врачу и что взять с собой.",
       "Ծանոթացեք առաջնային բուժօգնության կարգին։ Պոլիկլինիկայից ճշտեք ընտանեկան բժշկի մոտ գրանցվելու պայմանները։"),
      "https://english.hartak.am/guides/medical-care-in-armenia/"),
    O("family", ("UNHCR: Health services", "УВКБ ООН: медицинские услуги", "ՄԱԿ ՓԳՀ: Առողջություն"),
      ("If you face barriers to care, ask which services are available for your status and what costs you may need to cover.",
       "Если вам трудно получить медицинскую помощь, спросите, какие услуги доступны при вашем статусе и что придётся оплатить.",
       "Եթե դժվարանում եք օգտվել բուժօգնությունից, ճշտեք՝ որ ծառայություններն են հասանելի ձեր կարգավիճակով և ինչն է վճարովի։"),
      UNHCR + "topics/health/", "0 8000 0025", "unhcr"),
    O("family", ("World Vision Armenia", "Ворлд Вижн Армения", "«Վորլդ Վիժն Հայաստան»"),
      ("Ask about child protection, psychosocial support and family programmes in your community.",
       "Спросите о защите детей, психосоциальной поддержке и семейных программах в вашей общине.",
       "Հարցրեք՝ ձեր համայնքում երեխաների պաշտպանության, հոգեբանական և ընտանեկան աջակցության ինչ ծրագրեր կան։"),
      "https://worldvision.am/", "+374 60 491 010", "world-vision"),
    O("family", ("UNHCR: Education", "УВКБ ООН: образование", "ՄԱԿ ՓԳՀ: Կրթություն"),
      ("Check school enrolment procedures or routes back into education. Ask what to do if records are missing.",
       "Узнайте, как записать ребёнка в школу или вернуться к учёбе. Спросите, что делать, если не хватает документов.",
       "Երեխային դպրոց ընդունելու կամ ուսումը շարունակելու համար ճշտեք փաստաթղթերի ցանկը։ Հարցրեք՝ ինչ անել, եթե որևէ փաստաթուղթ բացակայում է։"),
      UNHCR + "topics/education/", "0 8000 0025", "unhcr"),
    O("family", ("TUMO Center for Creative Technologies", "Центр креативных технологий TUMO", "ԹՈՒՄՈ ստեղծարար տեխնոլոգիաների կենտրոն"),
      ("Explore free creative technology learning for teens. Check the nearest location, age criteria and registration steps.",
       "Бесплатное обучение творческим технологиям для подростков. Узнайте ближайший центр, возраст и порядок записи.",
       "Դեռահասների համար տեխնոլոգիաների և ստեղծարար ոլորտների անվճար ուսուցում։ Ճշտեք կենտրոնը, տարիքն ու գրանցման կարգը։"),
      "https://tumo.org/frequently-asked-questions/", "", "tumo"),

    # --- Jobs and training ------------------------------------------------------------------
    O("jobs", ("staff.am", "staff.am", "staff.am"),
      ("Search by role and review the employer profile. Check language requirements, location, hours and how to apply.",
       "Ищите по должности и смотрите профиль работодателя. Проверьте требования к языку, место, часы и способ подачи.",
       "Որոնեք ըստ պաշտոնի։ Դիտեք գործատուի էջը և ճշտեք պահանջվող լեզուն, աշխատավայրը, ժամերն ու դիմելու ձևը։"),
      "https://staff.am/", "", "staff-am"),
    O("jobs", ("Job.am", "Job.am", "Job.am"),
      ("Try operator, sales assistant or office assistant. Narrow the results by town and compare schedules.",
       "Попробуйте слова «оператор», «продавец» или «офис-ассистент». Уточните город и сравните графики.",
       "Փորձեք «օպերատոր», «վաճառող» կամ «գրասենյակի օգնական» բառերը։ Զտեք ըստ քաղաքի և համեմատեք գրաֆիկները։"),
      "https://job.am/hy/jobs"),
    O("jobs", ("CareerCenter.am", "CareerCenter.am", "CareerCenter.am"),
      ("Look for programme and NGO vacancies alongside private-sector jobs. Check the deadline on each posting.",
       "Здесь есть вакансии программ и НКО, а также частных компаний. Проверяйте срок подачи в каждом объявлении.",
       "Փնտրեք նաև հասարակական կազմակերպությունների ու ծրագրերի հայտարարություններ։ Ստուգեք դիմելու վերջնաժամկետը։"),
      "https://careercenter.am/index.php/en/jobs", "", "careercenter"),
    O("jobs", ("Public employment services", "Государственная служба занятости", "Զբաղվածության պետական ծառայություններ"),
      ("Ask the Unified Social Service about free job-search help or vocational training. Explain your availability and location.",
       "Спросите в Единой социальной службе о бесплатной помощи в поиске работы или профессиональном обучении. Назовите удобные часы и место.",
       "Հարցրեք աշխատանքի տեղավորման անվճար օգնության և մասնագիտական ուսուցման մասին։ Նշեք ձեզ հարմար ժամերն ու բնակավայրը։"),
      UNHCR + "topics/work/", "114"),
    O("jobs", ("AGBU Women Coders", "AGBU: программирование для женщин", "ՀԲԸՄ: Ծրագրավորում կանանց համար"),
      ("For a possible move into technology, check course options, prerequisites and the next intake.",
       "Если вы думаете о работе в технологиях, узнайте о курсах, начальных требованиях и ближайшем наборе.",
       "Տեխնոլոգիական ոլորտում աշխատանքի համար ճշտեք ուսուցման ուղղությունները, նախնական գիտելիքներն ու հաջորդ ընդունելության օրը։"),
      "https://agbu.am/women-coders", "", "agbu"),

    # --- Women's initiatives and funding ----------------------------------------------------
    O("women", ("Women’s Fund Armenia", "Женский фонд Армении", "Կանանց հիմնադրամ Հայաստանում"),
      ("Ask about women’s rights initiatives and community projects. Email: info@womenfundarmenia.org. For urgent shelter, see “Safety and protection”.",
       "Спросите об инициативах по правам женщин и общественных проектах. Почта: info@womenfundarmenia.org. Если срочно нужно убежище, смотрите раздел «Безопасность и защита».",
       "Կանանց իրավունքների և համայնքային նախաձեռնությունների վերաբերյալ հարցեր։ Գրեք՝ info@womenfundarmenia.org։ Շտապ աջակցության համար տեսեք «Անվտանգություն և պաշտպանություն» բաժինը։"),
      "https://womenfundarmenia.org/contact/", "+374 98 244 933", "womens-fund-armenia"),
    O("women", ("Women’s Fund Armenia: Calls for proposals", "Женский фонд Армении: конкурсы проектов", "Հիմնադրամի դրամաշնորհային մրցույթներ"),
      ("Read the specific call. Check whether it accepts individuals, informal groups or registered organisations.",
       "Прочитайте условия конкурса. Узнайте, принимают ли заявки от частных лиц, инициативных групп или организаций.",
       "Կարդացեք յուրաքանչյուր մրցույթի պայմանները։ Ճշտեք՝ կարող եք դիմել որպես անհատ, նախաձեռնող խումբ կամ կազմակերպություն։"),
      "https://womenfundarmenia.org/calls-for-proposals/", "", "womens-fund-armenia"),
    O("women", ("AGBU Women Entrepreneurs", "AGBU: женщины-предпринимательницы", "ՀԲԸՄ: Կին ձեռներեցներ"),
      ("If you want to start or grow a small business, ask about training, mentoring and application requirements.",
       "Если вы хотите открыть или развить своё дело, спросите об обучении, наставничестве и условиях участия.",
       "Եթե ցանկանում եք սեփական գործ սկսել կամ զարգացնել, ճշտեք բիզնես դասընթացների և մենթորության հնարավորությունները։"),
      "https://agbu.am/women-entrepreneurs", "", "agbu"),
    O("women", ("HEKS/EPER Armenia", "HEKS/EPER Армения", "HEKS/EPER: Գյուղական համայնքների զարգացում"),
      ("Ask which rural development or humanitarian programmes currently cover your community. The contact comes from UNHCR’s directory.",
       "Спросите, какие программы развития села или гуманитарные программы сейчас действуют в вашей общине. Контакт из справочника УВКБ ООН.",
       "Հարցրեք՝ ձեր գյուղում կա՞ տնտեսական զարգացման կամ մարդասիրական աջակցության գործող ծրագիր։ Կոնտակտը՝ ՄԱԿ ՓԳՀ-ի ցանկից։"),
      UNHCR + "partners-and-contact-info/", "+374 44 244 007", "heks-eper"),
    O("women", ("ARLIS: Equal rights and opportunities", "ARLIS: равные права и возможности", "Հավասար իրավունքներ և հնարավորություններ"),
      ("Read Armenia’s law on equal rights and opportunities for women and men. For individual legal help, see “Legal help and workplace rights”.",
       "Закон Армении о равных правах и возможностях женщин и мужчин. За личной консультацией обратитесь в раздел «Юридическая помощь и трудовые права».",
       "Կանանց և տղամարդկանց հավասար իրավունքների մասին օրենք։ Անհատական դեպքի համար տեսեք «Իրավաբանական օգնություն» բաժինը։"),
      "https://www.arlis.am/hy/acts/138982", "", "arlis"),
]

# Entries of the first starter list that the guide replaces (old web address -> new English name).
# They are renamed in place, so a database that already has them does not show an organisation twice.
REPLACED = {
    "https://help.unhcr.org/armenia/": "UNHCR Armenia: Help",
    "https://socservice.am/": "Unified Social Service",
    "https://www.missionarmenia.org": "Mission Armenia",
    "https://www.redcross.am/en/home.html": "Armenian Red Cross Society",
}

# The names those entries had, so an entry the team has already rewritten is not touched.
OLD_NAMES = {
    "https://help.unhcr.org/armenia/": "UNHCR HELP Armenia",
    "https://socservice.am/": "Unified Social Service",
    "https://www.missionarmenia.org": "Mission Armenia",
    "https://www.redcross.am/en/home.html": "Armenian Red Cross Society",
}
