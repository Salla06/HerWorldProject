"""Load HERworld's starter content: tracks, lessons, quizzes, the everyday scenario
(website only), the Minecraft session page, surveys, draft guides and resources.

Run once on a new database:   python manage.py seed_content
Running it again updates the same items (matched by their web address) instead of duplicating them.

IMPORTANT: Armenian and Russian texts must be reviewed by native speakers before the pilot.
Facts (emergency number, civic facts, resources) must be re-checked by the team.
"""
import json
from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import Group, Permission
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import InviteCode
from core.content.help_organisations import OLD_NAMES, ORGANISATIONS, REPLACED
from core.models import Resource
from guides.models import Guide, GuideSource, GuideStep
from learning.models import Activity, Choice, Level, MinecraftSession, Question, Track
from surveys.models import Survey, SurveyQuestion

CONTENT = settings.BASE_DIR / "core" / "content"


def T(en, ru, hy):
    return {"en": en, "ru": ru, "hy": hy}


def tr(field, texts):
    """{'title': T(...)} -> {'title_en': ..., 'title_ru': ..., 'title_hy': ...}"""
    return {f"{field}_{lang}": value for lang, value in texts.items()}


def fields(**kwargs):
    out = {}
    for name, value in kwargs.items():
        out.update(tr(name, value) if isinstance(value, dict) else {name: value})
    return out


# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------

CIVICS_BODY = T(
    en="""- The capital city is Yerevan.
- The state language is Armenian. Many people also speak Russian.
- The flag has three horizontal stripes. From top to bottom: red, blue and orange (apricot).
- The currency is the Armenian dram (AMD, ֏).
- In an emergency, call 112. The call is free, day and night. The older numbers (911, 101, 102) are redirected to 112.

## Where to find official information
The Government's official website is gov.am. Many public services can be requested online at e-gov.am.""",
    ru="""- Столица: Ереван.
- Государственный язык: армянский. Многие также говорят по-русски.
- На флаге три горизонтальные полосы. Сверху вниз: красная, синяя и оранжевая (абрикосовая).
- Валюта: армянский драм (AMD, ֏).
- В экстренной ситуации звоните 112. Звонок бесплатный, круглосуточно. Старые номера (911, 101, 102) перенаправляются на 112.

## Где найти официальную информацию
Официальный сайт правительства: gov.am. Многие государственные услуги можно заказать онлайн на e-gov.am.""",
    hy="""- Մայրաքաղաքը Երևանն է։
- Պետական լեզուն հայերենն է։ Շատերը խոսում են նաև ռուսերեն։
- Դրոշն ունի երեք հորիզոնական շերտ։ Վերևից ներքև՝ կարմիր, կապույտ և նարնջագույն (ծիրանագույն)։
- Արժույթը հայկական դրամն է (AMD, ֏)։
- Արտակարգ իրավիճակում զանգահարեք 112։ Զանգն անվճար է, շուրջօրյա։ Հին համարները (911, 101, 102) վերահղվում են 112։

## Որտեղ գտնել պաշտոնական տեղեկություն
Կառավարության պաշտոնական կայքը gov.am-ն է։ Շատ պետական ծառայությունների համար կարելի է դիմել առցանց՝ e-gov.am կայքում։""",
)

INTERVIEW_BODY = T(
    en="""Employers remember examples, not adjectives. Instead of "I am hard-working", tell a short story in three parts:

- The situation: where were you, and what was the problem?
- What you did: your own action, in one or two sentences.
- The result: what changed thanks to you?

## Example
"At the school canteen, staff were often absent. I made a weekly rota so the canteen was always open. The complaints stopped."

## A gap in your work history?
This is normal. Explain it briefly and calmly, for example, that you had to move or care for your family. Then say which skills you used or learned during that time.

## Ask a question at the end
Prepare one question about the job, for example: "What would I learn in the first month?\"""",
    ru="""Работодатели запоминают примеры, а не прилагательные. Вместо «Я трудолюбивая» расскажите короткую историю из трёх частей:

- Ситуация: где вы были и в чём была проблема?
- Ваши действия: что сделали именно вы, в одном-двух предложениях.
- Результат: что изменилось благодаря вам?

## Пример
«В школьной столовой сотрудники часто отсутствовали. Я составила недельный график, и столовая всегда работала. Жалобы прекратились».

## Перерыв в работе?
Это нормально. Объясните коротко и спокойно, например, что вам пришлось переехать или ухаживать за семьёй. Затем скажите, какие навыки вы использовали или приобрели за это время.

## Задайте вопрос в конце
Подготовьте один вопрос о работе, например: «Чему я научусь в первый месяц?»""",
    hy="""Գործատուները հիշում են օրինակներ, ոչ թե ածականներ։ «Ես աշխատասեր եմ» ասելու փոխարեն պատմեք կարճ պատմություն՝ երեք մասից.

- Իրավիճակը. որտե՞ղ էիք և ի՞նչ խնդիր կար։
- Ի՞նչ արեցիք դուք. ձեր գործողությունը՝ մեկ-երկու նախադասությամբ։
- Արդյունքը. ի՞նչ փոխվեց ձեր շնորհիվ։

## Օրինակ
«Դպրոցի ճաշարանում աշխատակիցները հաճախ բացակայում էին։ Ես կազմեցի շաբաթական հերթափոխի գրաֆիկ, և ճաշարանը միշտ բաց էր։ Բողոքները դադարեցին»։

## Աշխատանքում ընդմիջո՞ւմ եք ունեցել
Դա նորմալ է։ Բացատրեք կարճ և հանգիստ, օրինակ՝ որ ստիպված եք եղել տեղափոխվել կամ խնամել ընտանիքին։ Հետո ասեք, թե ինչ հմտություններ եք օգտագործել կամ ձեռք բերել այդ ընթացքում։

## Վերջում հարց տվեք
Պատրաստեք մեկ հարց աշխատանքի մասին, օրինակ՝ «Ի՞նչ կսովորեմ առաջին ամսում»։""",
)

DIGITAL_BODY = T(
    en="""- A strong password is long. Join three random words and a number, for example: apricot-river-window-7.
- Never share a code you receive by SMS. Your bank or a public office will never ask you for it.
- If a message says you won a prize, or that you must pay or click urgently: stop, and ask someone you trust.
- Official websites in Armenia often end in .am (gov.am, e-gov.am). But .am alone does not prove that a site is official.
- A job offer abroad that asks you to pay a fee or send your passport is a warning sign. Check with a trusted organisation first.""",
    ru="""- Надёжный пароль должен быть длинным. Соедините три случайных слова и цифру, например: abrikos-reka-okno-7.
- Никогда не сообщайте код из SMS. Банк или госучреждение никогда не попросят его у вас.
- Если в сообщении говорится, что вы выиграли приз или должны срочно заплатить или нажать на ссылку, остановитесь и спросите человека, которому доверяете.
- Официальные сайты в Армении часто заканчиваются на .am (gov.am, e-gov.am). Но одно лишь .am не доказывает, что сайт официальный.
- Предложение работы за границей, где просят оплатить взнос или прислать паспорт, это тревожный сигнал. Сначала проверьте его в надёжной организации.""",
    hy="""- Ուժեղ գաղտնաբառը երկար է։ Միացրեք երեք պատահական բառ և թիվ, օրինակ՝ tsiran-get-patuhan-7։
- Երբեք մի՛ փոխանցեք SMS-ով ստացված կոդը։ Բանկը կամ պետական մարմինը երբեք այն չի խնդրի։
- Եթե հաղորդագրությունում ասվում է, որ մրցանակ եք շահել, կամ պետք է շտապ վճարել կամ սեղմել հղումը, կանգ առեք և հարցրեք մեկին, ում վստահում եք։
- Հայաստանում պաշտոնական կայքերը հաճախ ավարտվում են .am-ով (gov.am, e-gov.am)։ Բայց միայն .am-ը չի ապացուցում, որ կայքը պաշտոնական է։
- Արտասահմանում աշխատանքի առաջարկը, որի համար խնդրում են վճար կամ անձնագրի պատճեն, վտանգի նշան է։ Նախ ստուգեք վստահելի կազմակերպությունում։""",
)

