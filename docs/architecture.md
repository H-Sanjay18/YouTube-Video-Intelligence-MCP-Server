# Architecture and design (SE-2)

Author: BT2024072 · Reviewed by: BT2024192 · Diagrams are Mermaid (render on GitHub and in Obsidian).

## 1. Overview

A local, single-user MCP server. Three layers, each with one job:

| Layer | Folder | Job | May import |
|-------|--------|-----|------------|
| MCP adapter | `server.py`, `tools/` | expose tools/resources, schema bounds, quota reservation, error → result | services, providers, quota |
| Services | `services/` | pure business logic (ranking, analytics, playlist rules) | provider **port**, models, text, validation |
| Provider | `providers/` | talk to YouTube (live) or synthetic JSON (fixture) | models, errors, durations |

Rule: **services never import Google libraries**; they receive a `YouTubeProvider` (ADR-0001).

## 2. Component diagram

```mermaid
flowchart LR
    client["AI client<br/>(Claude Desktop / Code)"] -- "MCP over stdio" --> server["server.py<br/>FastMCP"]
    subgraph adapter["MCP adapter"]
        server --> simtools["tools/similarity_tools"]
        server --> acctools["tools/account_tools"]
        server --> pltools["tools/playlist_tools"]
        server --> res["resources: capabilities, quota"]
    end
    subgraph services["Pure services"]
        sim["SimilarityService<br/>FR-001/002"]
        rec["RecommendationService<br/>FR-003"]
        ana["AnalyticsService<br/>FR-004"]
        pl["PlaylistService<br/>FR-005/006/007"]
    end
    simtools --> sim
    acctools --> rec & ana
    pltools --> pl
    quota[("QuotaLedger<br/>NFR-010")]
    simtools & acctools & pltools -. reserve .-> quota
    port{{"YouTubeProvider<br/>(port)"}}
    sim & rec & ana & pl --> port
    port --> fixture["FixtureProvider<br/>catalog.json / account.json"]
    port --> live["LiveYouTubeProvider"]
    live -- HTTPS --> yt[("YouTube Data API v3")]
    live --> auth["auth.py<br/>OAuth + keyring"]
```

## 3. Class diagram

```mermaid
classDiagram
    class YouTubeProvider {
        <<abstract>>
        +units_used: int
        +get_videos(ids) list~Video~
        +get_video(id) Video
        +search_videos(query, max_results, language) list~Video~
        +get_channel(kind, value) Channel
        +search_channels(query, max_results) list~Channel~
        +list_channel_videos(channel_id, n) list~Video~
        +account_id() str
        +list_liked_videos() list~Video~
        +list_subscriptions() list~Subscription~
        +list_playlist_entries() list~PlaylistEntry~
        +create_playlist(title, description) str
        +add_playlist_item(playlist_id, video_id)
    }
    YouTubeProvider <|-- FixtureProvider
    YouTubeProvider <|-- LiveYouTubeProvider
    class Video { id; title; channel_id; tags; category_id; duration_seconds; language; published_at }
    class Channel { id; title; description; handle }
    class Subscription { channel; subscribed_at }
    class PlaylistEntry { playlist_id; video; added_at }
    class QuotaLedger { daily_limit; used; reserved; estimate(calls); reserve(workflow, calls, provider) }
    class SimilarityService { similar_videos(ref, k); similar_channels(ref, k) }
    class RecommendationService { recommend(k, use_likes, use_subscriptions, use_playlists) }
    class AnalyticsService { analyze(sources, period_a, period_b) }
    class PlaylistService { proposals; propose(constraints, ids); confirm(id, digest, code); cancel(id) }
    class Proposal { proposal_id; account_id; items; digest; confirmation_code; expires_at; state }
    SimilarityService --> YouTubeProvider
    RecommendationService --> YouTubeProvider
    AnalyticsService --> YouTubeProvider
    PlaylistService --> YouTubeProvider
    PlaylistService --> QuotaLedger
    PlaylistService "1" o-- "*" Proposal
    Subscription --> Channel
    PlaylistEntry --> Video
```

## 4. Data model (conceptual ER, SRS 6.1)

```mermaid
erDiagram
    ACCOUNT ||--o{ SIGNAL : has
    SIGNAL }o--o| VIDEO : refers_to
    ACCOUNT ||--o{ PROPOSAL : owns
    PROPOSAL ||--|{ PROPOSAL_ITEM : contains
    PROPOSAL_ITEM }o--|| VIDEO : is
    PROPOSAL ||--o| QUOTA_RESERVATION : reserves
    SIGNAL { string source "like | subscription | playlist" string event_time "nullable, UTC" }
    VIDEO { string id int duration_seconds "nullable" string language "nullable" }
    PROPOSAL { string digest string state datetime expires_at }
    PROPOSAL_ITEM { int position string video_id }
    QUOTA_RESERVATION { string workflow int reserved int spent }
```

