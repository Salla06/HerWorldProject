# Technical decision log

Newest first. Each entry: date, decision, context, alternatives, reason, consequences, approval.

---

## 2026-12-31 · The walk on the welcome page, picture boxes on the Learn page

- **Decision (owner, after trying an example):** only the pink band at the top of the welcome page is replaced, by the walk
  through the town. Its label, headline and buttons stay; the introduction has the owner's new sentence. Everything below
  stays. The four picture boxes of the learner's Home also open the Learn page and lead to the topics below them.
- **How:** the page scrolls normally and a sticky stage follows it. No library, no scroll capture. Without movement the same
  content is a plain page.
- **Alternatives:** the whole example page (not wanted by the owner); a looping animation (it would move beside the text).
- **Claude's details, shown in the pull request:** the short sentence of each stop is kept from the example.
- **Approval:** owner, 31 Dec 2026.

## 2026-12-31 · The consultation request opens after half of one course in each of the four areas

- **Decision (owner):** half of one course in each area, about halfway to the certificate. It replaces the three activities.
- **How half is counted (Claude's detail):** by steps, rounded up. A step is a lesson, a set of scenes or a quiz, so 2 of 4 or
  3 of 5. A quiz counts once taken to the end, passed or not. A course with one step, such as "A day in HERworld", needs that
  step. Steps of two courses are not added up. Minecraft and lessons-only topics do not count, as for the certificate.
- **Alternatives:** half of all the courses in each area, which would be harder than the certificate; after one course.
- **Consequences:** the rule is `is_consultation_open` in `learning/progress.py`. A request already sent stays open to her. The
  admin no longer has a box for it. `Activity.counts_for_certificate` is not read any more; the column is kept until the
  owner agrees to drop it.
- **Approval:** owner, 31 Dec 2026 (option A).

## 2026-12-31 · A tab opened before an update reloads by itself

- **Context:** the owner saw the new Home without its styles. `hx-boost` swaps the body and keeps the head, so a tab opened
  before the update showed the new page with the old style file. Reproduced with two versions behind one address.
- **Decision:** each page sends its version (`core/assets.py`) with every page change. When it differs from the server's,
  `AssetVersionMiddleware` answers `HX-Redirect` and the browser loads the page whole. Forms are handled first and only once.
  Tabs from before this change send no version and count as outdated. Back no longer mixes versions either.
- **Alternatives:** switching `hx-boost` off (every page change would blink); a check in JavaScript (tabs already open would
  not have it); htmx's head extension (one more library).
- **Limits:** a form sent back with errors from an outdated tab is still shown with the old styles until the next page.
  A link to a part of a page (`#...`) opens at the top that one time.
- **Approval:** bug fix, not needed. Login, quiz and learning rules do not change.

## 2026-12-31 · One certificate, for one finished course in each of the four areas

- **Decision (owner):** the certificate asks for the four learning areas instead of three activities. An area is finished with
  one course. There is one certificate, in the owner's design of 31 Dec; the Academy certificate is no longer given.
- **What a finished course is (Claude's detail, shown to the owner in the pull request):** lessons and scenes done and every
  quiz passed. Minecraft is not needed. A topic with lessons only does not count. A finished course still counts once the team
  unpublishes it. All four areas are always needed.
- **Certificates already given** stay valid, with the text and design they were given with (`Certificate.kind`).
- **Alternatives:** every course of every area (about 15 hours, and each new course would move the goal).
- **Consultation request:** decided separately, see the entry above.
- **Consequences:** `area_progress` in `learning/progress.py` is the only place for the rule. The dashboard's completion figure
  now counts women who finished the four areas. No column is added or removed; old admin fields have new labels.
- **Approval:** owner, 31 Dec 2026, for the rule, the single certificate and its text.

## 2026-12-31 · Five houses, four picture boxes and a page for each area

- **Context:** after trying the street with a building per topic, the owner asked for only five houses (the four areas and
  the certificate), four large boxes instead of the list, and area pages that are neither all pink nor rigid, with images
  of Armenia. A version without pink looked like another website, so the brand colours came back as the base.
- **Decision:** `learning/town.py` draws one house per area with a window per course. New page `/my-path/<area>/` for
  logged-in learners, with the courses of that area. A course is shown as finished by the certificate's rule (everything
  done and every quiz passed). Landscapes and course pictures are our own drawings. No database change, no library.
- **Alternatives:** photographs (free photo libraries refuse automated downloads; the owner can still send some); a side
  menu with a card per course (first demo, not kept).
- **Consequences:** replaces the building per topic, the panel beside the street and the topic list of the entry below. A course is one step
  further from Home, except the one to continue with, which has its button at the top.
- **Approval:** the owner approved the demo on 31 Dec 2026; the pages are reviewed in their pull request.

## 2026-12-31 · The learner's Home is a street, generated from the topics

- **Context:** the owner found the learner's Home pale and static, rejected the cherry tree there, and chose "The walk"
  among three directions shown on 31 Dec: the pixel woman walks through a town and topics are buildings.
- **Decision:** `learning/town.py` draws each building from the topic: one floor per activity, a floor lights up when the
  activity is finished, a grey building with a closed door is locked. The last building is the certificate. Progress and
  locks still come from `progress.py` and `access.py`; the town only shows them. What she saw last time (finished counts,
  locks, where she stood) is kept in her session, so a new light or a newly opened topic plays once. No new personal data,
  no database change, no library.
- **Alternatives:** one fixed picture (cannot follow topics the team adds); a canvas game (no keyboard, screen reader or
  slow-phone support).
- **Consequences:** choosing a building shows what is inside before opening it, one step more than the old cards. The
  cards stay one click away under "See all topics as a list". Pixel art now covers the town as well as the practice world.
- **Approval:** direction chosen by the owner on 31 Dec 2026; this step is reviewed in its pull request.

## 2026-12-31 · Four learning areas and six beginner courses

- **Context:** the team wrote a curriculum of 23 courses in four areas. The pilot starts about 6 Jan 2027.
- **Decision (owner):** six beginner courses first, unpublished until the team has checked them. Current topics and
  certificates stay, except Digital confidence, which the new course on digital safety replaces: the team unpublishes it
  when the new one goes online.
- **Areas:** the five pathways of 25 Dec become Practical, Social and Economic Integration and Personal Empowerment.
  "A day in HERworld" moves to Social, "Women's rights" to Personal Empowerment, all job topics to Economic.
- **Private file instead of the repository:** the repository is public, so the answers cannot be in it. The team uploads
  the courses in the admin. Alternative rejected: typing 18 lessons and 48 questions by hand in three languages.
- **Pass mark:** 75% (6 of 8), as the curriculum asks, as a level of the quizzes only. The courses are Introductory: open
  to everybody, no lock, not counted for a certificate.
- **Preview:** team accounts open drafts at their normal address, instead of a separate preview page to maintain.
- **Consequences:** a topic added later must be given one of the four areas; an area without a published topic is hidden.
- **Approval:** courses, order and Digital confidence: owner, 31 Dec 2026. The four areas come from the owner's curriculum;
  the way they are applied to the current topics is to be confirmed with the pull request.

## 2026-12-31 · The people behind HERworld: one row per person, photos prepared by the site

- **Context:** the owner asked to work on this section and sent the team's slide (portrait, role, what each person does).
- **Decision:** a wine field with one row per person instead of cards. The existing "short bio" is shown as a list when it
  has several lines, so no database change. Photos uploaded in the admin become square JPEGs of at most 800 px, without
  hidden data such as the place where they were taken (`core/photos.py`, Pillow was already installed).
- **Alternatives:** five narrow columns like the slide (Armenian and Russian do not fit), or details shown on a tap (hides text).
- **Consequences:** the original photo is not kept on the site. Names, photos and texts are typed in the admin, not
  stored in this public repository.
- **Approval:** owner, 31 Dec 2026, who also confirmed that the five teammates agree to appear with photo and full name.

## 2026-12-31 · The cherry tree stays on Log in and Join only

- **Context:** the owner approved the "living tree" on 30 Dec for one step at a time, then found on 31 Dec that the motif
  was on every page, which was never the wish: the tree was meant for Log in and Join.
- **Decision:** the changes of PR 32, 33 and 35 are taken back with git revert, so history is kept. No data is touched:
  those steps had no migration. This replaces the two decisions of 30 Dec about the tree and the learner's Home.
- **Alternatives:** wait for the new designs (leaves the rejected look online during the pilot).
- **Consequences:** those pages look as on 30 Dec until new ideas are agreed.
- **Approval:** requested by the owner, 31 Dec 2026.

## 2026-12-31 · Help sends the whole list and the browser shows one part

- **Context:** part of the redesign. Help had about 40 organisations in equal boxes, some 20 phone screens.
- **Decision:** the page still contains every part; a small script shows the one she chose. The choice is in the address
  (`#need-legal`), so a mentor can send a link to one part.
- **Alternatives:** one page per need from the server (slower on a weak connection, a request for each choice); native
  `<details>` (the page jumps when one closes above the other).
- **Consequences:** without JavaScript the full list shows. A paperwork answer appears once a guide is published; until then
  its notice is under "Migration and documentation". Old anchors `#help-near-you`, `#jobs` and `#paperwork` are gone.
- **Approval:** direction approved by the owner on 30 Dec 2026; this step is reviewed in its pull request.

## 2026-12-31 · New design for the HERworld Academy certificate

- **Context:** the owner sent the team's newest certificate design (a picture, 31 Dec 2026) and asked to use it.
- **Decision:** the Academy PDF follows it: mauve border, pale pink paper, the HERworld wordmark above, the logo below,
  Armenian left and English right. The certificate for the three activities keeps its "Engraved" style, because the
  new design names the Academy and its course.
- **Added to the design:** the code, its address and the QR, small in the bottom right corner. Without them an
  employer could not check the certificate.
- **Fonts:** the picture looks set in Futura, a paid font. Jost (free, similar shapes) replaces it, with Noto Sans
  Armenian. The slanted Armenian is that font leaned by 11 degrees, in this design only.
- **Wordmark:** `static/img/herworld-wordmark.png` was cut out of the team's full logo, because the picture was too
  small to print.
- **Consequences:** certificates already issued take the new design when downloaded again; name, date and code do not change.
- **Approval:** design supplied by the owner, 31 Dec 2026. That it applies to the Academy certificate only was told to
  the owner the same day, not confirmed yet.

## 2026-12-30 · Automatic reply to the contact form

- **Context:** the owner asked that a visitor who writes gets an immediate reply, from contact.herworldarm@gmail.com, and
  proposed the Gmail API with OAuth.
- **Decision:** the existing form gets an optional email address, so writing anonymously still works. One reply per
  message, sent by the site's existing email code, with the team's Gmail address as `Reply-To`.
- **Alternatives:** the Gmail API shows the Gmail address as sender, but needs a Google Cloud project, a stored key to the
  team's mailbox and new dependencies. The reply has one sending function (`accounts/emails.py`), so the service can change.
- **Consequences:** three new columns on Feedback, no data changed. Limits in `core/contact.py` protect strangers'
  inboxes and the sign-up codes' daily allowance.
- **Also decided:** a notice to the team's inbox for each message, without its text; messages kept 12 months. They are
  deleted at each new message and each start of the site, because a scheduled job on Render is a separate paid service.
- **Approval:** owner, 30 Dec 2026 (text, sending through Brevo, address, notice, 12 months).

## 2026-12-30 · The learner's Home is drawn from her progress, and remembers what she saw in the session

- **Context:** step 2 of the living tree. The page must show what changed since her last visit.
- **Decision:** `learning/tree.py` turns the existing progress and locks into blossoms. The last seen state is a short list
  in her session (topic number, activities done, locked or not). No migration, no new personal data, no change to rules.
- **Alternatives:** a database field (a migration for a decoration); browser storage (stays on a shared computer after she
  logs out).
- **Consequences:** after logging out, a change she has not seen yet is not replayed; the topic is open all the same. The
  second button ("Continue learning"), which could point to a different activity than the first, is gone: one next step.
- **Approval:** direction approved by the owner on 30 Dec 2026; this step is reviewed in its pull request.

## 2026-12-30 · A cherry tree as the thread of the site, built step by step

- **Context:** the owner found the site static and pale and asked for a proposal before any change.
- **Decision:** the "living tree": buds, flowers and petals carry a meaning (not started, done, arrival or success).
  Step 1 is Log in and Join, and removes "What women told us" from the welcome page.
- **How:** static SVG drawings, CSS, and one small script with a canvas for the petals. No new library, no change to
  accounts, registration rules or the database. Rules are in `docs/DESIGN.md`.
- **Alternatives:** an animation library or a video (heavy on small phones and mobile data); Join split over
  several screens (more steps for the learner).
- **Consequences:** the floating pixel shapes of the Join page (21 Dec) are gone. Moving decoration has a stop button.
- **Approval:** owner, 30 Dec 2026 (direction and step 1).

## 2026-12-30 · Online on Render's paid plan from the start

- **Context:** the owner decided to use the paid plan right away. This replaces "free plan first", decided earlier the same day.
- **Decision:** `render.yaml` uses the paid plans and the disk again (about $14 a month). `prepare_site` stays: it saves
  the owner from typing commands, and works for a new deployment and for one started on the free plan.
- **Approval:** owner, 30 Dec 2026.

## 2026-12-30 · Emails with the HERworld look

- **Context:** the owner asked to customize the registration code email, then chose the same design for all four
  emails (code, accepted, waiting list, password reset).
- **Decision:** each email is sent in two versions, designed HTML and plain text with the same wording. The shared
  look is `templates/emails/base.html`; `accounts/emails.py` sends the first three in the learner's language.
- **Header picture:** loaded from the site (`static/img/email-header.png`, not the hashed name, so old emails keep
  it after an update). Embedding it in each email was rejected: some apps then show it as an attachment.
- **Consequences:** no new dependency, no database change, no new text to translate.
- **Approval:** owner, 30 Dec 2026 (after a preview).

## 2026-12-30 · Online on Render's free plan first (replaced the same day)

- **Context:** the paid setup costs about $14 a month. The owner chose to show the site to the team for free and to
  move to the paid plan just before participants join.
- **Decision:** `render.yaml` uses the free plan. The free plan has no Shell, so `prepare_site` loads the content and
  creates the first team account at the first start.
- **The admin password** is generated by Render and stays there. The repository is public: nothing secret is in it.
- **Alternatives:** asking the owner to type a password in the Blueprint form (a weak one could be chosen, and it is
  asked only once); a public "first account" page (whoever arrives first would own the site).
- **Consequences:** limits and the later move are in `docs/DEPLOYMENT.md`. The database must be upgraded within 30 days.
- **Approval:** owner, 30 Dec 2026.

## 2026-12-30 · The team's courses and organisations are loaded once, then belong to the admin

- **Context:** teammates supplied an Academy course (six weeks), a women's rights module, a guide to useful
  apps and a guide to support services with logos. The owner asked for a CV course from this material.
- **Decision:** the texts are files in `core/content/` (`courses.json`, `help_organisations.py`, `logos/`).
  `seed_content` creates what is missing and never changes what exists, so edits in the admin are kept.
  Each Academy week is its own topic under Career development, which makes "Write a CV" a course on its own.
  Weeks 1 to 5 are Introductory; week 6 is Advanced and opens with the week 5 quiz.
- **The older starter topics still follow the code:** running `seed_content` again rewrites those texts.
- **Not from the team:** the Russian text (drafted by AI, to be reviewed) and one sentence changed in the
  final review (it said no certificate is issued automatically).
- **Text format:** `[text](address)`, `> ` framed example and `! Title` hidden answer were added to the simple
  format of `core/templatetags/herworld.py`. Everything typed is still escaped.
- **Approval:** requested by the owner, 30 Dec 2026.

## 2026-12-30 · A second certificate, next to the first

- **Context:** the team's template certifies the job course and the course on women's rights; the existing
  certificate covers the three pilot activities. The owner chose to keep both.
- **Decision:** `Certificate.kind` (`pathway` or `academy`) and `Track.counts_for_academy`. The Academy
  certificate follows the template (Armenian and English side by side) and adds the code and QR used by the public check.
- **Rule:** every lesson and quiz finished, and the final quiz passed. The weekly and safety quizzes need only
  be finished, because the team's course says they are for practice. **To confirm:** the final quiz has the
  Advanced pass mark (90%, so 8 of 8 on the first try, unlimited retakes); the team's own scoring guide suggests 75% with
  practical work marked by a mentor, which the site does not record.
- **Signature lines** stay empty, to be signed by hand. The names of the signatories were not supplied.
- **The first certificate still opens the mentor request**; the Academy one does not.
- **Approval:** owner, 30 Dec 2026 (keep both).

## 2026-12-30 · Levels, and topics that open when a quiz is passed

- **Context:** the owner's brief: topics of different difficulty, introductory ones open to everyone,
  harder ones locked until a prerequisite quiz is passed, about 90% for harder quizzes, configurable,
  unlimited retakes, enforced on the server.
- **Decision:** a `Level` table (name, order, pass mark, open to visitors), edited in the admin, with
  two rows to start: Introductory (60%, open to visitors) and Advanced (90%, members only). Each topic
  has a level and, optionally, one quiz to pass first (`Track.required_quiz`). `learning/access.py`
  is the only place that decides, and every learning address goes through it.
- **The score is the share of questions answered right on the first try.** Since 20 Dec a learner must
  find every right answer to finish a quiz, so the final result is always 100% and cannot be the measure.
  With 3 questions, 90% means 3 of 3.
- **Once passed, always passed** (`Attempt.passed_at`): a worse retake or a stricter pass mark never
  closes a topic again. The best score is kept and attempts are counted.
- **Not told she failed:** the quiz end says what opens the next topic and offers a retake, in line
  with the project lead's rules.
- **Visitors now read introductory lessons without an account.** This replaces the members-only
  lessons of 18 Dec. Minecraft sessions, Help, progress and certificates still need an account.
- **Chosen by the developer, to confirm:** the 60% of the Introductory level; all existing topics are
  Introductory, so nothing is locked until the team marks a topic Advanced or gives it a quiz.
- **Limit:** results are saved for accepted participants only (20 Dec), so an applicant cannot
  unlock a topic before the team accepts her.
- **Alternatives:** a fixed list of levels in the code (not extensible by the team); several required
  quizzes per topic (not asked, one is enough for a chain).
- **Approval:** requested by the owner, 30 Dec 2026.

## 2026-12-30 · The registration questionnaire is compulsory

- **Context:** the owner's brief: no account is complete without it, no way round it, the validated
  questions are kept, and two device questions are added.
- **Decision:** the starting questionnaire is the last step after the email code. A middleware
  (`surveys/registration.py`) sends a learner who has not answered it back to it from every page,
  except log out, privacy, contact, download my data and delete my account. The team and mentors are
  not asked. Accounts created earlier are asked at their next visit.
- **Applications reach the team only once it is answered** (the dashboard counts the unfinished ones).
- **Alternatives:** a check in each view (one forgotten page is a way round); putting the questions in
  the sign-up form (a lost code would lose the answers, and the survey tools would not be reused).
- **Privacy:** the answers are now a condition of joining, and two facts are new (device mainly used,
  access to a computer). The privacy notice says so. How long answers are kept is still to decide.
- **Approval:** requested by the owner, 30 Dec 2026.

## 2026-12-30 · Dashboard figures count learners, once each

- **Context:** the owner asked for accurate statistics. Four figures were wrong: "started" counted
  only finished activities, activity completion included team accounts, satisfaction counted answers
  instead of women, and confidence compared all starting answers with the few end answers.
- **Decision:** figures count accepted participants only, one per woman; the confidence change is
  computed on the women who answered both questionnaires.
- **Approval:** correction within the owner's request.

## 2026-12-25 · The Minecraft world and the website scenes are two different things

- **Context:** the site said the Minecraft world was a street with a passport office, a workplace and a
  shop where the four scenes of "A day in HERworld" were played again. The owner confirmed it has no
  shop and no workplace: it is a centre with an administrative office, an interview preparation centre
  and career advising.
- **Decision:** the Minecraft page, the topic summary and the card on a learner's Home name these three
  places only, and the Minecraft activity no longer shows the scenes' dialogue (`Activity.script` is
  empty). The four website scenes are unchanged. What women will do in each place is not described
  until the team decides it.