# The Minecraft world is a centre with three places (owner, 25 Dec 2026). It has no shop and no
# workplace: the scenes of "Everyday conversations" exist on the website only.
MINECRAFT_BODY = T(
    en="""In a group session led by a facilitator, you visit our centre in Minecraft Education. It has three places:

- an administrative office,
- an interview preparation centre,
- a career advising space.

## Before the session
You can practise on this website first: the "Everyday conversations" scenes and the job interview topic.

## What you need
Your facilitator will tell you which computer or tablet to use and will give you an account for the session.""",
    ru="""На групповом занятии с ведущей вы посещаете наш центр в Minecraft Education. В нём три места:

- административный офис,
- центр подготовки к собеседованию,
- карьерная консультация.

## До занятия
Сначала можно потренироваться на этом сайте: сцены «Повседневные разговоры» и тема о собеседовании.

## Что нужно
Ведущая скажет, какой компьютер или планшет использовать, и выдаст учётную запись на время занятия.""",
    hy="""Վարողի հետ խմբային դասընթացի ժամանակ դուք այցելում եք մեր կենտրոնը Minecraft Education-ում։ Այնտեղ կա երեք վայր.

- վարչական գրասենյակ,
- հարցազրույցի նախապատրաստման կենտրոն,
- կարիերայի խորհրդատվության բաժին։

## Դասընթացից առաջ
Նախ կարող եք վարժվել այս կայքում՝ «Առօրյա զրույցներ» տեսարաններով և աշխատանքային հարցազրույցի թեմայով։

## Ինչ է պետք
Վարողը կասի, թե որ համակարգիչը կամ պլանշետը օգտագործել, և կտա հաշիվ դասի համար։""",
)


def q(prompt, choices, character=None, line="", explanation=None, scene=None, alt=None):
    return {"prompt": prompt, "choices": choices, "character": character, "line": line,
            "explanation": explanation, "scene": scene, "alt": alt}


def c(text, correct, feedback, phrase=""):
    return {"text": text, "correct": correct, "feedback": feedback, "phrase": phrase}


def reply(hy_line, en, ru):
    """Feedback for a scenario: the character's Armenian reply, with a translation for ru/en learners."""
    return T(f"«{hy_line}»: {en}", f"«{hy_line}»: {ru}", f"«{hy_line}»")


def phrase_choice(hy, en, ru, correct, feedback):
    # In Armenian the phrase is shown once (text = phrase); in ru/en the translation appears below it.
    return c(T(en, ru, hy), correct, feedback, phrase=hy)


# (code, order, pass mark, open without an account, name). The 90% was agreed by the team (30 Dec 2026).
LEVELS = [
    ("introductory", 1, 60, True, T("Introductory", "Начальный", "Սկսնակ")),
    ("advanced", 2, 90, False, T("Advanced", "Продвинутый", "Առաջադեմ")),
]

