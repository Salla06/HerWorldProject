# HERworld team area: How to?

A simple guide for the HERworld team. It explains where everything is in the team area of the website and how to do the everyday tasks. You do not need any technical knowledge to use it.

*Version of 20 December 2026. It describes the website as it is in the code today. If a screen looks different, the website has changed since: tell the developer so this guide can be updated.*

---

## 1. The two team pages

The team works in two places. Both are in English only, whatever language you choose on the public site.

| Page | Address | What it is for |
|---|---|---|
| **Pilot dashboard** | `/team/dashboard/` | The numbers of the pilot at a glance: applications waiting, participants, progress, surveys, referrals. Read only. |
| **Admin** | `/admin/` | Where you do things: accept applications, help a participant, edit lessons and guides, read survey answers, follow mentor requests. |

On the live site, add these addresses after the website name, for example `https://<website name>/admin/`. You can jump from one to the other: the dashboard has an **Open admin** button, and the admin has **Pilot dashboard** at the top of the menu.

## 2. Signing in

1. Go to `/admin/`.
2. In **Username**, type your **email address** (or your username if you were given one).
3. Type your password and click **Log in**.

![The sign-in page of the admin](images/sign-in.jpg)

**Good to know**

- You need a **team account**. A normal participant account cannot open the admin, even with the right password. See section 4 to create team accounts.
- After **6 wrong passwords** in a row, the account is blocked for **1 hour**. Wait, or ask a superuser (see section 4).
- Forgot your password? Use **Forgot your password?** on the public login page of the site, it sends a reset link by email.
- On a shared computer, always log out (your name at the bottom of the menu, then **Log out**).

## 3. Finding your way in the admin

The menu on the left is organised in two groups. If you do not see it, click the small square icon at the top left (next to the page title) to open it.

![The admin home page, with the menu on the left](images/admin-home.jpg)

**Pilot** (the people in the programme)

| Menu item | What you find there |
|---|---|
| Pilot dashboard | The numbers of the pilot (opens the dashboard page). |
| Pilot applications | Women who signed up and confirmed their email. You **accept** them or put them on the **waiting list**. |
| Participants | Every account: participants, mentors and team. Use it to help someone (email not confirmed, password). |
| Invite codes | Codes that place a woman in a group (cohort) when she signs up. |
| Referrals | When the team sends a participant to an employer, a course, an NGO, legal help. You record the outcome. |
| Mentor requests | Requests from participants who want a mentor. You assign a mentor and follow up. |
| Learning progress | Each participant's results: best score, number of attempts, quiz passed or not. |
| Survey answers | What participants answered in the surveys. You can export them. |

**Content** (what participants see on the site)

| Menu item | What you find there |
|---|---|
| Tracks | The big learning topics, for example "Life in Armenia: the basics". |
| Activities | The lessons, quizzes, everyday scenarios and Minecraft sessions inside each track. |
| Minecraft sessions | Dates and places of Minecraft sessions, who registered, who came. |
| Levels | Introductory, Advanced...: the pass mark, and if the topics open without an account. |
| Help organisations | The organisations shown on the Help page, with their logo. |
| Paperwork guides | Step by step guides (documents, work, health, school...). |
| Surveys | The questionnaires (start of programme, end of programme, satisfaction, follow up). |

**All applications** (bottom of the menu) shows everything else, including:

- **HERworld**: Community resources (the "Help near you" list), Vacancies (jobs), Team members (About page) and Feedback messages.
- **Certificates**: every certificate issued.
- **Groups**: the permission groups (section 4).
- **Axes**: the record of login attempts and blocked accounts.

**Useful everywhere**

- The **search box** at the top of each list finds a person or a page by name.
- **Filters** (top right of each list) narrow the list, for example only "Waitlisted".
- Click a line to open it. Click **Save** at the bottom right to keep your changes.

## 4. Who can do what

There are three kinds of team accounts.

| Kind | Who | What they can do |
|---|---|---|
| **Superuser** | 1 or 2 people who manage the site | Everything, including creating team accounts and deleting accounts. |
| **Facilitators** group | Team members who work with participants | Pilot applications, participants (except team accounts), invite codes, mentor requests, referrals, Minecraft sessions, feedback. They can **read** survey answers, quiz results and certificates, but not change them. |
| **Content editors** group | Team members who write content | Tracks, activities, quiz questions, paperwork guides, community resources, vacancies, team members, surveys. |

A person can be in both groups.

**Safety rules built in.** A facilitator cannot give herself or anyone else more rights, cannot edit or delete a team account, and can only give the roles "Learner" or "Mentor". Only a superuser can change who has access to the admin.

### Create a team account (superuser only)

