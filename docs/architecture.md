# Architecture

The [README](../README.md#architecture) has the system overview. This page covers the flows that
span several components.

## Components

| Component | Role |
| --- | --- |
| **Frontend** | One Nginx container serving the landing page at `/` and the Mini App at `/app` |
| **API** | FastAPI. Endpoints stay thin, services hold business rules, repositories own the SQL |
| **Bot** | aiogram 3 over long polling. It shares the backend codebase and image, but runs as its own process |
| **PostgreSQL** | System of record; see the [database schema](database.md) |
| **Redis** | Rate limits, quiz locks and Study Together invites |
| **LiveKit** | Self-hosted SFU for video rooms, in a separate Compose project |

## Coin and plan purchases

```mermaid
sequenceDiagram
    actor User
    participant App as Mini App
    participant API
    participant DB as PostgreSQL
    actor Admin

    User->>App: Pays by card, uploads the receipt
    App->>API: POST /upload/receipt, POST /payment
    API->>DB: Save a pending payment request
    API-->>Admin: Telegram alert with Approve / Reject
    Admin->>DB: Approve in the bot (row locked)
    DB-->>User: Coins credited or plan extended, user notified
```

- The alert runs as a detached task that waits for the request's transaction to commit. FastAPI background tasks run before that commit, so they could not see the new row.
- Approval takes a row lock, so one payment can't be credited twice.
- Each plan payment adds 30 days. Days left on a different paid plan are converted at the price ratio instead of being lost.

## UniSpeak live session

```mermaid
sequenceDiagram
    participant App as Mini App
    participant API
    participant Live as Gemini Live
    participant Gemini

    App->>API: WebSocket: auth message with JWT and scenario
    API->>API: Check plan and daily quota
    API->>Live: Open a session
    loop Exam stages
        App->>API: Microphone audio (16 kHz PCM16)
        API->>Live: Forward audio
        Live-->>App: Examiner audio (24 kHz) and transcript, through the API
    end
    API->>Gemini: Recorded speech, transcript and rubric
    Gemini-->>API: Score per criterion
    API-->>App: Report with the overall result
```

- The server runs the exam: stages, timers and task cards come from the API, not the client.
- Gemini scores each criterion. The overall result is calculated in our code, so the maths stays consistent.
- The Gemini key never reaches the browser, because all audio passes through the API.

## Study Together rooms

LiveKit is the source of truth for who is in a room. Only the backend creates rooms, with
`max_participants=4`, so the SFU itself rejects a fifth participant even if two people take the
last seat at the same moment. The API issues the access token, and media then flows directly between the
browser and LiveKit.

## Loading users

`User.transactions` and `User.leads` load eagerly by default. Queries that don't need them use
`raiseload`, which skips the extra queries and raises if the code touches a collection that was
not loaded.