TRACKS = [
    {
        "slug": "life-in-armenia", "icon": "🏛️", "category": "everyday", "step": "learn", "order": 1, "required": True,
        "title": T("Life in Armenia: the basics", "Жизнь в Армении: основы", "Կյանքը Հայաստանում. հիմունքներ"),
        "summary": T("Key facts about the country, its language and public services.",
                     "Главное о стране, языке и государственных услугах.",
                     "Հիմնական փաստեր երկրի, լեզվի և պետական ծառայությունների մասին։"),
        "activities": [
            # Reading lessons stay as background but no longer count for the certificate: the project
            # lead's programme counts 3 activities (2 quizzes and the conversation scenes).
            {"slug": "armenia-at-a-glance", "kind": "lesson", "minutes": 5, "counts": False,
             "title": T("Armenia at a glance", "Армения с первого взгляда", "Հայաստանը մի հայացքով"),
             "intro": T("Five facts that help in daily life and in the civic knowledge test.",
                        "Пять фактов, которые помогут в жизни и на экзамене по гражданским знаниям.",
                        "Հինգ փաստ, որոնք օգնում են առօրյայում և քաղաքացիական գիտելիքների թեստում։"),
             "body": CIVICS_BODY},
            # The project lead's citizenship practice (HERworld_EN_HY.json, 19 Dec 2026): 3 questions, one
            # explanation each, citing Articles 20-22 of the Constitution. Armenian is her own wording.
            {"slug": "civic-basics-quiz", "kind": "quiz", "minutes": 5,
             "title": T("Preparing for the Armenian citizenship test", "Подготовка к экзамену на гражданство Армении",
                        "Նախապատրաստում ՀՀ քաղաքացիության թեստին"),
             "intro": T("Start with three facts about Armenia. Armenia’s capital is Yerevan. The state language is Armenian. The flag has red, blue and orange stripes.",
                        "Начните с трёх фактов об Армении. Столица Армении: Ереван. Государственный язык: армянский. На флаге красная, синяя и оранжевая полосы.",
                        "Սկսեք երեք փաստից։ Հայաստանի մայրաքաղաքը Երևանն է։ Պետական լեզուն հայերենն է։ Դրոշի շերտերը կարմիր, կապույտ և նարնջագույն են։"),
             "notice": T("This is a practice exercise. It does not replace the official test or cover every topic.",
                         "Это тренировочное упражнение. Оно не заменяет официальный экзамен и охватывает не все темы.",
                         "Սա ուսումնական վարժանք է։ Այն չի փոխարինում պաշտոնական թեստին և չի ընդգրկում բոլոր թեմաները։"),
             "source": (T("Read Articles 20–22 of the Constitution", "Прочитать статьи 20–22 Конституции (на английском)",
                          "Կարդալ Սահմանադրության 20–22-րդ հոդվածները (անգլերեն)"),
                        "https://www.concourt.am/en/normative-legal-bases/constitution-of-ra/sahmanadrowt-yown-2015-t-vakani-dektemberi-6-i-hanrak-veov-endownvats-p-op-okhowt-yownnerov"),
             "questions": [
                 q(T("What is the state language of Armenia?", "Какой язык является государственным в Армении?",
                     "Ո՞րն է Հայաստանի Հանրապետության պետական լեզուն։"), [
                     c(T("Russian", "Русский", "Ռուսերենը"), False, None),
                     c(T("Armenian", "Армянский", "Հայերենը"), True, None),
                     c(T("English", "Английский", "Անգլերենը"), False, None),
                 ], explanation=T("Article 20 identifies Armenian as the state language.",
                                  "Статья 20 называет армянский государственным языком.",
                                  "Հոդված 20-ի համաձայն՝ պետական լեզուն հայերենն է։")),
                 q(T("Which colours appear on the Armenian flag, from top to bottom?",
                     "Какие цвета на флаге Армении, сверху вниз?",
                     "Ի՞նչ հերթականությամբ են դասավորված Հայաստանի դրոշի գույները՝ վերևից ներքև։"), [
                     c(T("Blue, red, orange", "Синий, красный, оранжевый", "Կապույտ, կարմիր, նարնջագույն"), False, None),
                     c(T("Red, white, blue", "Красный, белый, синий", "Կարմիր, սպիտակ, կապույտ"), False, None),
                     c(T("Red, blue, orange", "Красный, синий, оранжевый", "Կարմիր, կապույտ, նարնջագույն"), True, None),
                 ], explanation=T("Article 21 describes three equal horizontal stripes. The blue stripe is in the middle.",
                                  "Статья 21 описывает три равные горизонтальные полосы. Синяя полоса находится посередине.",
                                  "Հոդված 21-ում նկարագրված են երեք հավասար հորիզոնական շերտերը։ Կապույտ շերտը մեջտեղում է։")),
                 q(T("Which city is Armenia’s capital?", "Какой город является столицей Армении?",
                     "Ո՞ր քաղաքն է Հայաստանի մայրաքաղաքը։"), [
                     c(T("Yerevan", "Ереван", "Երևան"), True, None),
                     c(T("Gyumri", "Гюмри", "Գյումրի"), False, None),
                     c(T("Vanadzor", "Ванадзор", "Վանաձոր"), False, None),
                 ], explanation=T("Article 22 names Yerevan as the capital.",
                                  "Статья 22 называет столицей Ереван.",
                                  "Հոդված 22-ի համաձայն՝ մայրաքաղաքը Երևանն է։")),
             ]},
        ],
    },
    {
        "slug": "digital-confidence", "icon": "📱", "category": "digital", "step": "learn", "order": 2, "required": False,
        "title": T("Digital confidence", "Цифровая уверенность", "Թվային վստահություն"),
        "summary": T("Use your phone safely: passwords, scams and official websites.",
                     "Безопасно пользуйтесь телефоном: пароли, мошенничество и официальные сайты.",
                     "Օգտագործեք հեռախոսն անվտանգ. գաղտնաբառեր, խարդախություն և պաշտոնական կայքեր։"),
        "activities": [
            {"slug": "stay-safe-online", "kind": "lesson", "minutes": 6,
             "title": T("Stay safe online", "Безопасность в интернете", "Անվտանգությունը համացանցում"),
             "intro": T("Five simple habits that protect you and your family.",
                        "Пять простых привычек, которые защитят вас и вашу семью.",
                        "Հինգ պարզ սովորություն, որոնք պաշտպանում են ձեզ և ձեր ընտանիքին։"),
             "body": DIGITAL_BODY},
            {"slug": "stay-safe-online-quiz", "kind": "quiz", "minutes": 4,
             "title": T("Safe or not safe?", "Безопасно или нет?", "Անվտա՞նգ է, թե՞ ոչ"),
             "intro": T("Three situations from everyday life.", "Три ситуации из жизни.", "Երեք իրավիճակ առօրյայից։"),
             "questions": [
                 q(T("Which password is the strongest?", "Какой пароль самый надёжный?", "Ո՞ր գաղտնաբառն է ամենաուժեղը։"), [
                     c(T("123456", "123456", "123456"), False,
                       T("This is one of the most guessed passwords in the world.",
                         "Это один из самых часто угадываемых паролей в мире.",
                         "Սա աշխարհում ամենահաճախ գուշակվող գաղտնաբառերից է։")),
                     c(T("Anna1990", "Anna1990", "Anna1990"), False,
                       T("A name and a birth year are easy to guess.", "Имя и год рождения легко угадать.",
                         "Անունն ու ծննդյան տարին հեշտ է գուշակել։")),
                     c(T("apricot-river-window-7", "abrikos-reka-okno-7", "tsiran-get-patuhan-7"), True,
                       T("Yes! Long and random, but easy for you to remember.",
                         "Да! Длинный и случайный, но вам легко запомнить.",
                         "Այո։ Երկար և պատահական, բայց ձեզ համար հեշտ հիշվող։")),
                 ]),
                 q(T("An SMS says: \"Your bank card is blocked. Send us the code you just received.\" What do you do?",
                     "Пришло SMS: «Ваша карта заблокирована. Отправьте нам код, который вы только что получили». Что делать?",
                     "SMS է եկել. «Ձեր քարտը արգելափակված է։ Ուղարկեք մեզ հենց նոր ստացած կոդը»։ Ի՞նչ անել։"), [
                     c(T("Send the code quickly", "Быстро отправить код", "Արագ ուղարկել կոդը"), False,
                       T("Never send this code. It lets someone enter your account.",
                         "Никогда не отправляйте этот код. С ним можно войти в ваш счёт.",
                         "Երբեք մի՛ ուղարկեք այս կոդը։ Դրանով կարող են մտնել ձեր հաշիվ։")),
                     c(T("Send nothing, and call the bank using the number on your card",
                         "Ничего не отправлять и позвонить в банк по номеру на карте",
                         "Ոչինչ չուղարկել և զանգել բանկ՝ քարտի վրա նշված համարով"), True,
                       T("Exactly. Use the number you already know, not the one in the message.",
                         "Именно. Звоните по номеру, который вы знаете, а не из сообщения.",
                         "Հենց այդպես։ Օգտագործեք ձեզ հայտնի համարը, ոչ թե հաղորդագրության մեջինը։")),
                     c(T("Reply and ask for more details", "Ответить и попросить подробности",
                         "Պատասխանել և մանրամասներ խնդրել"), False,
                       T("Better not to reply at all: scammers use replies to keep talking.",
                         "Лучше вообще не отвечать: мошенники используют ответы, чтобы продолжить разговор.",
                         "Ավելի լավ է ընդհանրապես չպատասխանել. խարդախներն օգտագործում են պատասխանները։")),
                 ]),
                 q(T("Someone offers you a very well-paid job abroad, but you must pay a fee first. What is the safest choice?",
                     "Вам предлагают очень высокооплачиваемую работу за границей, но сначала нужно заплатить взнос. Как безопаснее поступить?",
                     "Ձեզ առաջարկում են շատ լավ վարձատրվող աշխատանք արտասահմանում, բայց նախ պետք է վճարել։ Ո՞րն է ամենաանվտանգ ընտրությունը։"), [
                     c(T("Pay quickly before the offer ends", "Быстро заплатить, пока предложение действует",
                         "Արագ վճարել, քանի դեռ առաջարկը գործում է"), False,
                       T("Pressure to pay fast is a classic warning sign.",
                         "Давление «заплатить быстрее» является классическим тревожным сигналом.",
                         "Շտապ վճարելու ճնշումը վտանգի դասական նշան է։")),
                     c(T("Check with a trusted organisation before paying anything",
                         "Проверить в надёжной организации, прежде чем платить",
                         "Ստուգել վստահելի կազմակերպությունում՝ նախքան որևէ բան վճարելը"), True,
                       T("Yes. A mentor or a support organisation can help you check.",
                         "Да. Наставница или организация поддержки помогут проверить.",
                         "Այո։ Մենթորը կամ աջակցող կազմակերպությունը կօգնի ստուգել։")),
                     c(T("Send a copy of your passport to reserve the place",
                         "Отправить копию паспорта, чтобы забронировать место",
                         "Ուղարկել անձնագրի պատճենը՝ տեղն ամրագրելու համար"), False,
                       T("Never send copies of your documents to people you do not know.",
                         "Никогда не отправляйте копии документов незнакомым людям.",
                         "Երբեք մի՛ ուղարկեք ձեր փաստաթղթերի պատճենները անծանոթ մարդկանց։")),
                 ]),
             ]},
        ],
    },
    {
        "slug": "job-interview", "icon": "💼", "category": "career", "step": "learn", "order": 3, "required": True,
        "title": T("Preparing for a job interview", "Подготовка к собеседованию", "Պատրաստվել աշխատանքային հարցազրույցի"),
        "summary": T("Talk about your experience with confidence, even after a career break.",
                     "Уверенно рассказывайте о своём опыте, даже после перерыва в работе.",
                     "Վստահ պատմեք ձեր փորձի մասին, նույնիսկ աշխատանքում ընդմիջումից հետո։"),
        "activities": [
            {"slug": "your-story-with-examples", "kind": "lesson", "minutes": 7, "counts": False,
             "title": T("Tell your story with examples", "Расскажите о себе на примерах", "Պատմեք ձեր մասին օրինակներով"),
             "intro": T("A simple method to answer the most common interview questions.",
                        "Простой способ отвечать на самые частые вопросы на собеседовании.",
                        "Պարզ մեթոդ՝ հարցազրույցի ամենատարածված հարցերին պատասխանելու համար։"),
             "body": INTERVIEW_BODY},
            # The project lead's job interview practice (HERworld_EN_HY.json, 19 Dec 2026). Each question
            # asks which option best meets a goal; no voice recording, no personal history asked.
            {"slug": "interview-practice", "kind": "quiz", "minutes": 5,
             "title": T("Practise a job interview", "Потренируйтесь перед собеседованием",
                        "Պատրաստվեք աշխատանքի հարցազրույցին"),
             "intro": T("Think of a time you solved a problem at work, at home or while volunteering. What happened? What did you do? What changed?",
                        "Вспомните случай, когда вы решили проблему на работе, дома или в волонтёрстве. Что произошло? Что вы сделали? Что изменилось?",
                        "Հիշեք մի դեպք, երբ աշխատանքում, տանը կամ կամավորություն անելիս խնդիր եք լուծել։ Ի՞նչ էր պատահել։ Ի՞նչ արեցիք։ Ի՞նչ փոխվեց։"),
             "body": T("“Two volunteers arrived for the same shift. I made a shared calendar. After that, everyone could check their hours before coming in.”",
                       "«Две волонтёрки пришли на одну и ту же смену. Я сделала общий календарь. После этого каждая могла заранее проверить свои часы.»",
                       "«Երկու կամավոր նույն հերթափոխին էին եկել։ Բոլորի համար ընդհանուր օրացույց կազմեցի։ Դրանից հետո յուրաքանչյուրը կարող էր նախապես ստուգել իր հերթափոխի ժամերը»։"),
             "questions": [
                 q(T("Which answer shows how you organised a task?",
                     "Какой ответ показывает, как вы организовали работу?",
                     "Ո՞ր պատասխանից է պարզ դառնում, թե ինչպես եք կազմակերպել աշխատանքը։"), [
                     c(T("I enjoy organising things.", "Мне нравится всё организовывать.", "Սիրում եմ կազմակերպչական աշխատանքը։"), False, None),
                     c(T("I worked in a busy office.", "Я работала в очень загруженном офисе.", "Աշխատել եմ շատ զբաղված գրասենյակում։"), False, None),
                     c(T("I sorted orders by date so we could send the urgent ones first.",
                         "Я разложила заказы по датам, чтобы сначала отправлять срочные.",
                         "Պատվերները դասավորեցի ըստ ամսաթվի, որպեսզի նախ ուղարկենք հրատապները։"), True, None),
                 ], explanation=T("The example names your action and explains its purpose.",
                                  "В этом примере названо ваше действие и объяснена его цель.",
                                  "Օրինակից պարզ է՝ ինչ եք արել և ինչ նպատակով։")),
                 q(T("How could you explain a career break while keeping personal details private?",
                     "Как объяснить перерыв в работе, не раскрывая личных подробностей?",
                     "Ինչպե՞ս ներկայացնել աշխատանքային դադարը՝ առանց անձնական մանրամասներ հայտնելու։"), [
                     c(T("I took time away for family reasons. I’m ready to return to customer service.",
                         "Я сделала перерыв по семейным обстоятельствам. Я готова вернуться к работе с клиентами.",
                         "Ընտանեկան պատճառներով որոշ ժամանակ չեմ աշխատել։ Պատրաստ եմ վերադառնալ հաճախորդների սպասարկման ոլորտ։"), True, None),
                     c(T("I’ll describe every family issue in detail.", "Я подробно расскажу обо всех семейных проблемах.",
                         "Մանրամասն կպատմեմ ընտանեկան բոլոր խնդիրների մասին։"), False, None),
                     c(T("I’ll say I was employed throughout, even though I wasn’t.",
                         "Я скажу, что всё это время работала, хотя это не так.",
                         "Կասեմ, որ ամբողջ ընթացքում աշխատել եմ, թեև այդպես չէ։"), False, None),
                 ], explanation=T("A brief, truthful answer can lead back to the work you are ready to do. Use only details that fit your situation.",
                                  "Короткий и честный ответ помогает вернуться к разговору о работе, к которой вы готовы. Используйте только то, что подходит к вашей ситуации.",
                                  "Կարճ ու անկեղծ պատասխանով կարող եք կրկին անցնել այն աշխատանքին, որին պատրաստ եք։ Նշեք միայն ձեր իրավիճակին համապատասխանող փաստերը։")),
                 q(T("Which question helps you understand the first month in the role?",
                     "Какой вопрос поможет понять, что ждёт вас в первый месяц работы?",
                     "Ո՞ր հարցը կօգնի հասկանալ՝ ինչ է սպասվում աշխատանքի առաջին ամսում։"), [
                     c(T("When was the company founded?", "Когда была основана компания?", "Ե՞րբ է հիմնադրվել ընկերությունը։"), False, None),
                     c(T("What would you expect me to do in my first month?", "Чего вы ждёте от меня в первый месяц?",
                         "Ի՞նչ եք ակնկալում ինձանից առաջին ամսում։"), True, None),
                     c(T("How many offices do you have?", "Сколько у вас офисов?", "Քանի՞ գրասենյակ ունեք։"), False, None),
                 ], explanation=T("Asking about expectations helps you picture the first tasks.",
                                  "Вопрос об ожиданиях помогает представить первые задачи.",
                                  "Ակնկալիքների մասին հարցն օգնում է պատկերացնել առաջին առաջադրանքները։")),
             ]},
        ],
    },
    {
        "slug": "a-day-in-herworld", "icon": "💬", "category": "everyday", "step": "practise", "order": 4, "required": True,
        "title": T("A day in HERworld", "День в HERworld", "Մի օր HERworld-ում"),
        "summary": T("Practise everyday Armenian at the passport office, at work and in a shop, then join a group session in Minecraft.",
                     "Практикуйте повседневный армянский в паспортном столе, на работе и в магазине, а затем приходите на групповое занятие в Minecraft.",
                     "Վարժվեք առօրյա հայերենում՝ անձնագրային բաժնում, աշխատավայրում և խանութում, ապա մասնակցեք Minecraft-ի խմբային դասընթացին։"),
        "activities": [
            # The project lead's simulation (HERworld_EN_HY.json, 19 Dec 2026): four scenes in three
            # places. At the ticket machine only A goes on; at the window, at work and in the shop every
            # reply is fine ("never penalise a request for clarification"). Armenian and English are her
            # wording; Russian drafted for review. Dialogue stays colloquial Armenian on purpose.
            {"slug": "everyday-conversations", "kind": "scenario", "minutes": 8,
             "title": T("Everyday conversations", "Повседневные разговоры", "Առօրյա զրույցներ"),
             "intro": T("Start at the passport office, meet a colleague and stop at the shop. Choose what you would say and read the reply. You can try a different phrase at any time.",
                        "Начните в паспортном столе, познакомьтесь с коллегой и зайдите в магазин. Выберите, что бы вы сказали, и прочитайте ответ. В любой момент можно попробовать другую фразу.",
                        "Սկսեք անձնագրային բաժնից, ծանոթացեք գործընկերոջ հետ և այցելեք խանութ։ Ընտրեք՝ ինչ կասեիք, ապա կարդացեք պատասխանը։ Ցանկացած պահի կարող եք փորձել մեկ այլ արտահայտություն։"),
             "notice": T("The office and prices are fictional. Use these scenes to practise speaking.",
                         "Учреждение и цены вымышлены. Эти сцены нужны, чтобы практиковаться в разговоре.",
                         "Գրասենյակն ու գները պայմանական են։ Տեսարանները նախատեսված են խոսքը վարժելու համար։"),
             "questions": [
                 q(T("You want to replace your passport. Which option do you choose?",
                     "Вы хотите заменить паспорт. Какой вариант вы выберете?",
                     "Ուզում եք փոխել անձնագիրը։ Ո՞ր տարբերակը կընտրեք։"), [
                     phrase_choice("Անձնագրի փոխանակում", "Passport replacement", "Замена паспорта", True,
                                   T("Take ticket A137. The display says A137 → Window 3.",
                                     "Возьмите талон A137. На табло написано: A137 → окно 3.",
                                     "Վերցրեք A137 կտրոնը։ Էկրանին գրված է՝ A137 → պատուհան 3։")),
                     phrase_choice("Պատրաստի անձնագրի ստացում", "Collect a ready passport", "Получение готового паспорта", False,
                                   T("This queue is for collection. Try another option.",
                                     "Эта очередь для получения. Попробуйте другой вариант.",
                                     "Այս հերթը պատրաստի անձնագիրը ստանալու համար է։ Կրկին ընտրեք։")),
                     phrase_choice("Հասցեի հաշվառում", "Address registration", "Регистрация по адресу", False,
                                   T("This is the address registration queue. Try again.",
                                     "Это очередь на регистрацию по адресу. Попробуйте ещё раз.",
                                     "Սա հասցեի հաշվառման հերթն է։ Կրկին փորձեք։")),
                     phrase_choice("Կներեք, ո՞ր կոճակը սեղմեմ։", "Excuse me, which button should I press?",
                                   "Извините, какую кнопку нажать?", False,
                                   T("Choose “Passport replacement”.", "Выберите «Замена паспорта».",
                                     "Ընտրեք «Անձնագրի փոխանակում»։")),
                 ], character=T("Ticket machine", "Терминал очереди", "Հերթի կտրոն"),
                   scene=T("Take a queue ticket", "Возьмите талон очереди", "Վերցրեք հերթի կտրոն"),
                   alt=T("A ticket machine beside the waiting area.", "Терминал очереди рядом с залом ожидания.",
                         "Հերթի կտրոն տրամադրող սարք՝ սպասասրահի կողքին։")),
                 q(T("Hello, how can I help?", "Здравствуйте, слушаю вас.", "Բարև ձեզ, լսում եմ։"), [
                     phrase_choice("Բարև ձեզ, ուզում եմ անձնագիրս փոխել։", "Hello, I’d like to replace my passport.",
                                   "Здравствуйте, я хочу заменить паспорт.", True,
                                   reply("Սկսենք։ Ձեր հերթի կտրոնը ձեզ մո՞տ է։", "Let’s get started. Do you have your ticket?",
                                         "Начнём. Талон у вас с собой?")),
                     phrase_choice("Կներեք, ճի՞շտ եմ մոտեցել։", "Excuse me, am I at the right window?",
                                   "Извините, я подошла к нужному окну?", True,
                                   reply("Այո՛, եթե ձեր համարը A137 է։", "Yes, if your number is A137.",
                                         "Да, если ваш номер A137.")),
                     phrase_choice("Ի՞նչ փաստաթղթեր ներկայացնեմ։", "Which documents should I present?",
                                   "Какие документы мне предоставить?", True,
                                   reply("Եկեք միասին նայենք ձեր դիմումին։", "Let’s look at your application together.",
                                         "Давайте вместе посмотрим ваше заявление.")),
                     phrase_choice("Կներեք, մի անգամ էլ կասե՞ք։", "Could you repeat that, please?",
                                   "Повторите, пожалуйста.", True,
                                   reply("Իհարկե։ Ասեք՝ ինչ հարցով եք եկել։", "Of course. Tell me what brings you here.",
                                         "Конечно. Скажите, по какому вы вопросу.")),
                 ], character=T("Clerk", "Сотрудница", "Աշխատակից"), line="Բարև ձեզ, լսում եմ։",
                   scene=T("Window 3", "Окно 3", "Պատուհան 3"),
                   alt=T("A clerk under the sign A137 → 3.", "Сотрудница под табличкой A137 → 3.",
                         "Աշխատակից՝ «A137 → 3» ցուցանակի տակ։")),
                 q(T("Looks like the printer’s gone for coffee again.", "Похоже, принтер опять ушёл пить кофе.",
                     "Էլի սուրճի ա գնացել էս տպիչը։"), [
                     phrase_choice("Շաքարով ա՞ խմում։", "Does it take sugar?", "Он пьёт с сахаром?", True,
                                   reply("Առանց շաքարի։ Դու թուղթը տուր։", "No sugar. Just pass the paper.",
                                         "Без сахара. Лучше дай бумагу.")),
                     phrase_choice("Թուղթը պրծե՞լ ա։", "Has it run out of paper?", "Бумага закончилась?", True,
                                   reply("Հա, մի քանի թերթ դնենք։", "Yes, let’s put in a few sheets.",
                                         "Да, давай положим несколько листов.")),
                     phrase_choice("Ցույց կտա՞ս՝ ոնց ա աշխատում։", "Can you show me how it works?",
                                   "Покажешь, как он работает?", True,
                                   reply("Իհարկե։ Սկզբում էս դարակն ենք բացում։", "Of course. First we open this tray.",
                                         "Конечно. Сначала открываем этот лоток.")),
                     phrase_choice("Մյուս տպիչից օգտվե՞մ։", "Should I use the other printer?",
                                   "Мне воспользоваться другим принтером?", True,
                                   reply("Հա, պատուհանի մոտին ուղարկի։", "Yes, send it to the one by the window.",
                                         "Да, отправь на тот, что у окна.")),
                 ], character=T("Colleague", "Коллега", "Գործընկեր"), line="Էլի սուրճի ա գնացել էս տպիչը։",
                   scene=T("First day at work", "Первый день на работе", "Առաջին աշխատանքային օրը"),
                   alt=T("A colleague stands beside a printer with an empty paper tray.",
                         "Коллега стоит у принтера с пустым лотком для бумаги.",
                         "Գործընկերը կանգնած է տպիչի կողքին։ Թղթի դարակը դատարկ է։")),
                 q(T("That’s 1,200 dram. Do you need a bag?", "С вас 1 200 драмов. Пакет нужен?",
                     "Հազար երկու հարյուր դրամ։ Տոպրակ պե՞տք ա։"), [
                     phrase_choice("Հա, մի հատ փոքր, խնդրում եմ։", "Yes, a small one, please.",
                                   "Да, маленький, пожалуйста.", True,
                                   reply("Խնդրեմ, էս փոքրն է։", "Here’s a small one.", "Вот, пожалуйста, маленький.")),
                     phrase_choice("Չէ, շնորհակալ եմ, պայուսակ ունեմ։", "No, thank you. I have my own bag.",
                                   "Нет, спасибо, у меня своя сумка.", True,
                                   reply("Շատ լավ։ Ահա ձեր խնձորները։", "Great. Here are your apples.",
                                         "Отлично. Вот ваши яблоки.")),
                     phrase_choice("Տոպրակն ինչքա՞ն ա։", "How much is a bag?", "Сколько стоит пакет?", True,
                                   reply("Քսան դրամ։ Վերցնե՞ք։", "Twenty dram. Would you like one?",
                                         "Двадцать драмов. Возьмёте?")),
                     phrase_choice("Կներեք, չլսեցի։", "Sorry, I didn’t hear that.", "Извините, я не расслышала.", True,
                                   reply("Տոպրակ տա՞մ, թե՞ ձեր պայուսակի մեջ եք դնելու։",
                                         "Would you like a bag or will you use your own?",
                                         "Дать пакет или положите в свою сумку?")),
                 ], character=T("Cashier", "Кассир", "Գանձապահ"), line="Հազար երկու հարյուր դրամ։ Տոպրակ պե՞տք ա։",
                   scene=T("At the neighbourhood shop", "В магазине у дома", "Թաղամասի խանութում"),
                   alt=T("A cashier holds a bag beside the apples.", "Кассир держит пакет рядом с яблоками.",
                         "Գանձապահը խնձորների կողքին տոպրակ է պահում։")),
             ]},
            # The web address keeps its first name so that running this command again updates the page.
            {"slug": "minecraft-street", "kind": "minecraft", "minutes": 60, "counts": False,
             "title": T("Group session in Minecraft Education", "Групповое занятие в Minecraft Education",
                        "Խմբային դասընթաց Minecraft Education-ում"),
             "intro": T("Visit our Minecraft centre: an administrative office, interview preparation and career advising.",
                        "Посетите наш центр в Minecraft: административный офис, подготовка к собеседованию и карьерная консультация.",
                        "Այցելեք մեր կենտրոնը Minecraft-ում՝ վարչական գրասենյակ, հարցազրույցի նախապատրաստում և կարիերայի խորհրդատվություն։"),
             "body": MINECRAFT_BODY},
        ],
    },
]

