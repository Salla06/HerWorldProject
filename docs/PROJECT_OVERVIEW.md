# Project overview

## Purpose
HERworld is a free learning and support platform for displaced, refugee and migrant women in Armenia.
It is a group project by a team of five. The website is the central platform; a Minecraft Education
world built by the team is a separate, game-based learning tool: a centre with an administrative
office, an interview preparation centre and career advising (no shop, no workplace). The link between
the two is not decided yet and is out of scope for now.

## Audience
- **Learners:** women with different languages (Armenian, Russian, English), education levels and
  levels of digital confidence, often on a phone, sometimes a shared one.
- **Team:** facilitators (run the pilot, help participants, log referrals), content editors
  (lessons, guides, resources), mentors, and administrators.
- **Employers and partners:** can check a certificate with its code.

## Main use cases
1. Discover HERworld on the public pages, then create a free account to open lessons, quizzes, paperwork guides, local help and jobs.
2. Join with an email address, then type the 6-digit code HERworld emails her (an invite code from a
   facilitator, if she has one, places her in her cohort).
3. Follow the path (the "5 steps" are no longer shown as a block on Home since 21 Dec 2026, but the path is the same): set a goal → learn (short lessons, quizzes) → practise (everyday scenarios,
   Minecraft sessions) → meet a mentor → take the next step (referrals to employers and services).
4. Answer short baseline / endline / satisfaction questionnaires.
5. Earn a certificate (PDF with QR code), verifiable online.
6. Download or delete one's own data.
7. Team: help participants, manage content in three languages, match mentors, log referrals and
   their outcomes, follow pilot indicators on a dashboard and export anonymous data for reports.

## Components
| Part | Who | Where |
|---|---|---|
| Public site | everyone | `/hy/`, `/ru/`, `/en/` + page |
| Learner area | logged-in learners | `/<lang>/my-path/`, `/<lang>/account/`, `/<lang>/certificate/` |
| Team dashboard | staff | `/team/dashboard/`, `/team/export.csv` |
| Administration | staff, by permission group | `/admin/` (Django admin, Unfold theme) |

The public site and learner area share one Django project and database. The team edits everything
the public sees through the admin (no code needed); the dashboard reads the same data to measure the
pilot against its targets (30 participants, 90% completion, ≥15 referrals, 75% satisfaction).

See [ARCHITECTURE.md](ARCHITECTURE.md) for how it is built and [PROJECT_STATUS.md](PROJECT_STATUS.md)
for where it stands.