1. **Participants**, then the **+** button (top right).
2. Fill in the name, the email, the role (**Facilitator** for team members) and a password twice. Click **Save**. The email is treated as confirmed: no code is needed.
3. On the page that opens, open **Access to this admin** and tick **Staff status**.
4. In **Groups**, add **Facilitators** and/or **Content editors**.
5. Click **Save**. Give the person their email and password in person, and ask them to change the password.

Do **not** tick **Superuser status** unless the person really needs full control.

The very first superuser account is created by the developer on the server (it cannot be done in the admin).

## 5. Pilot applications: accept or waitlist

This is the main daily task. Every woman who signs up and confirms her email with the 6-digit code and answers the registration questionnaire appears here, waiting for a decision. Until she is accepted, she can look around and practise, but nothing is saved and she cannot get a certificate, a mentor or the other questionnaires.

![Pilot applications, with two people selected and the Accept action chosen](images/pilot-applications.jpg)

1. Open **Pilot applications**. The list shows first the people **waiting for a decision**, oldest first.
2. Tick the box in front of one or more names.
3. In the bar at the bottom, choose:
    - **Accept into the pilot and email her**, or
    - **Put on the waiting list and email her**.
4. Click **Run**.

She receives an email in the language she chose (Armenian, Russian or English). The list then records the date and who decided.

**Good to know**

- To see the people already decided, use **Filters**, then **decision**: Accepted, Waitlisted or All.
- You can change your mind: select a waitlisted person and run **Accept**. She gets a new email.
- Nothing here can be edited by hand, so the email always matches the decision.
- If a yellow message says that some emails **could not be sent**, the decision is saved anyway. Check with the developer that email is working, then run the same action again on these people to resend.
- Women who have **not finished the questionnaire** are not in this list yet. The dashboard shows how many.
- Women who have **not yet entered their code** are not in this list. They appear on the dashboard under "Email not confirmed yet".

## 6. Helping a participant

Open **Participants** and search her name or email.

![The Participants list](images/participants.jpg)

**"The code never arrived."** First ask her to check spam and to click **Send me a new code** on the site. If it still fails and you have checked in person that the email address is really hers: tick her name in the list, choose **Mark email as confirmed**, click **Run**. She then appears in Pilot applications.

**"I forgot my password."** She can reset it herself with **Forgot your password?** on the login page. If that fails, open her account, click the **Reset password** link under Password, set a temporary password and give it to her in person.

**Change her name, language or goals.** Open her account, change the field under **Person**, click **Save**.

**Make someone a mentor.** Open the account, set **Role** to **Mentor**, Save. Only mentors can be assigned to mentor requests.

**Delete an account.** She can delete her own account from **My account** on the site. A superuser can also delete it from the admin. Deleting is final.

The application status cannot be changed from this page: always use **Pilot applications** (section 5) so she receives the email.

## 7. Invite codes

An invite code is optional. When a woman types it at sign-up, she is placed in the matching **cohort** (for example "Pilot 1"), which lets you filter and compare groups.

To create one: **Invite codes**, **+**, choose the cohort name, the number of uses and an end date if needed, then Save. The code is created for you. Share it only with the women of that group.

## 8. Mentor requests and referrals

![Mentor requests](images/mentor-requests.jpg)

**Mentor requests**

A participant who has done **half of one course in each of the four areas** (for example 2 of its 4 steps) fills in a short form on the site: she chooses an **HR specialist**, a **social worker** or a **teacher** and can add a message. The request appears here. You reply to her **by email**.

1. New requests have the status **New** (the dashboard shows how many). The site does not email the team, so check this list regularly.
2. Open the request and read the specialist she chose and her message. Click the address next to **Reply by email** to write to her from your mailbox.
3. Choose a **Mentor**.
4. Set the status to **Mentor assigned**, then later **Completed** or **Closed**. While it is **New** she can still change her request; after that it is fixed.
5. Under the request, add each **session** (date, duration, what was worked on).
6. Use **Team notes** for anything the team needs to know. She never sees these notes.

You can also change the status directly in the list and click Save.

**Referrals.** Each time the team sends a participant somewhere (employer, course, NGO, legal help, business support), add a referral: **Referrals**, **+**, choose her, the type, the organisation and the date. When you hear back, update the **Outcome** (Got an interview, Got the job, Enrolled, Not selected...). These outcomes feed the pilot results, so keep them up to date.

## 9. Minecraft sessions

1. **Minecraft sessions**, **+**: choose the Minecraft activity, date and time, place, number of places, instructions to join (shown only to women who registered) and the facilitator.
2. Participants register themselves on the site. You see them under **Registered**.
3. **After the session**, move the women who came to **Attended** and Save. This marks the activity as done for them.