CONFIDENCE_QUESTIONS = [
    ("conf_interview", T("I feel confident in a job interview.", "Я чувствую себя уверенно на собеседовании.",
                         "Ինձ վստահ եմ զգում աշխատանքային հարցազրույցի ժամանակ։")),
    ("conf_paperwork", T("I know where to go and what to do for my documents.",
                         "Я знаю, куда идти и что делать с моими документами.",
                         "Գիտեմ, թե ուր գնալ և ինչ անել իմ փաստաթղթերի համար։")),
    ("conf_armenian", T("I feel comfortable speaking Armenian in everyday situations.",
                        "Мне комфортно говорить по-армянски в повседневных ситуациях.",
                        "Ինձ հարմար եմ զգում հայերեն խոսելիս առօրյա իրավիճակներում։")),
    ("conf_digital", T("I can use a phone or computer to find information and apply for things.",
                       "Я могу пользоваться телефоном или компьютером, чтобы найти информацию и подать заявку.",
                       "Կարող եմ օգտագործել հեռախոս կամ համակարգիչ՝ տեղեկություն գտնելու և դիմելու համար։")),
    ("conf_network", T("I know people who can help me find work.", "Я знаю людей, которые могут помочь мне найти работу.",
                       "Ճանաչում եմ մարդկանց, ովքեր կարող են օգնել ինձ աշխատանք գտնել։")),
]
WORK_NOW = ("work_now", T("Do you currently have paid work?", "Есть ли у вас сейчас оплачиваемая работа?",
                          "Ներկայումս վճարովի աշխատանք ունե՞ք։"))