- **Alternatives:** keep the dialogue on the Minecraft page (it would announce a shop and a printer that
  do not exist there); remove the `script` field (a migration, and the team may want it later).
- **Consequences:** the web address `minecraft-street` keeps its first name, so that `seed_content`
  updates the page instead of adding a second one. New Armenian and Russian text needs native review.
- **Approval:** owner, 25 Dec 2026.

## 2026-12-25 · Clearer home page message, topics grouped into learning pathways

- **Context:** a teammate suggested a headline that says what visitors gain, a short introduction, two
  buttons, and five categories for the learning content.
- **Decision:** the home page opens with "Build your skills. Discover new opportunities. Shape your
  future.", an introduction naming who HERworld is for, and the buttons "Explore learning pathways"
  (`/learn/`) and "Discover HERworld" (`/about/`); joining stays as a line below. The "Any phone is
  enough" box is removed. Each topic has a category (`Track.category`); the home page and the Learn
  page group topics by category. No page is added.
- **Empty categories are hidden:** Entrepreneurship and Personal development have no topic yet. Each
  appears by itself when its first topic is published.
- **Alternatives:** showing all five with "coming soon" (rejected: an empty category disappoints);
  a separate category model editable in the admin (not needed for five fixed names).
- **Consequences:** one added column, existing topics are placed by the migration, certificate rules
  unchanged. The Learn page now says correctly that quizzes and scenes open without an account.
  The learner's Home uses the same categories instead of Learn and Practise.
