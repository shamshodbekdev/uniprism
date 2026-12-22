# Database Schema

PostgreSQL 16, accessed through async SQLAlchemy 2 models in
[`backend/app/models`](../backend/app/models). Schema changes go through
[Alembic migrations](../backend/alembic/versions).

## Relationships

```mermaid
erDiagram
    users ||--o{ coin_transactions : telegram_id
    users ||--o{ direct_messages : sender_id
    users ||--o{ direct_messages : receiver_id
    users ||--o{ essay_audits : telegram_id
    users ||--o{ friendships : user_id
    users ||--o{ friendships : friend_id
    users ||--o{ leads : telegram_id
    users ||--o{ payment_requests : telegram_id
    universities ||--o{ portfolios : university_id
    promo_codes ||--o{ promo_redemptions : promo_id
    users ||--o{ promo_redemptions : telegram_id
    users ||--o{ quiz_attempts : telegram_id
    quiz_questions ||--o{ quiz_attempts : question_id
    users ||--o{ referrals : inviter_id
    users ||--o| referrals : invitee_id
    users ||--o{ speaking_sessions : telegram_id
    users ||--o{ user_ratings : rater_id
    users ||--o{ user_ratings : rated_id
```

Every foreign key uses `ON DELETE CASCADE`, so deleting a user also deletes the rows that belong to them.

## Integrity rules worth knowing

- **Friendships:** a unique index on the unordered pair (`LEAST`, `GREATEST` of the two IDs) means two users can have only one friendship row, whoever sent the request.
- **Referrals:** `invitee_id` is unique, so a user can be referred only once, and self-referrals are rejected by a check constraint.
- **Promo codes:** one redemption per user and code.
- **Ratings:** one rating per rater and rated user, from 1 to 5; rating again replaces the score.

## Tables

### `users`

Telegram accounts: profile, coin balance, plan, notification settings, ban state.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `telegram_id` | bigint | no | PK |
| `username` | varchar(64) | yes |  |
| `full_name` | varchar(128) | yes |  |
| `phone_number` | varchar(32) | yes |  |
| `language_code` | varchar(8) | yes |  |
| `photo_url` | varchar(512) | yes |  |
| `full_name_customized` | boolean | no |  |
| `notify_push` | boolean | no |  |
| `notify_deadlines` | boolean | no |  |
| `notify_email` | boolean | no |  |
| `coin_balance` | integer | no |  |
| `streak_count` | integer | no |  |
| `referred_by` | bigint | yes |  |
| `rating_average` | double precision | no |  |
| `rating_count` | integer | no |  |
| `is_banned` | boolean | no |  |
| `last_active_at` | timestamptz | yes |  |
| `bot_blocked_at` | timestamptz | yes |  |
| `referral_source` | varchar(16) | yes |  |
| `subscription_plan` | varchar(16) | no |  |
| `subscription_expires_at` | timestamptz | yes |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `coin_transactions`

Ledger of every coin credit and debit.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `telegram_id` | bigint | no | FK → `users.telegram_id` |
| `amount` | integer | no |  |
| `reason` | varchar(64) | no |  |
| `external_id` | varchar(128) | yes |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `payment_requests`

Uploaded receipts for coin packages and plans, with their review result.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `telegram_id` | bigint | no | FK → `users.telegram_id` |
| `package_id` | varchar(32) | no |  |
| `amount_som` | integer | no |  |
| `coins` | integer | no |  |
| `receipt_url` | text | no |  |
| `status` | varchar(16) | no |  |
| `admin_note` | text | yes |  |
| `reviewed_by` | bigint | yes |  |
| `reviewed_at` | timestamp | yes |  |
| `created_at` | timestamp | no |  |
| `updated_at` | timestamp | no |  |

### `promo_codes`

Promo codes created by admins.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `code` | varchar(32) | no | unique |
| `coins` | integer | no |  |
| `max_uses` | integer | yes |  |
| `used_count` | integer | no |  |
| `is_active` | boolean | no |  |
| `created_by` | bigint | no |  |
| `created_at` | timestamptz | no |  |

### `promo_redemptions`

Who redeemed which code.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `promo_id` | integer | no | FK → `promo_codes.id` |
| `telegram_id` | bigint | no | FK → `users.telegram_id` |
| `created_at` | timestamptz | no |  |

### `referrals`

Inviter and invitee pairs and their reward state.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `inviter_id` | bigint | no | FK → `users.telegram_id` |
| `invitee_id` | bigint | no | FK → `users.telegram_id`, unique |
| `status` | varchar(16) | no |  |
| `reward_amount` | integer | no |  |
| `source` | varchar(16) | no |  |
| `completed_at` | timestamptz | yes |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `friendships`

Friend requests and accepted friendships.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `user_id` | bigint | no | FK → `users.telegram_id` |
| `friend_id` | bigint | no | FK → `users.telegram_id` |
| `status` | varchar(16) | no |  |
| `accepted_at` | timestamptz | yes |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `direct_messages`

Messages between users, with read receipts.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | bigint | no | PK |
| `sender_id` | bigint | no | FK → `users.telegram_id` |
| `receiver_id` | bigint | no | FK → `users.telegram_id` |
| `text` | text | no |  |
| `is_read` | boolean | no |  |
| `read_at` | timestamptz | yes |  |
| `timestamp` | timestamptz | no |  |