Secrets are not part of this model: tokens live in the OS keyring only.

## 5. Sequence: playlist creation (FR-005 → FR-006)

```mermaid
sequenceDiagram
    actor U as User
    participant C as AI client
    participant T as playlist_tools
    participant S as PlaylistService
    participant Q as QuotaLedger
    participant P as Provider
    U->>C: "2-hour Python playlist, max 20 min"
    C->>T: propose_playlist(topic, 120, 20, "en")
    T->>Q: reserve(search + videos.list)
    T->>S: propose(constraints)
    S->>P: search_videos("python")
    P-->>S: candidates
    S-->>C: preview + proposal_id + digest + code (no writes)
    C->>U: show preview, ask for code
    U->>C: types code "K7P2QX"
    C->>T: confirm_playlist(id, digest, "K7P2QX")
    T->>S: confirm(...)
    S->>S: check exists, not expired, digest, code, account
    S->>Q: reserve(1 insert + N item inserts)
    S->>P: create_playlist (private)
    loop each video
        S->>P: add_playlist_item
    end
    S-->>C: created (or partial) + analysis
```

## 6. Sequence: expired authorisation (SRS B.5)

```mermaid
sequenceDiagram
    actor U as User
    participant C as AI client
    participant T as account_tools
    participant L as LiveYouTubeProvider
    participant G as Google OAuth
    C->>T: recommend_videos()
    T->>L: list_liked_videos()
    L->>G: refresh token
    G-->>L: invalid_grant (expired after 7 days)
    L-->>T: AuthRequiredError
    T-->>C: {status: error, code: AUTH_REQUIRED, next_action: "run python -m ytmcp.auth login"}
    C->>U: please re-authorise
    U->>G: python -m ytmcp.auth login (browser consent)
    U->>C: retry
```

## 7. State diagram: proposal (SRS B.7)

```mermaid
stateDiagram-v2
    [*] --> proposed: propose_playlist
    proposed --> cancelled: cancel
    proposed --> expired: 15 min pass
    proposed --> creating: confirm (all checks pass)
    creating --> proposed: create_playlist failed (nothing written)
    creating --> completed: all items inserted
    creating --> partial: an insert failed (no retry)
    completed --> completed: replay returns stored result
    partial --> partial: replay returns stored result
    cancelled --> [*]
    expired --> [*]
```

## 8. Activity: proposal validation (SRS B.6)

```mermaid
flowchart TD
    A[Validate request: topic, minutes, language] -->|invalid| X[INVALID_INPUT]
    A -->|valid| B{Quota for search fits?}
    B -->|no| QX[QUOTA_EXCEEDED, zero calls]
    B -->|yes| C[Search / fetch candidates]
    C --> D[Reject: unknown duration, too long, language, topic]
    D --> E{Any eligible?}
    E -->|no| NF[NO_FEASIBLE_PROPOSAL + rejection counts]
    E -->|yes| F[Greedy fill <= budget, <= 20 items]
    F --> G[Preview + digest + code]
    G --> H{User typed the code?}
    H -->|no / cancel| Z[Zero writes]
    H -->|yes| I{Quota for inserts fits?}
    I -->|no| QX
    I -->|yes| J[Create private playlist and insert items]
```

## 9. Error handling

All failures are typed (`errors.py`) and returned as
`{status: "error", request_id, error: {code, message, next_action, details}, summary}`.
See `docs/error-catalogue.md`.

## 10. Requirement → module map

| Requirement | Module | Tests |
|-------------|--------|-------|
| FR-001, FR-002 | `services/similarity.py` | `tests/unit/test_similarity.py`, `tests/system/test_system_similarity.py` |
| FR-003 | `services/recommend.py` | `tests/unit/test_recommend.py` |
| FR-004 | `services/analytics.py` | `tests/unit/test_analytics.py` |
| FR-005..FR-007 | `services/playlist_rules.py`, `services/playlist.py` | `tests/unit/test_playlist_rules.py`, `tests/integration/test_playlist_flow.py` |
| FR-008, NFR-009 | `errors.py`, `tooling.py` | `tests/unit/test_errors_and_tooling.py` |
| FR-009 | `server.py` | `tests/system/test_system_core.py` |
| NFR-010, TQ-006 | `quota.py` | `tests/unit/test_quota.py` |
| NFR-011 | `providers/` | `tests/contract.py` + two integration suites |