- **Approval:** the owner edited and approved the example on 25 Dec 2026, then agreed the same day to
  the same categories on the learner's Home.

## 2026-12-25 · White page base and the team's new logo

- **Context:** the owner's teammates found the faintly pink "petal" page base (#F7F0F2) and the
  light pink panels too pink as a whole-page colour. The team also supplied the final logo file,
  "Full logo transparent.png" (same design as `LOGO.png`, with a shaded 3D globe).
- **Decision:** the page base and every former light-pink panel are pure white (#FFFFFF). The
  lightest pink survives only as `--tint`, for hover and selected states; the wine and raspberry
  bands and the blush strip stay. White bands on the white page lose their wine lines (same
  colour, so no boundary under the owner's rule); white panels keep theirs. The new logo replaces
  the old exports everywhere: header, footer, certificate page and PDF, sharing image, favicon,
  Apple touch icon (now on white, since iOS shows transparent icons on black).
- **Alternatives:** keep the petal base with fewer pink panels; an off-white base. The owner asked
  for pure #FFFFFF.
- **Approval:** required (branding). The owner saw a simulation of the home, learner Home, lesson,
  Help and topic pages first and validated it on 25 Dec 2026.

## 2026-12-25 · No mention of the mentorship programme or its organisers on the website

- **Context:** the team was told that the programme's and organisers' names and brands cannot be used
  in a public version of the project.
- **Decision:** the label above the home page title and the line at the bottom of the footer are
  removed, not replaced. About now says "HERworld was created by a team of five, working with partners
  in Armenia." The stage name of the programme is treated as one of its brands and removed too.
- **Alternatives:** a neutral label and footer line; not added, because they would say nothing new.
- **Consequences:** no database change. A test (`BrandMentionTests`) scans templates, code and
  translations and fails if a name comes back. It cannot see text typed in the admin.
- **Approval:** requested by the owner on 25 Dec 2026, who also chose to remove the names from the
  README, docs, repository description and old pull requests. Git history is not rewritten.

## 2026-12-21 · Fewer pages for learners (13 instead of 19), no redirects

- **Context:** the owner found the site had too many pages for women with little web experience.
  A crawl of every link showed nothing was deep (3 clicks at most) but much was repeated: the Learn
  page showed the same topic cards as the learner's Home, the Quiz page listed quizzes already inside
  each topic, and four pages meant "talk to us" (Connect, Feedback, Help near you, mentor).
  Proposal (Claude Doc "HERworld: fewer pages, simpler navigation") approved on 21 Dec 2026.
- **Decision:**
  - Learner menu: Home, Help, About (+ account menu). Visitor menu: Welcome, Learn, Help, About.
    "Guides & help" is renamed "Help". Topic and lesson pages mark Home for learners.
  - `/learn/` stays for visitors; learners who open it go to Home (like `/`).
  - Quiz page (`/quizzes/`) removed; quizzes stay in their topic and in Home's progress list.
  - Home (My path) loses the "Your 5 steps" explainer and the "Step 1/2/3" labels.
  - Help (`/guides/`): paperwork, help near you and jobs as three sections of one page with jump
    buttons, instead of three tabbed pages (`/community/`, `/vacancies/` removed). Still members only
    (owner confirmed on 21 Dec 2026 that visitors do not see Help near you).
  - Contact us (`/contact/`): message form + the three Instagram messages (replaces `/feedback/` and
    `/connect/`). Team becomes the last section of About (`/team/` page removed; the staff area
    `/team/dashboard/` without a language prefix is unchanged).
  - **No redirects** (owner's decision): removed addresses answer "Page not found". Acceptable
    because the site is not live yet. A test crawls the site as visitor and as learner and fails if any
    page links to a missing page.
- **Revisits:** "Decision 3" menus (18 Dec 2026) and the Help tabs; the Welcome item is kept.
- **Consequences:** no database change. Strings for removed pages dropped from the .po files;
  new strings (Help, Contact us, ...) drafted by AI in HY and RU, to review with the rest.
- **Approval:** owner approved the proposal on 21 Dec 2026 (decision card), chose no redirects and
  members-only Help near you in the same conversation.

---

## 2026-12-21 · Certificate typography: "Engraved" style

- **Decision:** the certificate PDF and its web preview use Tinos throughout (Noto Serif Armenian for
  Armenian): spaced uppercase title, large italic wine name over a thin raspberry line, italic body.
- **Context:** the project owner found the Noto Sans certificate plain. Three English examples in the
  Studio colours were shown (A Classic, B Engraved, C Studio).
- **Alternatives:** A (bold Tinos title, raspberry italic name, Commissioner body); C (Commissioner
  spaced title, bold Tinos name).
- **Reason:** B reads most like a formal certificate and stays with the site's heading font.
- **Consequences:** one font per script in the PDF (WeasyPrint fallback stack kept). On the web a small
  "HW Armenian Upright" face keeps Armenian names upright inside the italic name.
- **Approval:** required (branding) and obtained: the project owner chose B on 21 Dec 2026.

---

## 2026-12-21 · Several goals per person, stored as comma-joined text

- **Context:** the owner asked that "What would you like help with?" accept several answers.
- **Decision:** `User.goal` (one choice) becomes `User.goals`, a text column holding the chosen
  values joined by commas (`citizenship,work`). The migration copies each existing goal, and can be
  reversed (keeps the first goal).
- **Alternatives:** a JSON list (cannot be filtered on SQLite, used in development); a separate goal
  table with a many-to-many link (more tables and joins for three fixed choices).
- **Consequences:** the admin filters with `goals__contains`, which is safe because no goal value is
  part of another; keep it that way when adding a goal. Code reads goals only through `goal_list`.
- **Approval:** requested by the owner (20 Dec 2026); storage choice is reversible.

---

## 2026-12-21 · Mentor request through a form on the site, team replies by email

- **Decision:** the mentor request is a form on the site (specialist + optional message), stored as a
  MentorRequest; the team sees it in the admin (with a "Reply by email" link) and replies by email.
  It replaces the prepared Instagram message of the entry below. Still unlocked only after the 3
  activities with an accepted account.
- **Context:** the owner answered the open question on PR 19: unlock only after all 3 activities, and
  have the mentor request through a form on the site.
- **Alternatives:** Instagram message (lead's spec, built first); both.
- **Reason:** keeps the request inside the site, works without Instagram, and the team keeps one list.
- **Consequences:** the message text is now stored (it was already allowed by the model and listed on
  the privacy page). The form warns against sensitive details. No email is sent to the team yet, so
  someone must check the admin. The public Connect page keeps its Instagram messages.
- **Approval:** required (personal data) and obtained from the owner on 21 Dec 2026.

---

## 2026-12-21 · Certificate, mentor request and Connect page follow the project lead's spec

- **Context:** the lead's feature document (19 Dec 2026) unlocks the certificate and the mentor request
  only for approved accounts that finished the 3 activities, replaces the mentor form with an
  Instagram message to one of three specialists, and adds a Community page of pre-written messages.
- **Decision:**
  - Certificate: same unlock rule as before (accepted and 3 of 3), now with the lead's text. The
    date printed is the day the last activity was finished, so reprints keep the original date.
  - Mentor request: she chooses an HR specialist, a social worker or a teacher. The site keeps a
    short record (who, which specialist, when, contact "Instagram message"; no message text) so the
    team can count requests (owner's decision 5, 20 Dec), then prepares an editable message with
    "Copy message" and "Open Instagram". The page is now locked until the 3 activities are done (it
    was open to every accepted participant), as the lead's spec asks.
  - Connect page (`/connect/`, public): three editable messages (join a group, become a mentor,
    offer a course or vacancy), the privacy warning and the non-Instagram route (Feedback). Linked
    from the footer and from the simulation's Minecraft block. The members-only "Help near you" page
    (`/community/`) is unchanged; where Connect sits in the menu is part of step 6. (Superseded the
    same day: Connect is now part of the Contact us page, see "Fewer pages for learners".)
  - One shared component (`templates/includes/copy_message.html`, `static/js/copy-message.js`)
    serves all these messages. The site never sends anything to Instagram.
- **Alternatives:** keep the stored mentor form with six topics (no Instagram); store nothing
  (lead's version, but the team could not count requests for the pilot report).
- **Consequences:** the old six topics stay in the database for earlier requests; the form offers
  only the three specialists. Mentors learn about requests through Instagram and the admin list.
  The certificate PDF had garbled Armenian bold text and digits (one font family for three scripts);
  it now uses one family per script and renders correctly in HY, RU and EN.
- **Approval:** owner, 20 Dec (decision 5) and 21 Dec (go for step 4). The stricter mentor unlock
  follows the lead's spec and is flagged to the owner in the step 4 report.

---

## 2026-12-20 · The simulation follows the project lead's four scenes and rules

- **Context:** the lead's feature document (19 Dec 2026) defines "A day in HERworld": four scenes in
  three places (ticket machine and window 3 at the passport office, a printer at work, a shop) and
  which replies go on (`sceneAdvance`: only A at the ticket machine, every reply elsewhere).
- **Decision:** one scene per screen with its picture, the character's line in Armenian (with the
  translation for RU/EN readers) and buttons A to D. The reply appears right under the chosen button.
  A reply marked "best answer" locks the options and shows "Next scene" plus "Try another reply";
  any other reply keeps every option open. Scenes cannot be skipped. The result is saved once, at the
  end, for accepted participants; visitors and applicants practise without saving. The start page also
  explains how to join a Minecraft Education session (no join code on the website, as the lead asks).
  Each scene can have a picture uploaded in the admin (`Question.image`, `image_alt`); until the
  designer's pictures exist, the description is shown in words. `seed_content` now updates questions
  and choices in place, so a rerun keeps uploaded pictures.
- **Alternatives:** keep the older flow (every reply moves on, extra coaching notes in replies);
  ship static pictures in the code instead of admin uploads (needs a developer for every change).
- **Consequences:** the old shared `question.html` page and `_question_flow` view are removed (quizzes
  and scenes each have their own page). Russian scene text was drafted by AI and needs review.
- **Approval:** owner, 20 Dec (the lead's versions of the three counted activities; go for step 3).

---

## 2026-12-20 · Quizzes follow the project lead's rules and are open to visitors for practice

- **Context:** the project lead's feature document (19 Dec 2026) defines two quizzes (citizenship
  test, job interview) and their rules, and says visitors may try them without anything being saved.
- **Decision:** a quiz shows one question at a time with answers A to C as radio buttons and a
  "Check answer" button. After a wrong answer the question stays open; she moves on only after the
  right answer, with unlimited tries, so finishing means all answers were found. The explanation
  (`Question.explanation`) is shown after either outcome. The page never contains which answer is right
  before she checks, and her place in the quiz is kept in the session so the address bar cannot skip a
  question. Her first try per question is still saved as the score, for the team's monitoring. Topic
  pages, quizzes and scenes are now open to visitors in practice mode; lessons, guides, help near you,
  jobs and Minecraft stay members only. Only accepted participants have results saved, and a retake
  never removes a completion. The two introductory lessons no longer count for the certificate: the three
  counted activities are the two quizzes and the simulation, as in the lead's dashboard.
- **Alternatives:** keep the older flow (any answer moves on, score shown as n / 3); keep quizzes
  members only.
- **Consequences:** the certificate now means "all three activities finished". A score threshold is no
  longer needed (the open question about a 60 percent pass mark is closed). Activities have optional
  `notice`, `source_label` and `source_url` fields for the lead's "this is practice, not the official
  test" message and the source link.
- **Approval:** owner, 20 Dec (guest practice; the lead's versions of the three counted activities).

---

## 2026-12-20 · Signing up is an application to the pilot; the team accepts or waitlists it

- **Context:** the project lead's feature document (19 Dec 2026) asks for team approval before
  progress is saved. It proposed a private login key and an Instagram approval code.
- **Decision:** keep email sign-up with the 6-digit code (owner, 19 Dec). After the email is confirmed
  the account is a pilot application (`User.application_status`: pending, accepted, waitlisted). The
  team decides in the admin (Pilot applications) and the site emails her the result in her language.
  Only accepted participants (and team accounts) have progress saved and can get a certificate, a
  mentor or a Minecraft place; everyone else can practise. HERworld opens to every woman after the pilot.
- **Alternatives:** the lead's login key with Instagram approval code (no email collected, but lost
  keys and an Instagram dependency); login key with optional email.
- **Consequences:** the status changes only through the admin actions, so every decision is dated,
  attributed and emailed. A failed email keeps the decision and warns the team, who can rerun the action.
  Accounts that existed before the change were marked accepted by the migration. An SMTP account is
  still required before launch. The goal choices are now the lead's three (citizenship test, job
  interviews, everyday conversations); older values stay in the database as they were.
- **Approval:** owner, 19 Dec (email kept) and 20 Dec (accept or waitlist flow, agreed with the project lead).

---

## 2026-12-20 · Two design skills for Claude Code are kept in the repository

- **Context:** before the next redesign steps the owner wanted design skills available to every
  Claude Code session on the project. The skills in `.claude/skills/` of the repository travel with
  the code, so every session and any future developer using Claude Code gets the same ones.
- **Decision:** add `ui-ux-pro-max` and `design-system` from
  [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill)
  (MIT, commit `8509e35`), copied unchanged with their scripts, data, references and licence.
  `docs/DESIGN.md` (Studio) takes precedence over their generic palettes and fonts; the rule is
  written in `.claude/skills/README.md` and `docs/DESIGN.md`.
- **Alternatives:** the same repository's other five skills were left out: `ui-styling` targets
  Tailwind and shadcn/React, `design` generates logos through paid AI services with API keys, and
  `brand`, `banner-design` and `slides` are for marketing material, not the website.
- **Checks:** the scripts use only the Python and Node standard libraries, have no install step and
  make no network requests (search ran with networking disabled). Some generated preview and slide
  HTML links Google Fonts. The folder is not a Django app and is not picked up by
  `python manage.py test`; 5 of the upstream test modules need files that live elsewhere in the
  upstream repository and cannot run here, which does not affect the skills.
- **Consequences:** about 4.3 MB of text files in the repository (also copied into the Docker image
  by `COPY . .`; harmless, could be excluded with a `.dockerignore` later). Updating means copying
  a newer upstream version over the two folders.
- **Approval:** approved by the owner on 20 Dec 2026.

## 2026-12-18 · Email-only sign-up confirmed by a 6-digit code; no approval by the team

- **Context:** the owner does not want every participant to wait for an admin to approve her account,
  and wants sign-up by email only (no phone), with HERworld emailing a code to confirm the account.
- **Decision:** sign-up asks for an email (phone removed from sign-up and login). A 6-digit code is
  emailed; the account cannot log in until it is entered. Confirming the email replaces approval
  everywhere (mentor requests, certificates, dashboard counts). Invite codes only set the cohort.
- **Alternatives:** a confirmation link instead of / in addition to the code (owner chose code only;
  a code also works when the email is opened on another device); letting people learn before
  confirming (owner chose to lock the members area until the code is entered).
- **Reason:** removes manual work for the team; one simple rule for participants; keeps fake
  sign-ups out.
- **Consequences:** `is_approved`/`approved_at` removed (migration `accounts.0002`, which marks all
  existing accounts as confirmed first). The `phone` column is kept so no data is lost; it can be
  dropped once confirmed empty. Real emails need an SMTP account (Brevo recommended) before launch.
  No new dependency.
- **Approval:** requested and given by the owner (Mame), 18 Dec 2026.

---

## 2026-12-18 · Learning, guides and help are for members only; two menus

- **Context:** the owner asked that visitors see only a welcome site with a 3-item menu, and that
  lessons, quizzes and everything else open only after sign-up, with a learner menu of Home, Learn,
  Quiz and About. Asked separately (decision card), she chose to make paperwork guides, help near you
  and jobs members-only too.
- **Decision:** `accounts.decorators.members_only` sends visitors to the sign-up page with `?next=`;
  after joining or logging in they return to the page they wanted (same-host check). Applied to topic
  pages, lessons, quizzes, scenarios, guides, help near you and jobs. Public: home, About, team,
  the topic overview (`/learn/`, titles only), privacy, feedback, certificate check, account pages.
  Visitor menu: Learn, Guides & help, About. Learner menu: Home (`/my-path/`), Learn, Quiz (new page
  `/quizzes/`), Guides & help, About, plus an account menu (My account, My certificate, Log out).
  Guides & help is kept in the learner menu as a fifth item, because otherwise learners could not reach
  those pages; it holds three tabs: Paperwork, Help near you, Jobs.
- **Alternatives:** guides and help public (rejected by the owner); guest mode for lessons (the old
  behaviour, rejected).
- **Consequences:** the sitemap now lists only public pages, so search engines no longer index lessons
  or guides. Guest quiz mode is gone.
- **Approval:** required and obtained (owner, 18 Dec 2026).

## 2026-12-18 · Visual identity v3: "Studio" (replaces the v2 look)

- **Context:** the owner found v2 too pale, generic and "AI-looking", with cheap, childish fonts, and
  asked for a richer, more distinctive and professional identity, a simpler menu and a structured
  learning flow, worked on one step at a time. A first v3 proposal ("Night and linen": aubergine,
  saffron, Piazzolla + Golos Text) was rejected: it did not follow the visual identity and had too
  little pink. The owner asked for Times New Roman or a similar font.
- **Alternatives:** "Night and linen" (rejected) · B "Studio": colour blocks in wine, raspberry and
  blush, serif headings, sans text · C "Atelier": light ivory editorial page, wine and pink sections.
- **Decision:** B "Studio". Petal background (#F7F0F2), wine (#750A38), raspberry (#B83B68) and blush
  (#F3C4D8) from the logo as real colour fields; square corners and rules instead of rounded cards;
  no decorative icons; pixel art kept for the practice world. Headings in Tinos (free font drawn like
  Times New Roman; the real Times New Roman cannot be served on a website and is missing on Android),
  text in Commissioner, Armenian in Noto Serif / Sans Armenian. No em dashes in interface text,
  content or documentation. Details in `docs/DESIGN.md`.
- **Consequences:** fonts swapped (Lora, Manrope and Noto Serif Armenian 600 removed; Tinos,
  Commissioner, Noto Serif Armenian 400/700 added; about 330 KB of font files in total, loaded per
  script). No new dependency, no database change. Pages are restyled step by step (foundations and
  header first, then home, learning, guides and the remaining pages), each reviewed by the owner.
- **Approval:** direction B chosen by the owner (Mame), 18 Dec 2026, on mockups in the project files
  (`design/v3-alternatives/`).

## 2026-12-18 · Visual identity v2 (superseded by "Studio" above)

- **Context:** the first site looked generic and did not use the official logo. A first proposal copied
  the Instagram slides (pink and wine blocks, Futura-like type). The owner approved the direction with
  changes: less pink, and an identity of its own that shares some colours with Instagram without
  looking made by the same person; better home layout; a learner page inspired by the prototype's
  lesson screen.
- **Alternatives:** keep the Instagram style · fully new palette unrelated to the logo · shared
  wine/rose plus a neutral base and a new accent.
- **Decision:** paper background and white surfaces, wine (#750A38) for actions, rose only for small
  accents, apricot as the site's own accent, ink for text and dark bands; Lora + Manrope (Noto Serif /
  Sans Armenian for Armenian); original pixel-art icons and learner character instead of emoji.
  Details in `docs/DESIGN.md`.
- **Consequences:** three new self-hosted font families (~70 KB per language, loaded per script). No new
  dependencies. ~20 new interface strings need native review.
- **Approval:** direction approved with changes by the owner (Mame), 18 Dec 2026; final look pending
  the owner's review of the PR.

## 2026-12-18 · The public certificate check page shows the first name only

- **Context:** anyone with a certificate code can open `/certificate/check/<code>/`. It showed the
  holder's full name. Participants are refugee and migrant women; publishing full names online should
  be deliberate.
- **Alternatives:** full name · first name and initial · no name at all ("valid" only).
- **Decision:** first name only (`Certificate.public_name`). The downloadable PDF keeps the full name.
  The privacy notice now says the full name is collected for the certificate and what the public page shows.
- **Approval:** requested and given by the project owner (Mame), 18 Dec 2026.

## 2026-12-18 · Login lockout per account and address, real visitor address behind the proxy

- **Context:** django-axes locked by IP address only, using `REMOTE_ADDR`. Behind Render's proxy every
  visitor shares the proxy's address, so six wrong passwords from anyone would lock everyone out for an
  hour; at a partner centre one person could lock out the whole group.
- **Alternatives:** lock by account only (lets one person lock someone else out from anywhere);
  lock by IP only (above); account + IP combination.
- **Decision:** `AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]`, with
  `accounts.security.client_ip` reading the address appended by the trusted proxy
  (`TRUSTED_PROXY_COUNT`, 1 on Render) and `accounts.security.login_identifier` normalising phone
  numbers and emails so all spellings count against one account.
- **Consequences:** a guesser rotating addresses gets 6 tries per address; strong passwords and the
  password validators remain the main protection. If Cloudflare proxying is enabled,
  `TRUSTED_PROXY_COUNT` must become 2.
- **Approval:** security fix within the approved scope (18 Dec 2026).

## 2026-12-18 · Only superusers change access rights

- **Context:** the Facilitators group has "change user" permission. Django's stock user admin then
  lets the holder edit `is_superuser`, groups and permissions, including on their own account, and
  reset any account's password. Reproduced: a facilitator could make themselves superuser.
- **Decision:** in `accounts/admin.py`, non-superusers see access fields read-only, may only give
  the roles learner or mentor, and cannot edit, delete or reset the password of superusers, staff
  or facilitator/admin accounts (other than viewing them, and editing their own basic details).
- **Approval:** security fix within the approved scope (18 Dec 2026).

## 2026-12-18 · The team area (admin and dashboard) is always in English

- **Context:** the admin followed the language chosen on the public site. Django and Unfold are fully
  translated into Armenian and Russian, HERworld's own admin labels only partly, so pages mixed two
  languages. Reported by the project owner.
- **Alternatives:** translate the ~236 team-area strings into Armenian and Russian (needs native
  review, and must be kept up to date with every new field); English only.
- **Decision:** English only for `/admin/` and `/team/` (`core/middleware.py`); Unfold's language
  menu is hidden. Content is still edited in HY / RU / EN tabs.
- **Consequences:** reversible: delete the middleware and re-enable `UNFOLD["SHOW_LANGUAGES"]` once
  the team area is fully translated.
- **Approval:** fix of a reported problem; the translation alternative remains open to the owner.

## 2026-12-18 · Error pages are shown when pages load through HTMX

- **Context:** `hx-boost` loads links and forms with HTMX, which ignores 4xx/5xx answers by default.
  The lockout page (429) never appeared; the person kept seeing "wrong password".
- **Decision:** an `htmx-config` meta tag in `templates/base.html` swaps every response except 204.
  All views return full pages, so this is safe.

## 2026-12-18 · Pilot export averages use 1–5 scale questions only

- **Context:** the CSV export averaged yes/no answers (0/1) together with 1–5 confidence scales,
  so baseline and endline means were wrong (all 4s + one "no" gave 3.33). The dashboard was correct.
- **Decision:** `export_csv` filters on scale questions, like the dashboard.

## 2026-12-15 · Initial stack

Django, server-rendered templates with HTMX, Armenian default with Russian and English
(django-modeltranslation for content), Django admin with Unfold, PostgreSQL in production,
Render hosting, django-axes, WeasyPrint certificates. Recorded in the project's technical plan.