## 10. Editing content: tracks, activities and quizzes

![Editing an activity. The HY / RU / EN buttons switch language.](images/edit-activity.jpg)

**Languages.** Every text field has three buttons **HY**, **RU** and **EN**. Click one to write that language. Fill in all three: a participant reading in Russian sees the Russian text. Armenian is the main language of the site.

**Levels and locked topics.** Each track has a **Level**. Introductory tracks open for everybody, even without an account. Advanced tracks need an account. To open a track only after a quiz, choose this quiz in **Quiz to pass first**. The participant must reach the pass mark of the quiz's level (Advanced: 90%), counting the questions she gets right on the first try. She can try again as often as she wants, and a topic that is open stays open. Change the pass mark in **Levels**.

**Learning area.** Each track belongs to one of the four areas: Practical Integration, Social Integration, Economic Integration or Personal Empowerment. Choose it when you add a track. An area appears on the home page, the Learn page and each learner's Home by itself once it has a published track, and disappears if it has none.

**Import courses.** Courses prepared for HERworld come as one file ending in .json. In **Tracks**, click **Import courses**, choose the file and confirm. The courses are added as drafts and never count for a certificate by themselves. The file contains the quiz answers: keep it within the team.

**Preview a draft.** Click **Preview** next to a track or an activity. Only team accounts can open it, and your answers are not saved. When the text is right, tick **published** in the list of tracks and Save. To correct a text, edit it in the admin. If you import a new version of the file instead, tick **Replace the drafts**: the changes made in the admin to these drafts are then lost. A published course is never replaced.

**Tracks** are the topics. **Activities** are inside a track, shown in the **Order** you give (1, 2, 3...). An activity can be:

- a **Lesson** (text to read, optional audio file or video link),
- a **Quiz**,
- an **Everyday scenario** (a dialogue with characters),
- a **Minecraft session**.

**To add a quiz question:** open the activity, scroll to **Questions**, add the question, click **Save and continue editing**, then click the small link next to the question to add its **answers**. Tick **best answer** for the right one, and write a short **feedback** shown after she chooses.

**Quiz explanations.** Each quiz question has an **explanation**, shown after every answer, right or wrong. A quiz can also have a **notice** (for example "This is practice, not the official test") and a **source** (the name and web address of where the facts come from).

**Scenes (everyday scenario).** Each scene is a question with a **scene title** (for example "Window 3"), a **scene picture** and a **picture description**. Until a picture is uploaded, the site shows the description in words. Tick **best answer** on every reply that lets her go on to the next scene; a reply without the tick shows its feedback and keeps all the options open (in the ticket machine scene only "Passport replacement" is ticked).

**Published.** Untick **Published** to hide something from the site while you work on it. Tick it again when it is ready.

**Counts for the certificate.** Only activities with this box ticked, in tracks marked "required for the certificate", count towards the certificate. Change these only after discussing with the team: it changes what every participant must do.

**Web address.** It fills in by itself from the English title. Do not change it after publishing: links shared with participants would stop working.

**Writing tips.** Short sentences. One idea per paragraph. Leave an empty line between paragraphs. You can also use:

- `## ` at the start of a line for a subheading, `- ` for a list.
- `1. `, `2. `, `3. ` at the start of the lines for steps: they are drawn as a sequence.
- `> «Բարև ձեզ»։ • “Hello.”` for a sentence to say in Armenian: it is shown large, with the translation below.
- `[text](https://address)` for a link.
- `> ` at the start of each line for a framed example.
- `! Title` on one line, then lines starting with `> `, for an answer that stays hidden until she opens it.

## 11. Paperwork guides, Help near you and jobs

**Paperwork guides** (menu: Paperwork guides)

- Write the summary, what to bring (one item per line), cost and time, where to go, then the **steps** and the **sources** (official links) at the bottom.
- **Publish only after someone has checked every step against the official source.** Fill in **last checked on** and **checked by**. The team can preview a guide that is not published yet on the public site; participants cannot see it.
- Check published guides regularly: rules and fees change.

**Community resources** (All applications, HERworld): organisations shown in "Help near you", under the nine sections of the team's guide, with category, city, website, phone and logo (optional, use the official one).

**Vacancies** (All applications, HERworld): job offers with employer, city, languages needed, closing date and the link to apply. Untick Published when a job is closed.

**Team members** (All applications, HERworld): the people shown on the About page, with photo and order. In **short bio**, write one task per line: the page shows them as a list. Use a photo where the face is in the middle; the site cuts it to a square and makes it smaller. Publish someone only with their agreement.

## 12. Surveys and exporting data

**Surveys** (menu: Surveys) are the questionnaires. Each has a **type**: Baseline (start of programme), Endline (end), Satisfaction, Follow up after 3 or 6 months, Other.