# The device she uses for the site and access to a computer are two questions on purpose: many women
# visit on a phone and still have a computer somewhere, which the Minecraft simulations need (30 Dec 2026).
DEVICE_QUESTIONS = [
    ("device_main", T("Which device do you use most often to visit this website?",
                      "С какого устройства вы чаще всего заходите на этот сайт?",
                      "Ո՞ր սարքով եք ամենից հաճախ այցելում այս կայքը։"), "device"),
    ("computer_access", T("Do you have access to a computer for the Minecraft Education simulations? It can be your own, "
                          "or one you can use at home, at work or somewhere else. A laptop counts.",
                          "Есть ли у вас доступ к компьютеру для симуляций в Minecraft Education? Это может быть ваш "
                          "компьютер или тот, которым вы можете пользоваться дома, на работе или в другом месте. Ноутбук тоже подходит.",
                          "Հասանելի՞ է ձեզ համակարգիչ՝ Minecraft Education-ի սիմուլյացիաներին մասնակցելու համար։ Այն կարող է լինել ձերը "
                          "կամ մեկը, որից կարող եք օգտվել տանը, աշխատավայրում կամ այլ տեղ։ Նոութբուքը նույնպես հարմար է։"), "yesno"),
]

SURVEYS = [
    {"slug": "starting-questionnaire", "kind": "baseline", "open": False,
     "title": T("Starting questionnaire", "Анкета в начале программы", "Մեկնարկային հարցաթերթիկ"),
     "intro": T("How do you feel today? There are no right or wrong answers.",
                "Как вы себя чувствуете сегодня? Здесь нет правильных и неправильных ответов.",
                "Ինչպե՞ս եք ձեզ զգում այսօր։ Ճիշտ կամ սխալ պատասխաններ չկան։"),
     "questions": [(code, text, "scale") for code, text in CONFIDENCE_QUESTIONS] + [(*WORK_NOW, "yesno")]
     + DEVICE_QUESTIONS},
    {"slug": "end-of-programme-questionnaire", "kind": "endline", "open": False,
     "title": T("End-of-programme questionnaire", "Анкета в конце программы", "Ծրագրի ավարտի հարցաթերթիկ"),
     "intro": T("The same questions as at the start, so we can see what changed for you.",
                "Те же вопросы, что и в начале, чтобы увидеть, что изменилось для вас.",
                "Նույն հարցերը, ինչ սկզբում, որպեսզի տեսնենք՝ ինչ է փոխվել ձեզ համար։"),
     "questions": [(code, text, "scale") for code, text in CONFIDENCE_QUESTIONS] + [(*WORK_NOW, "yesno")]},
    {"slug": "your-opinion", "kind": "satisfaction", "open": False,
     "title": T("Your opinion about HERworld", "Ваше мнение о HERworld", "Ձեր կարծիքը HERworld-ի մասին"),
     "intro": T("Two minutes to help us improve.", "Две минуты, чтобы помочь нам стать лучше.",
                "Երկու րոպե՝ մեզ օգնելու համար։"),
     "questions": [
         ("sat_overall", T("Overall, how satisfied are you with HERworld?", "В целом, насколько вы довольны HERworld?",
                           "Ընդհանուր առմամբ, որքանո՞վ եք գոհ HERworld-ից։"), "scale"),
         ("sat_useful", T("What I learned is useful in my life.", "То, чему я научилась, полезно в моей жизни.",
                          "Այն, ինչ սովորեցի, օգտակար է իմ կյանքում։"), "scale"),
         ("sat_recommend", T("Would you recommend HERworld to a friend?", "Порекомендуете ли вы HERworld подруге?",
                             "Խորհուրդ կտա՞ք HERworld-ը ընկերուհուն։"), "yesno"),
         ("sat_improve", T("What should we improve?", "Что нам улучшить?", "Ի՞նչ բարելավենք։"), "text"),
     ]},
]

