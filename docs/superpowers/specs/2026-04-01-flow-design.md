# Flow — Design Specification

**Date**: 2026-04-01
**Status**: Draft
**Author**: Brainstorming session

---

## Overview

Flow is a task management application that controls who handles tasks across groups and organizations. Tasks are displayed on cards arranged in a flowchart-style layout (inspired by n8n). Flowchart shapes indicate different task states, giving immediate visual meaning to anyone familiar with flowcharts.

**Target audience**: Start with small teams (5-15 people), designed to scale to mid-size (15-100) and enterprise (100+).

**Platform**: Web-first (React SPA), architected so mobile and desktop clients can be added later.

**Core principle**: API-first — the web app consumes the same API available to third-party developers.

---

## Architecture

### Approach: Modular Monolith

A single FastAPI application with strict internal module boundaries. Each module has its own router, models, schemas, service layer, and event hooks. Modules can be extracted into microservices later if needed.

### Backend Modules

| Module | Responsibility |
|--------|---------------|
| **auth** | User registration, login (email/password + OAuth), JWT tokens, team invites |
| **teams** | Team/org management, roles, permissions |
| **tasks** | Task CRUD, assignment (manual, rule-based, claim-based), state transitions |
| **flows** | Flow definitions — custom states, transitions, shapes, canvas layout data |
| **integrations** | Slack, Notion, Google Meet connectors + webhook system |
| **notifications** | In-app + push notifications, WebSocket connections, polling fallback |

Each module contains:
- `router.py` — API endpoints
- `models.py` — SQLAlchemy ORM models
- `schemas.py` — Pydantic request/response schemas
- `service.py` — Business logic
- `events.py` — Internal event bus hooks

**Shared layer**: Database session management, auth middleware, event bus, error handling.

### Tech Stack

- **Backend**: Python, FastAPI, SQLAlchemy, Pydantic, Alembic (migrations)
- **Frontend**: React 18+ (TypeScript), React Flow, Zustand, TanStack Query, Tailwind CSS, Vite
- **Database**: PostgreSQL with JSONB for flexible data
- **Real-time**: WebSockets (FastAPI built-in) with polling fallback

---

## Data Model

### Users & Teams

- **User** — id, email, password_hash, name, avatar, oauth_provider, oauth_id, created_at
- **Team** — id, name, slug, created_at
- **TeamMember** — user_id, team_id, role (owner/admin/member), joined_at

### Flows & States

- **Flow** — id, team_id, name, description, is_template, canvas_layout (JSONB), created_by, created_at
- **FlowState** — id, flow_id, name, shape (rectangle/diamond/circle/parallelogram/etc), color, position_x, position_y, is_start, is_end
- **FlowTransition** — id, flow_id, from_state_id, to_state_id, label, condition (JSONB — for rule-based routing)

### Tasks

- **Task** — id, flow_id, current_state_id, title, description, assigned_to (user_id, nullable), created_by, priority, due_date, metadata (JSONB), created_at, updated_at
- **TaskHistory** — id, task_id, from_state_id, to_state_id, changed_by, assigned_to, timestamp, comment

### Assignment Rules

- **AssignmentRule** — id, flow_id, state_id (nullable — whole flow or specific state), rule_type (auto_assign/round_robin/claim_pool/conditional), config (JSONB), priority_order

### Integrations

- **Integration** — id, team_id, provider (slack/notion/google_meet), config (JSONB — encrypted), enabled, created_at
- **Webhook** — id, team_id, url, events (array of event types), secret, enabled

### Notifications

- **Notification** — id, user_id, type, payload (JSONB), read, created_at

### Flowchart Shape Semantics

| Shape | Meaning | Example States |
|-------|---------|---------------|
| **Rounded rectangle** | Start/End | "Backlog", "Done" |
| **Rectangle** | Process/Action | "In Progress", "Development" |
| **Diamond** | Decision point | "Review — Approve or Reject?" |
| **Parallelogram** | Input/Output | "Awaiting External Input", "Sent to Client" |
| **Circle** | Connector/Milestone | "Checkpoint", "Sprint Boundary" |

Teams can override these defaults. Preset shapes give immediate visual meaning to anyone who has seen a flowchart.

---

## API Design

RESTful, versioned under `/api/v1/`. Auto-generated OpenAPI/Swagger docs at `/docs`.

### Auth
- `POST /auth/register` — email/password signup
- `POST /auth/login` — returns JWT access + refresh tokens
- `POST /auth/oauth/{provider}` — OAuth flow (Google, GitHub)
- `POST /auth/refresh` — refresh token rotation