- Questions can be **Scale 1 to 5**, **Yes / No** or **Free text**.
- Give the **same question code** in the baseline and the endline (for example `conf_interview`) so the dashboard can compare before and after.
- **Active** turns a survey on or off. **Open to learners** lists it for participants; untick it for the baseline (shown automatically at the start) or for a survey you send at a specific time.
- **The starting questionnaire is compulsory.** A woman cannot use the site with her account before answering it. Untick **Active** only if you want to stop asking it.
- Avoid changing questions once people have answered: the answers would no longer match.

**Reading answers** (menu: Survey answers). Click a line to see every answer of that person. Answers cannot be edited.

![Survey answers](images/survey-answers.jpg)

**Exporting answers to Excel.** In Survey answers, tick the responses you want (or the box at the top to tick all), choose **Export answers of selected responses (anonymous CSV)**, click **Run**. A file downloads; it opens in Excel. It has no names, emails or phone numbers: each woman is a code (participant id).

**Exporting the pilot summary.** On the **Pilot dashboard**, click **Export anonymous CSV**: one line per participant with her progress, certificate, referrals and survey averages, also without names.

**Careful:** free text answers may contain personal details a woman typed herself. Keep these files inside the team, do not post them online, and delete them when the report is done.

## 13. Certificates

- A participant gets her certificate **herself**, on the site, once she is accepted and has finished **one course in each of the four learning areas**: its lessons and scenes done and its quiz passed. Minecraft sessions are not needed, and a topic with lessons only does not count. She types the full name to print on it.
- Keep at least one published course with a quiz or scenes in every area, otherwise nobody can finish that area. A course she has finished still counts if you unpublish it later.
- There is **one certificate** since 31 December 2026. Those given before (HERworld path and HERworld Academy) stay valid with their own text.
- The certificate has two empty lines, Project Lead and Mentor, **to sign by hand** after printing.
- Every certificate has a **verification code**. Anyone can check it on the site at the address `/certificate/check/`. The public check page shows **only her first name**.
- To cancel a certificate given by mistake: **All applications**, **Certificates**, open it, tick **revoked**, Save. It then shows as not valid.

## 14. The Pilot dashboard

![The Pilot dashboard](images/pilot-dashboard.jpg)

It shows the pilot targets (30 participants, 90% completion, at least 15 referrals, 75% satisfied) and where you are:

- participants accepted, applications waiting, waitlisted, emails not confirmed,
- **registration questionnaire**: the answers to each question, the main device, and who has access to a computer,
- **quiz results**: how many women finished and passed each quiz, average score and attempts,
- completion, certificates, referrals and their outcomes,
- confidence at the start versus the end (from the surveys),
- mentor requests and Minecraft attendance,
- how many people completed each activity.

Click **applications waiting** to go straight to the list to decide.

## 15. Privacy: the rules for the team

The women using HERworld may be in a fragile situation. Please:

1. Never share a participant's name, email or answers outside the team.
2. Never take screenshots of the admin to post in group chats or on social media.
3. Use the anonymous CSV exports for reports, never copy names into a report.
4. Do not write sensitive details (health, legal status, family) in notes unless the team really needs them.
5. Log out on shared computers.
6. If you think something leaked, tell the project lead the same day.

## 16. Quick answers

| Question | Answer |
|---|---|
| A woman signed up but is not in Pilot applications. | She has not entered her 6-digit code yet. See section 6. |
| A woman says the site always shows the questionnaire. | She must answer every question once. Then the site opens. |
| How do I lock a topic? | Tracks, open it, choose the Level and the **Quiz to pass first**. See section 10. |
| I accepted someone but she got no email. | The decision is saved. Check email is working, then run Accept again on her. |
| I cannot see a menu item a colleague sees. | Your account is not in the right group. Ask a superuser. |
| I am blocked after wrong passwords. | Wait 1 hour, or ask a superuser to clear it in Axes (Access attempts). |
| I changed a text but the site still shows the old one. | Check you edited the right language (HY / RU / EN) and clicked Save. Reload the page. |
| A lesson disappeared from the site. | Check that both the activity and its track are **Published**. |
| Where do I see feedback sent from the site? | All applications, HERworld, Feedback messages. The team's mailbox also gets a short email with a link for each new message. If she left an email address, write to her from the team's mailbox: the automatic reply only says that her message arrived. Tick **handled** once dealt with. Messages are deleted automatically after 12 months. |

## 17. What the admin cannot do

Some things are done by the developer on the server, not in the admin: creating the first superuser, loading the starting content, setting up the email service, backups, and deleting accounts with no login for 2 years (as promised in the privacy notice). Ask the developer for these.