DRAFT_GUIDES = [
    {"slug": "free-legal-and-social-help", "category": "social", "order": 1,
     "title": T("Finding free legal and social help", "Где найти бесплатную юридическую и социальную помощь",
                "Որտեղ գտնել անվճար իրավական և սոցիալական օգնություն"),
     "summary": T("For refugees, asylum-seekers and displaced women who need advice about their rights, documents or social support.",
                  "Для беженок, ищущих убежища и перемещённых женщин, которым нужна консультация о правах, документах или социальной поддержке.",
                  "Փախստական, ապաստան հայցող և տեղահանված կանանց համար, ովքեր խորհրդատվության կարիք ունեն իրավունքների, փաստաթղթերի կամ սոցիալական աջակցության վերաբերյալ։"),
     "you_need": T("Your phone\nA few notes about your question", "Ваш телефон\nНесколько заметок о вашем вопросе",
                   "Ձեր հեռախոսը\nՄի քանի նշում ձեր հարցի մասին"),
     "cost": T("Free", "Бесплатно", "Անվճար"),
     "steps": [
         (T("Write down your question in one or two sentences", "Запишите свой вопрос в одном-двух предложениях",
            "Գրի առեք ձեր հարցը մեկ-երկու նախադասությամբ"),
          T("For example: \"Which documents do I need to register my child at school?\"",
            "Например: «Какие документы нужны, чтобы записать ребёнка в школу?»",
            "Օրինակ՝ «Ի՞նչ փաստաթղթեր են պետք երեխային դպրոց գրանցելու համար»։")),
         (T("Call the free UNHCR hotline", "Позвоните на бесплатную горячую линию УВКБ ООН",
            "Զանգահարեք ՄԱԿ ՓԳՀ անվճար թեժ գիծ"),
          T("0 8000 0025. They give information about UNHCR and partner assistance programmes. [Team: check the opening hours.]",
            "0 8000 0025. Там рассказывают о программах помощи УВКБ ООН и партнёров. [Команде: проверить часы работы.]",
            "0 8000 0025։ Այնտեղ տեղեկություն են տալիս ՄԱԿ ՓԳՀ-ի և գործընկերների օգնության ծրագրերի մասին։ [Թիմին՝ ստուգել աշխատանքային ժամերը։]")),
         (T("Ask a HERworld mentor to come with you or help you prepare", "Попросите наставницу HERworld помочь подготовиться",
            "Խնդրեք HERworld-ի մենթորին օգնել պատրաստվել"),
          T("Use the 'Ask for a consultation' button on your path page.", "Нажмите «Попросить о консультации» на странице вашего пути.",
            "Օգտագործեք «Խնդրել խորհրդատվություն» կոճակը ձեր ուղու էջում։")),
     ],
     "sources": [("UNHCR HELP Armenia: Partners and contact information",
                  "https://help.unhcr.org/armenia/partners-and-contact-info/")]},
    {"slug": "replacing-your-passport", "category": "documents", "order": 2,
     "title": T("Replacing your Armenian passport", "Замена армянского паспорта", "Հայաստանի անձնագրի փոխանակում"),
     "summary": T("[DRAFT: to be written and checked by the team against the official source.]",
                  "[ЧЕРНОВИК: команде написать и проверить по официальному источнику.]",
                  "[ՍԵՎԱԳԻՐ: թիմը պետք է գրի և ստուգի պաշտոնական աղբյուրով։]"),
     "steps": [(T("Check which documents you need", "Узнайте, какие документы нужны", "Ստուգեք, թե ինչ փաստաթղթեր են պետք"), T("", "", "")),
               (T("Take a queue ticket at the office", "Возьмите талон очереди", "Վերցրեք հերթի կտրոն"), T("", "", "")),
               (T("Submit your application at the window", "Подайте заявление в окне", "Ներկայացրեք դիմումը պատուհանում"), T("", "", "")),
               (T("Collect your new passport", "Получите новый паспорт", "Ստացեք նոր անձնագիրը"), T("", "", ""))],
     "sources": []},
]