### Teams
- `POST /teams` — create team
- `GET /teams/{team_id}` — team details
- `POST /teams/{team_id}/invite` — invite by email
- `PATCH /teams/{team_id}/members/{user_id}` — change role
- `GET /teams/{team_id}/members` — list members

### Flows
- `POST /teams/{team_id}/flows` — create flow
- `GET /teams/{team_id}/flows` — list team flows
- `GET /flows/{flow_id}` — full flow with states + transitions
- `PUT /flows/{flow_id}` — update flow (including canvas layout)
- `POST /flows/{flow_id}/states` — add state
- `POST /flows/{flow_id}/transitions` — add transition
- `DELETE /flows/{flow_id}/states/{state_id}` — remove state
- `POST /flows/{flow_id}/clone` — clone flow as template

### Tasks
- `POST /flows/{flow_id}/tasks` — create task (enters start state)
- `GET /flows/{flow_id}/tasks` — list tasks (filterable by state, assignee, priority)
- `GET /tasks/{task_id}` — task detail with history
- `PATCH /tasks/{task_id}` — update task fields
- `POST /tasks/{task_id}/transition` — move task to next state; body: `{ "to_state_id": "...", "comment": "..." }`; validates against allowed transitions
- `POST /tasks/{task_id}/assign` — manual assign
- `POST /tasks/{task_id}/claim` — self-assign from pool
- `GET /tasks/{task_id}/history` — full audit trail

### Assignment Rules
- `POST /flows/{flow_id}/rules` — create assignment rule
- `GET /flows/{flow_id}/rules` — list rules
- `PUT /rules/{rule_id}` — update rule
- `DELETE /rules/{rule_id}` — remove rule

### Integrations
- `POST /teams/{team_id}/integrations` — connect provider
- `GET /teams/{team_id}/integrations` — list integrations
- `DELETE /integrations/{integration_id}` — disconnect
- `POST /teams/{team_id}/webhooks` — register webhook
- `GET /teams/{team_id}/webhooks` — list webhooks

### Real-time
- `WS /ws/tasks/{flow_id}` — stream task updates for a flow
- `GET /events/tasks/{flow_id}` — SSE fallback

### API Conventions
- JWT Bearer auth on all protected routes
- Pagination: `?page=1&per_page=25` with `Link` headers
- Filtering: `?state=in_progress&assigned_to=user_id`
- Errors: `{ "detail": "message", "code": "ERROR_CODE" }`
- Rate limiting: token bucket per API key
- Rate limit exceeded: 429 with `Retry-After` header

---

## Frontend Architecture

### Two Primary Views

**1. Flow Designer (Canvas View)**
- React Flow canvas for drag-and-drop state node editing
- Each node renders as its flowchart shape (diamond, rectangle, etc.)
- Click node to open side panel: configure state name, shape, color, assignment rules
- Drawing edges between nodes creates transitions (with optional condition config)
- Toolbar: add nodes, zoom, auto-layout, undo/redo
- Save persists full flow definition + canvas positions to API

**2. Task Board (Daily View)**
- Kanban-style columns generated from flow states (in flow order)
- Task cards: title, assignee avatar, priority badge, due date
- Drag card between columns = state transition (validated — snaps back if invalid)
- Click card opens detail drawer: description, history timeline, comments, assignment
- Filters: assignee, priority, due date, state
- Real-time: cards update live via WebSocket

### Shared Components
- **TopNav** — team switcher, notifications bell, user menu
- **FlowSidebar** — list of flows in current team, quick-switch
- **TaskCard** — reusable card with shape-indicator accent
- **AssigneeSelector** — user picker with avatars, supports manual assign + claim
- **TransitionValidator** — client-side check before allowing drag/transition

### Routing
```
/login, /register
/teams/{team_id}/flows                    — flow list
/teams/{team_id}/flows/{flow_id}/design   — flow designer (canvas)
/teams/{team_id}/flows/{flow_id}/board    — task board (daily view)
/teams/{team_id}/settings                 — team settings, integrations
```

### State Management
- **Zustand** for UI state (selected flow, canvas viewport, sidebar open/closed)
- **TanStack Query** for server state (tasks, flows, teams — cached, auto-invalidated)
- Optimistic updates: UI updates immediately on action, rolls back on API rejection with error toast

---

## Integrations & Webhooks

### Webhook System

Outbound events fired on:
- `task.created`, `task.updated`, `task.transitioned`, `task.assigned`, `task.claimed`
- `flow.created`, `flow.updated`
- `member.joined`, `member.removed`

