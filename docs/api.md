# API Reference

Base path: `/api/v1`. With `APP_ENV=development` the API also serves interactive docs at `/docs`
and the OpenAPI schema at `/openapi.json`; both are disabled in every other environment.

## Conventions

- **Authentication:** `POST /auth/telegram` verifies the Mini App's signed `initData` and returns an access token (60 minutes by default) and a refresh token. Send the access token as `Authorization: Bearer <token>`.
- **Errors:** JSON in the form `{"detail": ...}`. Validation errors use status `422`.
- **Rate limits:** return `429` with a `Retry-After` header.
- **Tracing:** responses carry an `X-Request-Id` header.

The **Access** column shows what each endpoint needs: `–` public, `JWT` any signed-in user,
`VIP` an active VIP plan, `Admin` a Telegram ID with admin rights.

## Endpoints

### Health

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | – | Health Check |
| `GET` | `/health/live` | – | Liveness |
| `GET` | `/health/ready` | – | Readiness |

### Auth

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/auth/telegram` | – | Authenticate via Telegram WebApp |
| `POST` | `/auth/dev-login` | – | Log in without Telegram (403 unless `APP_ENV=development`) |

### Users

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/users/me` | JWT | Get current user profile |
| `PATCH` | `/users/me` | JWT | Update current user's name and notification preferences |
| `DELETE` | `/users/me` | JWT | Permanently delete the current user's account and data |
| `GET` | `/users/me/qr` | JWT | Link encoded in the current user's add-friend QR code |
| `POST` | `/users/add-friend/{telegram_id}` | JWT | Send a friend request to the owner of a scanned QR code |

### Wallet

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/wallet` | JWT | Get wallet summary |
| `GET` | `/wallet/transactions` | JWT | List transactions |

### VIP

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/vip` | JWT | Plan status; also readable by non-VIP users |
| `GET` | `/vip/materials` | VIP | VIP-only cue cards and essays |
| `GET` | `/vip/essays/{essay_id}` | VIP | One VIP-only essay |

### Referral

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/referral` | JWT | Referral link, stats and the list of invited friends |
| `POST` | `/referral/apply` | JWT | Apply an inviter's referral code (new users only) |

### Leads

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/leads` | JWT | Create a B2B lead |
| `GET` | `/leads` | JWT | List my leads |

### Quiz

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/quiz/status` | JWT | Whether the user can play now, and when the cooldown ends |
| `GET` | `/quiz/daily` | JWT | Get today's random quiz question (429 while on cooldown) |
| `POST` | `/quiz/submit` | JWT | Submit an answer to the issued question |
| `GET` | `/quiz/leaderboard` | JWT | Fastest correct answers |

### Faculty

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/faculty/search` | JWT | Find professors + cold emails for a research topic |

### Essay

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/essay/audit` | JWT | Analyze an essay with Gemini AI |
| `GET` | `/essay/history` | JWT | List user's past essay audits |

### Match

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/match/assess` | JWT | Assess student profile for a target university |

### Chat

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/chat/message` | JWT | Send a message to UniPrism AI |

### Scholarship

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/scholarship/match` | JWT | Find best scholarships for the student profile |
| `GET` | `/scholarship/universities` | – | List Universities |
| `GET` | `/scholarship/universities/{university_id}` | – | Get University |
| `GET` | `/scholarship/universities/{university_id}/portfolios` | – | List University Portfolios |

### Interview

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/interview/questions` | – | Question bank |
| `POST` | `/interview/generate` | JWT | AI-generated questions for a university and major |
| `POST` | `/interview/evaluate-full` | JWT | Evaluate a whole text interview |
| `POST` | `/interview/transcribe` | JWT | Speech to text for one answer |
| `POST` | `/interview/evaluate` | JWT | Evaluate one answer |
| `GET` | `/interview/speaking/quota` | JWT | Live Quota |
| `GET` | `/interview/speaking/sessions` | JWT | Live Sessions |
| `GET` | `/interview/speaking/sessions/{session_id}` | JWT | Live Session Detail |
| `POST` | `/interview/speaking/sessions/{session_id}/evaluate` | JWT | Evaluate Live Session |

### Upload

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/upload/receipt` | JWT | Upload Receipt |

### Payment

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/payment` | JWT | Create Payment Request |
| `GET` | `/payment/my` | JWT | List My Requests |
| `GET` | `/payment/admin` | Admin | List All Requests |
| `POST` | `/payment/{request_id}/approve` | Admin | Approve Request |
| `POST` | `/payment/{request_id}/reject` | Admin | Reject Request |

### Study Together

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/live-chat/token` | JWT | Get Livekit Token |
| `POST` | `/live-chat/rooms/{room_id}/invite` | JWT | Invite Friend |
| `GET` | `/live-chat/invites` | JWT | List Invites |
| `DELETE` | `/live-chat/invites/{room_id}` | JWT | Dismiss Invite |

### Social

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/social/users/{user_id}` | JWT | Get Profile |
| `GET` | `/social/unread` | JWT | Unread Summary |
| `POST` | `/social/ratings` | JWT | Rate User |
| `GET` | `/social/friends` | JWT | List Friends |
| `POST` | `/social/friends` | JWT | Add Friend |
| `GET` | `/social/friends/requests` | JWT | List Friend Requests |
| `POST` | `/social/friends/{user_id}/accept` | JWT | Accept Friend |
| `DELETE` | `/social/friends/{user_id}` | JWT | Remove Friend |
| `GET` | `/social/conversations` | JWT | List Conversations |
| `GET` | `/social/conversations/{user_id}` | JWT | Get Thread |
| `POST` | `/social/conversations/{user_id}/messages` | JWT | Send Message |
| `POST` | `/social/conversations/{user_id}/read` | JWT | Mark Read |

### Sample Essays

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/sample-essays` | – | List Sample Essays |
| `GET` | `/sample-essays/categories` | – | List Categories |
| `GET` | `/sample-essays/universities` | – | List Universities |
| `GET` | `/sample-essays/{essay_id}` | – | Get Sample Essay |

### Extracurricular

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/extracurricular/design` | JWT | Design 3 extracurricular projects for the student |

## UniSpeak live session (WebSocket)

`/api/v1/interview/live` streams a spoken session between the browser and Gemini Live, then scores it.

The first message must arrive within 10 seconds:

```json
{
  "type": "auth",
  "token": "<JWT>",
  "scenario": "ielts_part2",
  "voice": "female",
  "uzbek": true
}
```

Admissions scenarios also accept `university` and `major`. After that, the browser sends 16 kHz
mono PCM16 audio as binary frames and receives 24 kHz mono PCM16 audio back. Control messages are
JSON; the full protocol is documented at the top of
[`live_interview_service.py`](../backend/app/services/live_interview_service.py).

| Close code | Meaning |
| --- | --- |
| `4400` | Missing or malformed auth message |
| `4401` | Not authenticated |
| `4402` | The scenario needs a VIP plan |
| `4403` | Not allowed |
| `4409` | Conflict: the user already has a session running |
| `4429` | Daily session limit reached |
| `4503` | Live service unavailable |