### `user_ratings`

1–5 ratings between call partners.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `rater_id` | bigint | no | FK → `users.telegram_id` |
| `rated_id` | bigint | no | FK → `users.telegram_id` |
| `score` | smallint | no |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `quiz_questions`

Flash Quiz question bank.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `category` | varchar(32) | no |  |
| `question` | text | no |  |
| `options` | jsonb | no |  |
| `correct_index` | integer | no |  |
| `explanation` | text | no |  |
| `published_at` | timestamptz | no |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `quiz_attempts`

Each answer, its timing and any reward.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `telegram_id` | bigint | no | FK → `users.telegram_id` |
| `question_id` | integer | no | FK → `quiz_questions.id` |
| `selected_index` | integer | no |  |
| `is_correct` | boolean | no |  |
| `elapsed_ms` | integer | no |  |
| `reward_granted` | integer | no |  |
| `last_attempt_at` | timestamp | no |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `essay_audits`

Essay texts and their AI audit scores.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `telegram_id` | bigint | no | FK → `users.telegram_id` |
| `essay_text` | text | no |  |
| `prompt_type` | varchar(32) | no |  |
| `overall_score` | integer | no |  |
| `hook_score` | integer | no |  |
| `show_dont_tell_score` | integer | no |  |
| `cliche_score` | integer | no |  |
| `reflection_score` | integer | no |  |
| `critical_flaws` | jsonb | no |  |
| `actionable_tips` | jsonb | no |  |
| `strengths` | jsonb | no |  |
| `model_used` | varchar(64) | yes |  |
| `tokens_used` | integer | yes |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `sample_essays`

Library of sample essays; `vip_only` marks VIP material.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | bigint | no | PK |
| `title` | varchar(255) | no |  |
| `author_name` | varchar(128) | no |  |
| `university` | varchar(128) | no |  |
| `avatar_url` | varchar(512) | yes |  |
| `category` | varchar(64) | no |  |
| `content` | text | no |  |
| `analysis` | text | no |  |
| `tags` | jsonb | no |  |
| `ai_strengths` | jsonb | no |  |
| `word_count` | integer | no |  |
| `view_count` | integer | no |  |
| `is_published` | boolean | no |  |
| `vip_only` | boolean | no |  |
| `created_at` | timestamp | no |  |
| `updated_at` | timestamp | no |  |

### `speaking_sessions`

UniSpeak sessions: transcript, score and report.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `telegram_id` | bigint | no | FK → `users.telegram_id` |
| `mode` | varchar(16) | no |  |
| `persona` | varchar(32) | no |  |
| `voice` | varchar(8) | yes |  |
| `university` | varchar(120) | yes |  |
| `major` | varchar(120) | yes |  |
| `model` | varchar(64) | no |  |
| `end_reason` | varchar(32) | yes |  |
| `ended_at` | timestamptz | yes |  |
| `duration_seconds` | integer | yes |  |
| `turn_count` | integer | no |  |
| `transcript` | jsonb | no |  |
| `evaluation` | jsonb | yes |  |
| `score` | float | yes |  |
| `score_label` | varchar(16) | yes |  |
| `evaluated_at` | timestamptz | yes |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `leads`

Requests for mentoring and courses.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `telegram_id` | bigint | no | FK → `users.telegram_id` |
| `full_name` | varchar(128) | yes |  |
| `phone` | varchar(32) | yes |  |
| `interest_type` | varchar(64) | no |  |
| `status` | varchar(32) | no |  |
| `source` | varchar(64) | yes |  |
| `created_at` | timestamptz | no |  |
| `updated_at` | timestamptz | no |  |

### `universities`

QS-ranked universities and their profiles.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `qs_rank` | integer | yes |  |
| `name` | varchar(255) | no |  |
| `country` | varchar(64) | no |  |
| `city` | varchar(128) | yes |  |
| `founded` | integer | yes |  |
| `type` | varchar(64) | yes |  |
| `fields` | text | yes |  |
| `famous_for` | text | yes |  |
| `admission_requirements` | text | yes |  |
| `language_requirements` | text | yes |  |
| `tuition` | text | yes |  |
| `financial_aid` | text | yes |  |
| `international_opportunities` | text | yes |  |
| `additional` | text | yes |  |
| `website` | varchar(512) | yes |  |
| `images` | jsonb | no |  |
| `logo_url` | varchar(512) | yes |  |
| `description` | text | yes |  |
| `created_at` | timestamptz | yes |  |

### `portfolios`

Student admission profiles per university.

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| `id` | integer | no | PK |
| `university_id` | integer | no | FK → `universities.id` |
| `student_name` | varchar(128) | no |  |
| `avatar_url` | varchar(512) | yes |  |
| `major` | varchar(128) | no |  |
| `degree_level` | varchar(16) | no |  |
| `graduation_year` | integer | yes |  |
| `gpa` | float | yes |  |
| `sat_total` | integer | yes |  |
| `ielts` | float | yes |  |
| `toefl` | integer | yes |  |
| `extracurriculars` | jsonb | yes |  |
| `awards` | jsonb | yes |  |
| `essay_excerpt` | text | yes |  |
| `advice` | text | yes |  |
| `scholarship_name` | varchar(255) | yes |  |
| `scholarship_amount` | integer | yes |  |
| `created_at` | timestamptz | yes |  |