Payloads signed with HMAC-SHA256 using per-webhook secret. Retry policy: 3 attempts with exponential backoff (1s, 10s, 60s). Failed deliveries logged and queryable via `GET /webhooks/{id}/deliveries`.

### Built-in Integrations (MVP)

**Slack**
- Notify channels on task creation, transition, assignment
- `/flow claim` slash command — claim task from pool
- `/flow status {task_id}` — check task state
- Uses Slack Events API + Bot tokens

**Notion**
- Bidirectional sync with Notion database
- Map Flow states to Notion status property
- Task created in either system syncs to the other

**Google Meet**
- Attach Meet link to a task
- Auto-create Meet link when task enters a "Meeting" state (if configured)
- Lightweight — no deep calendar sync in MVP

### Integration Architecture
```
integrations/
  adapters/
    slack.py
    notion.py
    google_meet.py
  base.py        — abstract adapter interface
  router.py
  service.py
```

New integrations = new adapter implementing the base interface. No changes to core logic.

### Developer API Keys
- Teams generate API keys from settings
- Scoped per-team with configurable permissions (read-only, read-write, admin)
- Enables custom integrations beyond built-ins

---

## Real-time & Notifications

### WebSocket + Polling Fallback
- Client connects to `WS /ws/tasks/{flow_id}` on opening board view
- Server pushes: task state changes, new assignments, new tasks, card reorders
- If WebSocket fails, auto-downgrade to polling every 5 seconds using `?since={timestamp}`
- Connection manager in notifications module tracks active connections per flow

### In-app Notifications
- Bell icon with unread count in TopNav
- Types: assigned to you, task mentioned, flow change, team invite
- Delivered via same WebSocket connection (multiplexed channel)

### External Notifications
- Slack DM for direct assignments (via Slack integration)
- Email digest: not in MVP, future enhancement

---

## Security

### Authentication
- JWT access tokens (15min expiry) + refresh tokens (7 day, rotated on use)
- Passwords hashed with bcrypt (cost factor 12)
- OAuth: state parameter + PKCE
- API keys: hashed at rest, shown once on creation

### Authorization
- Role-based within teams: owner > admin > member
  - **Owner**: full control (delete team, manage billing)
  - **Admin**: manage flows, rules, integrations, invite members
  - **Member**: create/claim/transition tasks, view flows
- All endpoints check team membership + role
- Tasks and flows scoped to teams — no cross-team data access

### Data Protection
- Integration credentials encrypted at rest (AES-256)
- HTTPS enforced
- CORS restricted to known frontend origins
- SQL injection: prevented by SQLAlchemy ORM (parameterized queries)
- XSS: prevented by React default escaping + CSP headers
- Brute force: rate limiting on auth endpoints

---

## Testing Strategy

### Backend
- **Unit tests**: service layer logic (transition validation, assignment rules, permissions) — pytest
- **Integration tests**: API endpoints with real test PostgreSQL — pytest + httpx
- **WebSocket tests**: connection lifecycle, event broadcast — pytest-asyncio

### Frontend
- **Component tests**: cards, boards, forms — Vitest + React Testing Library
- **Canvas tests**: React Flow interactions (node creation, edge drawing, drag-drop)
- **E2E tests**: critical flows (signup, create team, design flow, create task, transition) — Playwright

### API Contract
- OpenAPI spec auto-generated by FastAPI as the contract
- Integration tests validate spec stays in sync with implementation

---

## Task Assignment Modes

All four modes available, configurable per flow or per state:

1. **Manual assignment** — team lead assigns tasks to specific people
2. **Rule-based routing** — tasks auto-route based on conditions (e.g., "all design tasks go to Sarah, then QA")
3. **Claim-based** — tasks land in a pool, members claim what they want
4. **Round-robin** — tasks distributed evenly across eligible members

Assignment rules are evaluated in priority order. If no rule matches, the task enters the pool for manual assignment or claiming.

---

## Flow Presets

Ship with built-in templates that teams can use as-is or customize:

1. **Simple**: To Do → In Progress → Done
2. **Standard**: Backlog → Assigned → In Progress → Review → Done
3. **Bug Tracking**: Reported → Triaged → In Progress → Testing → Resolved → Closed
4. **Custom**: blank canvas, build from scratch

---

## Non-Goals (MVP)

- Native mobile or desktop apps
- SSO/SAML authentication
- Email notifications or digest
- Deep calendar integration
- Billing/payments
- File attachments on tasks
- Time tracking