class Command(BaseCommand):
    help = "Load or update HERworld's starter content."

    @transaction.atomic
    def handle(self, *args, **options):
        for code, order, percent, is_open, name in LEVELS:
            Level.objects.get_or_create(code=code, defaults=fields(
                order=order, pass_percent=percent, open_to_visitors=is_open, name=name))
        slugs = {}
        for t in TRACKS:
            values = fields(
                title=t["title"], summary=t["summary"], icon=t["icon"], step=t["step"], order=t["order"],
                category=t["category"], required_for_certificate=t["required"], is_published=True)
            # Every starter topic is introductory. The level is only set on creation, so running this
            # again keeps the level and the required quiz the team chose in the admin.
            track, _ = Track.objects.update_or_create(
                slug=t["slug"], defaults=values,
                create_defaults={**values, "level": Level.objects.get(code="introductory")})
            for i, a in enumerate(t["activities"], start=1):
                act, _ = Activity.objects.update_or_create(slug=a["slug"], defaults=fields(
                    track=track, order=i, kind=a["kind"], title=a["title"], intro=a.get("intro", T("", "", "")),
                    body=a.get("body", T("", "", "")), notice=a.get("notice", T("", "", "")),
                    source_label=a["source"][0] if a.get("source") else T("", "", ""),
                    source_url=a["source"][1] if a.get("source") else "", minutes=a["minutes"],
                    counts_for_certificate=a.get("counts", True), is_published=True))
                slugs[a["slug"]] = act
                if "questions" in a:
                    # Update questions and choices in place (by position) rather than recreating them,
                    # so pictures the team uploaded for a scene survive a new run of this command.
                    for qi, qd in enumerate(a["questions"], start=1):
                        question, _ = Question.objects.update_or_create(activity=act, order=qi, defaults=fields(
                            prompt=qd["prompt"], character=qd["character"] or T("", "", ""),
                            explanation=qd.get("explanation") or T("", "", ""), character_line=qd["line"],
                            scene_title=qd.get("scene") or T("", "", ""), image_alt=qd.get("alt") or T("", "", "")))
                        for ci, cd in enumerate(qd["choices"], start=1):
                            Choice.objects.update_or_create(question=question, order=ci, defaults=fields(
                                text=cd["text"], feedback=cd["feedback"] or T("", "", ""), phrase=cd["phrase"],
                                is_correct=cd["correct"]))
                        question.choices.filter(order__gt=len(qd["choices"])).delete()
                    act.questions.filter(order__gt=len(a["questions"])).delete()
                if act.kind == Activity.Kind.MINECRAFT:
                    # Also clears the link that older databases have to the website scenes.
                    act.script = slugs[a["script"]] if a.get("script") else None
                    act.save(update_fields=["script"])

        mc = slugs["minecraft-street"]
        if not mc.sessions.exists():
            MinecraftSession.objects.create(
                activity=mc, starts_at=timezone.now().replace(hour=15, minute=0, second=0, microsecond=0) + timedelta(days=10),
                place="EXAMPLE: edit or delete this session in the admin", capacity=10,
                **tr("join_instructions", T(
                    "Come 10 minutes early. A facilitator will give you a tablet and an account. Call the facilitator if you are late.",
                    "Приходите за 10 минут. Ведущая выдаст планшет и учётную запись. Если опаздываете, позвоните ведущей.",
                    "Եկեք 10 րոպե շուտ։ Վարողը կտա պլանշետ և հաշիվ։ Եթե ուշանում եք, զանգահարեք վարողին։")))

        for s in SURVEYS:
            survey, _ = Survey.objects.update_or_create(slug=s["slug"], defaults=fields(
                title=s["title"], intro=s["intro"], kind=s["kind"], is_active=True, open_to_learners=s["open"]))
            # Once someone has answered, existing questions stay as they are (deleting one would delete its
            # answers) and only questions that are missing are added.
            if not survey.responses.exists():
                survey.questions.all().delete()
            known = set(survey.questions.values_list("code", flat=True))
            for i, (code, text, kind) in enumerate(s["questions"], start=1):
                if code not in known:
                    SurveyQuestion.objects.create(survey=survey, order=i, code=code, kind=kind,
                                                  is_required=s["kind"] == "baseline", **tr("text", text))

        self._courses()
        self._organisations()

        for g in DRAFT_GUIDES:
            guide, created = Guide.objects.get_or_create(slug=g["slug"], defaults=fields(
                title=g["title"], summary=g["summary"], category=g["category"], order=g["order"],
                you_need=g.get("you_need", T("", "", "")), cost_and_time=g.get("cost", T("", "", "")),
                is_published=False))
            if created:
                for i, (title, details) in enumerate(g["steps"], start=1):
                    GuideStep.objects.create(guide=guide, order=i, **fields(title=title, details=details))
                for label, url in g["sources"]:
                    GuideSource.objects.create(guide=guide, url=url, **tr("label", T(label, label, label)))

        self._groups()
        invite, _ = InviteCode.objects.get_or_create(cohort="Pilot 1", defaults={"uses_left": 30})
        self.stdout.write(self.style.SUCCESS(
            f"HERworld content loaded. Pilot invite code: {invite.code} (cohort 'Pilot 1', {invite.uses_left} uses left)."))

    def _courses(self):
        """The team's courses (core/content/courses.json). A course is only created, never changed: once it
        is on the site, the team edits it in the admin and this command leaves it alone."""
        for t in json.loads((CONTENT / "courses.json").read_text(encoding="utf-8")):
            if Track.objects.filter(slug=t["slug"]).exists():
                continue
            quiz = Activity.objects.filter(slug=t["required_quiz"]).first() if t.get("required_quiz") else None
            track = Track.objects.create(**fields(
                slug=t["slug"], title=t["title"], summary=t["summary"], icon=t["icon"], order=t["order"],
                category=t["category"], level=Level.objects.get(code=t["level"]), required_quiz=quiz,
                counts_for_academy=t["academy"], required_for_certificate=False))
            for i, a in enumerate(t["activities"], start=1):
                activity = Activity.objects.create(**fields(
                    track=track, order=i, slug=a["slug"], kind=a["kind"], title=a["title"], minutes=a["minutes"],
                    intro=a.get("intro", T("", "", "")), body=a.get("body", T("", "", "")),
                    counts_for_certificate=False))
                for qi, q_data in enumerate(a.get("questions", []), start=1):
                    question = Question.objects.create(**fields(
                        activity=activity, order=qi, prompt=q_data["prompt"], explanation=q_data["explanation"]))
                    for ci, text in enumerate(q_data["choices"]):
                        Choice.objects.create(**fields(
                            question=question, order=ci + 1, text=text, is_correct=ci == q_data["correct"]))

    def _organisations(self):
        """The Help page's organisations (core/content/help_organisations.py). Like courses, an
        organisation that is already on the site is left as the team has it."""
        shared = Counter(o["url"] for o in ORGANISATIONS if o["url"])
        for i, o in enumerate(ORGANISATIONS, start=1):
            texts = fields(name=o["name"], description=o["description"])
            old_url = next((url for url, name in REPLACED.items() if name == o["name"]["en"]), None)
            # The four organisations of the first version take the text and logo of the team's guide.
            resource = Resource.objects.filter(url=old_url, name_en=OLD_NAMES[old_url], logo="").first() if old_url else None
            if resource is None:
                known = Q(name_en=o["name"]["en"])
                if shared[o["url"]] == 1:
                    known |= Q(url=o["url"])
                if Resource.objects.filter(known).exists():
                    continue
                resource = Resource(is_published=True)
            for name, value in {**texts, "category": o["category"], "url": o["url"], "phone": o["phone"], "order": i}.items():
                setattr(resource, name, value)
            if o["logo"]:
                path = f"logos/{o['logo']}.png"  # several entries share a logo: one file is enough
                if not default_storage.exists(path):
                    default_storage.save(path, ContentFile((CONTENT / path).read_bytes()))
                resource.logo = path
            resource.save()

    def _groups(self):
        """Two ready-made permission groups for team members (tick 'staff status' + add them to a group)."""
        def perms(app_models, actions):
            codenames = [f"{a}_{m}" for _, m in app_models for a in actions]
            return Permission.objects.filter(codename__in=codenames,
                                             content_type__app_label__in={app for app, _ in app_models})

        facilitators, _ = Group.objects.get_or_create(name="Facilitators")
        facilitators.permissions.set(
            perms([("accounts", "user"), ("accounts", "pilotapplication"), ("accounts", "invitecode"), ("mentoring", "mentorrequest"),
                   ("mentoring", "mentorsession"), ("mentoring", "referral"), ("learning", "minecraftsession"),
                   ("core", "feedback")], ["view", "change", "add"])
            | perms([("learning", "attempt"), ("surveys", "surveyresponse"), ("certificates", "certificate")], ["view"]))
        editors, _ = Group.objects.get_or_create(name="Content editors")
        editors.permissions.set(perms(
            [("learning", "track"), ("learning", "activity"), ("learning", "question"), ("learning", "choice"),
             ("guides", "guide"), ("guides", "guidestep"), ("guides", "guidesource"), ("core", "resource"),
             ("core", "vacancy"), ("core", "teammember"), ("surveys", "survey"), ("surveys", "surveyquestion")],
            ["view", "change", "add", "delete"]))
