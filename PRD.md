# Flow — Product Requirements Document

**Version**: 1.0
**Date**: 2026-04-01
**Status**: Draft

---

## 1. Executive Summary

Flow is a task management application that gives teams visual control over who handles what work, when, and in what order. Unlike traditional task boards that treat tasks as static cards in columns, Flow uses a flowchart-inspired interface where task states are nodes, transitions are edges, and the shape of each node communicates meaning — diamonds for decisions, rectangles for actions, rounded rectangles for start/end points.

The core differentiator is the dual-view system: a **Flow Designer** canvas (inspired by n8n's node editor) where teams visually build their task pipelines, and a **Task Board** where daily work happens through familiar Kanban-style interactions. This bridges the gap between process design and task execution — the same flowchart that defines how work should move is the system that enforces it.

Flow is API-first, meaning the web application consumes the same public API available to third-party developers. This makes integrations with tools like Slack, Notion, and Google Meet first-class citizens rather than afterthoughts. The initial release targets small teams (5-15 people), with architecture designed to scale to enterprises.

---

## 2. Goals and Objectives

### 2.1 Business Goals

- Establish Flow as the go-to tool for teams that need structured task routing, not just task tracking
- Build a developer ecosystem around the public API, enabling custom integrations and workflow automation
- Acquire early adopters in the small-team segment, then expand upmarket to mid-size and enterprise organizations
- Generate revenue through a freemium model [Inferred] — free for small teams, paid tiers for advanced features (custom integrations, higher API limits, SSO)

### 2.2 User Goals

- **Team leads**: Design task pipelines visually and see at a glance where work is stuck, who's overloaded, and what needs attention
- **Team members**: Know exactly what to work on next, claim tasks from pools, and move work forward without ambiguity about process
- **Developers/integrators**: Connect Flow to existing tools via API or webhooks with minimal friction
- **Organization admins**: Standardize workflows across teams using templates while allowing per-team customization

### 2.3 Success Metrics

| Metric | Target | Timeframe |
|--------|--------|-----------|
| Team activation rate (create first flow + 5 tasks) | 60% of signups | First 30 days |
| Weekly active users per team | 80% of team members | Ongoing |
| Average tasks transitioned per team per week | 25+ | After onboarding |
| API key generation rate | 20% of teams | First 90 days |
| Integration connection rate (Slack/Notion/Meet) | 40% of teams | First 90 days |
| Task board daily return rate | 70% of active users | Ongoing |
| App performance — page load | < 2 seconds | Launch |
| App performance — WebSocket latency | < 500ms for updates | Launch |
| Uptime | 99.9% | Ongoing |

---

## 3. Target Audience

### 3.1 Primary Users

Small teams of 5-15 people in technology, design, operations, or project-based industries. These teams need more structure than a simple to-do list but less overhead than enterprise project management tools. They value visual clarity, quick setup, and integration with tools they already use.

### 3.2 User Personas

**Persona 1: Adaeze — Startup Engineering Lead**
- **Background**: Leads a 10-person dev team at a Series A startup. Juggles feature work, bug fixes, and technical debt across 3 squads.
- **Goals**: Wants to see the full picture of what's in progress, what's blocked on review, and who's available. Needs to onboard new hires quickly into the team's workflow.
- **Pain points**: Current tools (Trello, Jira) don't enforce the actual process — people skip steps, things fall through cracks. No easy way to auto-assign based on skill or availability.
- **How Flow helps**: Designs a flow that enforces code review before merge, auto-assigns based on squad, and gives her a visual map of the entire pipeline.

**Persona 2: Tunde — Operations Manager**
- **Background**: Manages client onboarding at a 12-person consulting firm. Each client goes through a multi-step onboarding process involving different team members.
- **Goals**: Ensure every client follows the same onboarding steps, hand off work between team members smoothly, and flag when something is stuck.
- **Pain points**: Currently tracks onboarding in spreadsheets. Steps get missed, handoffs are verbal, there's no audit trail.
- **How Flow helps**: Builds a client onboarding flow with decision points (e.g., "needs legal review?" diamond), auto-notifications on handoff, and full history for accountability.

**Persona 3: Emeka — Freelance Developer / Integrator**
- **Background**: Builds internal tools and automations for small businesses. Frequently needs to connect task management into existing systems.
- **Goals**: Integrate task creation and status updates into client systems via API. Trigger actions in Slack or Notion when tasks change state.
- **Pain points**: Most task tools have poor APIs — undocumented, limited, or bolted on as an afterthought.
- **How Flow helps**: API-first design with auto-generated OpenAPI docs, webhook support, and API keys with scoped permissions. Can build a custom integration in an afternoon.

### 3.3 User Segments

| Segment | Description | Capabilities |
|---------|-------------|-------------|
| **Owner** | Team creator, full administrative control | All actions, team deletion, billing [Inferred] |
| **Admin** | Trusted team managers | Manage flows, rules, integrations, invite members |
| **Member** | Day-to-day task workers | Create tasks, claim tasks, transition tasks, view flows |
| **API Consumer** | External systems/developers | Scoped access via API keys (read-only, read-write, admin) |

---

## 4. User Stories and Use Cases

### 4.1 Epic Overview

| Epic | Description |
|------|-------------|
| **E1: Authentication** | Signup, login, OAuth, team invitations |
| **E2: Team Management** | Create teams, invite members, manage roles |
| **E3: Flow Design** | Visual flow builder — states, transitions, shapes, templates |
| **E4: Task Management** | Create, assign, transition, and track tasks |
| **E5: Assignment Engine** | Manual, rule-based, claim-based, and round-robin assignment |
| **E6: Real-time Updates** | WebSocket-driven live updates on task boards |
| **E7: Integrations** | Slack, Notion, Google Meet connectors + webhooks |
| **E8: Notifications** | In-app notification system |
| **E9: API Access** | API key management, developer documentation |

### 4.2 User Stories

**E1: Authentication**

| ID | Story | Acceptance Criteria |
|----|-------|-------------------|
| U1.1 | As a new user, I want to sign up with email and password so that I can create an account | - Email validation, password strength requirements (8+ chars, 1 uppercase, 1 number) - Confirmation email sent [Inferred] - Redirects to team creation after signup |
| U1.2 | As a user, I want to sign up with Google or GitHub so that I can skip creating a new password | - OAuth PKCE flow - Account created with OAuth provider info - If email already exists, link accounts |
| U1.3 | As a user, I want to log in and receive a session that persists so I don't re-authenticate constantly | - JWT access token (15min) + refresh token (7 day) - Silent refresh before expiry - Logout clears all tokens |
| U1.4 | As a team admin, I want to invite people by email so they can join my team | - Invite link sent via email - Link valid for 7 days [Inferred] - Invitee signs up or logs in, then auto-joins team |

**E2: Team Management**

| ID | Story | Acceptance Criteria |
|----|-------|-------------------|
| U2.1 | As a user, I want to create a team so I can start organizing work | - Team name + slug required - Creator becomes owner - Redirects to empty flow list |
| U2.2 | As an owner/admin, I want to change member roles so I can control permissions | - Can promote member to admin, demote admin to member - Cannot demote the last owner - Changes take effect immediately |
| U2.3 | As a user, I want to switch between teams so I can manage work across groups | - Team switcher in top nav - Switching loads the selected team's flows |

**E3: Flow Design**

| ID | Story | Acceptance Criteria |
|----|-------|-------------------|
| U3.1 | As an admin, I want to create a flow from a template so I can get started quickly | - Choose from: Simple, Standard, Bug Tracking, or Blank - Template pre-populates states, transitions, and shapes - Canvas opens with the template loaded |
| U3.2 | As an admin, I want to add state nodes to the canvas by dragging from a toolbar | - Toolbar shows available shapes (rectangle, diamond, rounded rectangle, parallelogram, circle) - Node appears on canvas at drop position - Side panel opens for configuration (name, color, assignment rules) |
| U3.3 | As an admin, I want to draw edges between states to define transitions | - Click and drag from one node's handle to another - Edge created with optional label and condition - Invalid connections (e.g., from an end state) are rejected visually |
| U3.4 | As an admin, I want to configure a state as a decision point (diamond) so that tasks can branch | - Diamond nodes require 2+ outgoing transitions - Each outgoing edge can have a condition label (e.g., "Approved", "Rejected") - Tasks arriving at diamond present the options to the assignee |
| U3.5 | As an admin, I want to save my flow so the canvas layout and configuration persist | - Save button persists all nodes, edges, positions, and configs - Auto-save after 30 seconds of inactivity [Inferred] - Versioning: previous saves recoverable [Inferred] |
| U3.6 | As an admin, I want to clone a flow as a template so other teams can reuse it | - Clone creates an independent copy - Original and clone are not linked after cloning |

**E4: Task Management**

| ID | Story | Acceptance Criteria |
|----|-------|-------------------|
| U4.1 | As a member, I want to create a task in a flow so work can be tracked | - Task enters the flow's start state automatically - Required: title. Optional: description, priority, due date, assignee - Task card appears on the board immediately |
| U4.2 | As a member, I want to drag a task card between columns to change its state | - Drag only allowed to states connected by a transition from current state - Invalid drops snap the card back with an error toast - Successful transition logged in task history |
| U4.3 | As a member, I want to click a task card to see full details | - Detail drawer slides open showing: description, history timeline, comments, assignee, priority, due date, metadata - Editable fields update via API on change |
| U4.4 | As a member, I want to filter the board by assignee, priority, or state so I can focus | - Multi-select filters in board toolbar - Filters apply instantly, URL updates to reflect filter state [Inferred] - "Clear filters" button resets view |
| U4.5 | As a user, I want to see the full history of a task so I can understand what happened | - History shows: state changes, assignments, comments, timestamps, who made each change - Ordered chronologically, most recent first |

**E5: Assignment Engine**

| ID | Story | Acceptance Criteria |
|----|-------|-------------------|
| U5.1 | As an admin, I want to manually assign tasks to specific people | - Assignee selector shows team members with avatars - Assignment logged in task history - Assignee receives notification |
| U5.2 | As an admin, I want to set up auto-assignment rules so tasks route to the right person | - Rule types: auto_assign (specific person), round_robin, conditional (based on task metadata) - Rules configurable per flow or per state - Priority ordering when multiple rules apply |
| U5.3 | As a member, I want to claim a task from a pool so I can pick up work | - Claim button on unassigned tasks - First-come-first-served - Claimed task shows assignee immediately |
| U5.4 | As an admin, I want tasks to round-robin across team members so work is distributed evenly | - Tracks assignment count per member - Next task goes to member with fewest active assignments - Skips members who are at capacity [Inferred] |

**E6: Real-time Updates**

| ID | Story | Acceptance Criteria |
|----|-------|-------------------|
| U6.1 | As a member viewing the board, I want to see task changes from others in real-time | - WebSocket connection established on board load - Cards move, appear, or update without page refresh - Connection status indicator [Inferred] |
| U6.2 | As a user on a restricted network, I want the board to still update even if WebSocket fails | - Auto-fallback to polling every 5 seconds - No user action required - Reconnects WebSocket when available |

**E7: Integrations**

| ID | Story | Acceptance Criteria |
|----|-------|-------------------|
| U7.1 | As an admin, I want to connect Slack so my team gets task notifications in our channel | - OAuth-based Slack connection from settings - Configure which events trigger notifications - Notifications include task title, state change, assignee, and link back to Flow |
| U7.2 | As a member, I want to claim a task from Slack using a slash command | - `/flow claim` shows available tasks in the pool - Select a task to claim it - Confirmation message in Slack |
| U7.3 | As an admin, I want to sync tasks with a Notion database bidirectionally | - Connect Notion workspace from settings - Map Flow states to Notion status property - Tasks created/updated in either system reflect in the other |
| U7.4 | As an admin, I want to register webhooks so external systems can react to task events | - Register URL + select events to subscribe to - Payloads signed with HMAC-SHA256 - Failed deliveries retry 3x with exponential backoff |
| U7.5 | As a developer, I want to generate API keys so I can integrate Flow into my systems | - Generate keys from team settings - Choose permission scope (read-only, read-write, admin) - Key shown once, hashed at rest |

**E8: Notifications**

| ID | Story | Acceptance Criteria |
|----|-------|-------------------|
| U8.1 | As a member, I want in-app notifications when tasks are assigned to me or change state | - Bell icon in nav with unread count badge - Notification types: assignment, state change, team invite, mention - Click notification navigates to relevant task/flow |
| U8.2 | As a member, I want to mark notifications as read | - Click to mark individual as read - "Mark all as read" button - Unread count updates in real-time |

### 4.3 Use Case Flows

**UC1: Design and Use a Flow (Happy Path)**
1. Admin navigates to team flows list
2. Clicks "New Flow", selects "Standard" template
3. Canvas opens with pre-built states: Backlog → Assigned → In Progress → Review → Done
4. Admin adds a "QA Testing" state (rectangle) between Review and Done
5. Draws transitions: Review → QA Testing → Done, and QA Testing → In Progress (for failures)
6. Configures QA Testing with round-robin assignment among QA team members
7. Saves the flow
8. Team members open the board view, create tasks, and work through the pipeline

**UC2: Task Transition with Decision Point**
1. Task arrives at "Review" state (diamond shape)
2. Reviewer opens the task, reviews the work
3. Task shows two transition options: "Approve" → QA Testing, "Reject" → In Progress
4. Reviewer selects "Approve" with a comment
5. Task moves to QA Testing, auto-assigned via round-robin
6. If reviewer selects "Reject", task returns to In Progress with the rejection comment visible to the original assignee

**UC3: Webhook Integration (Developer Path)**
1. Developer generates an API key (read-write scope) from team settings
2. Registers a webhook URL for `task.transitioned` events
3. When any task changes state, Flow sends a signed POST to the webhook URL
4. Developer's system validates the HMAC signature
5. External system processes the event (e.g., updates a dashboard, sends a custom notification)

**UC4: Claim-based Assignment**
1. Admin configures a flow state as "claim pool" (no auto-assignment)
2. Tasks entering this state appear as unassigned on the board
3. Member opens the board, sees unassigned tasks with a "Claim" button
4. Member clicks "Claim" — task assigned to them immediately
5. Other members see the task as claimed in real-time via WebSocket
6. If two members click "Claim" simultaneously, first request wins; second gets an error toast

---

## 5. Functional Requirements

### 5.1 Feature Specifications

**F1: Flow Designer Canvas**
- **Description**: Visual node-based editor for designing task pipelines
- **Behavior**: Drag-and-drop interface with flowchart nodes and edges on an infinite canvas
- **Input**: User interactions (drag, drop, click, draw edges)
- **Output**: Flow definition (states, transitions, positions, configurations) persisted via API
- **Business rules**:
  - Every flow must have exactly one start state and at least one end state
  - Diamond (decision) nodes must have 2+ outgoing transitions
  - Transitions cannot create orphaned states (states with no incoming transition except start)
  - Deleting a state also deletes its transitions
- **Edge cases**:
  - User deletes a state that has active tasks → block deletion with warning, tasks must be moved first
  - Canvas with 50+ nodes → auto-layout algorithm to prevent visual clutter, zoom controls for navigation

**F2: Task Board**
- **Description**: Kanban-style daily work view generated from flow states
- **Behavior**: Cards in columns, drag-to-transition, real-time updates
- **Input**: Task creation form, drag-and-drop, filter selections
- **Output**: Visual task board synced with flow state
- **Business rules**:
  - Column order matches the flow's topological order (start → end)
  - Drag is only allowed between states connected by a transition
  - Optimistic UI — updates appear instantly, roll back on API failure
- **Edge cases**:
  - Flow modified while board is open → WebSocket pushes layout update, board refreshes columns
  - 100+ tasks in a single column → virtual scrolling, load more on scroll [Inferred]

**F3: Assignment Engine**
- **Description**: Multi-mode task assignment system
- **Behavior**: Evaluates rules in priority order when a task enters a state
- **Business rules**:
  - Rules evaluated top-to-bottom by priority_order field
  - First matching rule assigns the task
  - If no rule matches, task enters unassigned pool
  - Round-robin tracks per-member active task count, assigns to lowest count
  - Claim-based: first HTTP request wins, concurrent claims handled by database-level locking
- **Edge cases**:
  - All eligible members at capacity → task stays in pool, admin notified [Inferred]
  - Member removed from team while assigned → task becomes unassigned, admin notified

**F4: Webhook System**
- **Description**: Outbound event notification system for external integrations
- **Behavior**: HTTP POST to registered URLs when specified events occur
- **Business rules**:
  - Payloads include: event type, timestamp, full entity data (task/flow/member), team_id
  - Signed with HMAC-SHA256 using per-webhook secret in `X-Flow-Signature` header
  - Retry on 4xx/5xx: 3 attempts, exponential backoff (1s, 10s, 60s)
  - After 3 failures, webhook disabled, admin notified
- **Edge cases**:
  - Webhook URL is slow (>10s response) → timeout, count as failure
  - Webhook URL returns redirect → follow up to 3 redirects [Inferred]

### 5.2 Screen-by-Screen Breakdown

**S1: Login / Register**
- **Purpose**: Account creation and authentication
- **UI elements**: Email field, password field, OAuth buttons (Google, GitHub), toggle between login/register
- **Interactions**: Form submission, OAuth redirect flow
- **Navigation**: After auth → team list (if multiple teams) or team dashboard
- **States**: Default, loading (spinner on submit), error (field-level validation messages), OAuth redirect

**S2: Team Dashboard / Flow List**
- **Purpose**: Overview of all flows in the current team
- **UI elements**: Flow cards (name, description, task count, last modified), "New Flow" button, team switcher in nav
- **Interactions**: Click flow → choose Design or Board view. Click "New Flow" → template selector modal.
- **Navigation**: From login/team switcher. To flow designer or task board.
- **States**: Empty (no flows — show onboarding prompt), populated, loading

**S3: Flow Designer (Canvas)**
- **Purpose**: Visual design of task pipelines
- **UI elements**: Canvas area (React Flow), left toolbar (node shapes to drag), top toolbar (save, undo, redo, auto-layout, zoom controls), right side panel (node/edge configuration)
- **Interactions**: Drag nodes from toolbar to canvas, draw edges between handles, click node to configure, keyboard shortcuts (Ctrl+Z undo, Ctrl+S save)
- **Navigation**: From flow list. "View Board" button to switch to task board.
- **States**: Empty canvas (blank template), populated canvas, unsaved changes indicator, saving

**S4: Task Board**
- **Purpose**: Daily task management
- **UI elements**: Kanban columns (one per flow state, in order), task cards (title, assignee, priority, due date), filter bar, "New Task" button
- **Interactions**: Drag card between columns (transition), click card (open detail drawer), click "New Task" (creation form), filter selection
- **Navigation**: From flow list or flow designer. Task detail drawer overlays the board.
- **States**: Empty flow (no tasks — prompt to create), populated, filtered, loading, real-time update animation (card glow/flash on change)

**S5: Task Detail Drawer**
- **Purpose**: View and edit full task information
- **UI elements**: Title (editable), description (rich text, editable), assignee selector, priority dropdown, due date picker, state badge, history timeline, comment input
- **Interactions**: Edit fields inline, assign/reassign, add comments, transition via dropdown (alternative to drag)
- **Navigation**: Slides over the board. Close button or click outside to dismiss.
- **States**: Loading, populated, saving (per-field), error

**S6: Team Settings**
- **Purpose**: Team configuration, members, integrations, API keys
- **UI elements**: Tabs — Members, Integrations, API Keys, General
- **Interactions**: Invite members, change roles, connect/disconnect integrations, generate/revoke API keys, rename team
- **Navigation**: From top nav settings icon. Back to flow list.
- **States**: Per-tab loading, empty states (no integrations connected), confirmation modals for destructive actions

### 5.3 Navigation Architecture

```
Top Navigation Bar (persistent)
├── Team Switcher (dropdown)
├── Flow Sidebar (collapsible, lists team's flows)
├── Notifications Bell (with unread badge)
└── User Menu (profile, settings, logout)

Routes:
/login                                        → Login/Register
/register                                     → Login/Register
/teams/{team_id}/flows                        → Flow List (dashboard)
/teams/{team_id}/flows/{flow_id}/design       → Flow Designer (canvas)
/teams/{team_id}/flows/{flow_id}/board        → Task Board
/teams/{team_id}/settings                     → Team Settings
```

Navigation is stack-based within the SPA. Browser back/forward works naturally via React Router.

---

## 6. Non-Functional Requirements

### 6.1 Performance

| Metric | Target |
|--------|--------|
| Initial page load (cold) | < 2 seconds on 4G connection |
| Subsequent navigation (SPA) | < 500ms |
| Canvas render (50 nodes) | < 1 second |
| Canvas render (200 nodes) | < 3 seconds |
| WebSocket event delivery | < 500ms end-to-end |
| API response (95th percentile) | < 300ms |
| Task board with 500 tasks | Smooth scroll, < 2s initial render (virtual scrolling) |

### 6.2 Scalability

- **MVP target**: 1,000 teams, 10,000 users, 100,000 tasks
- **Architecture supports**: Horizontal scaling of FastAPI workers behind a load balancer
- **Database**: PostgreSQL connection pooling, read replicas when needed [Inferred]
- **WebSocket**: Connection manager designed for single-server MVP, extractable to Redis pub/sub for multi-server [Inferred]
- **API rate limiting**: Token bucket — 100 requests/minute for standard keys, 1000/minute for admin keys [Inferred]

### 6.3 Reliability and Availability

- **Uptime target**: 99.9% (< 8.76 hours downtime/year)
- **Crash rate**: < 0.1% of sessions [Inferred]
- **Data durability**: PostgreSQL with daily backups, point-in-time recovery [Inferred]
- **Error handling**: All unhandled exceptions caught by global middleware, logged with full context, return safe 500 response
- **Graceful degradation**: WebSocket failure → polling fallback; integration failure → queued retry, no task blockage

### 6.4 Security

- **Authentication**: JWT (access 15min + refresh 7day), bcrypt password hashing (cost 12), OAuth PKCE
- **Authorization**: Role-based per team (owner/admin/member), enforced on every API endpoint
- **Encryption in transit**: HTTPS/TLS 1.2+ enforced on all connections
- **Encryption at rest**: Integration credentials encrypted with AES-256; database encryption at rest via PostgreSQL/cloud provider [Inferred]
- **Sensitive data**: API keys hashed with SHA-256 before storage, shown once on creation. No plaintext secrets in logs.
- **Session management**: Refresh token rotation — old token invalidated on each use. Concurrent session limit configurable [Inferred].
- **Input validation**: Pydantic schemas validate all API input. SQLAlchemy ORM prevents SQL injection.
- **XSS prevention**: React default escaping + Content Security Policy headers
- **CORS**: Restricted to known frontend origins
- **Rate limiting**: Auth endpoints rate-limited to prevent brute force (10 attempts/minute per IP [Inferred])
- **Compliance**: GDPR-aware data handling — user data exportable and deletable on request [Inferred]

### 6.5 Accessibility

- **Target**: WCAG 2.1 Level AA [Inferred]
- **Keyboard navigation**: All actions achievable without a mouse — canvas nodes navigable via Tab, transitions via Enter
- **Screen reader support**: ARIA labels on all interactive elements, live regions for real-time updates
- **Color contrast**: Minimum 4.5:1 ratio for text, 3:1 for large text and UI components
- **Font scaling**: UI responds to browser font size settings up to 200%
- **Focus management**: Visible focus indicators, logical tab order, focus trapped in modals/drawers
- **Motion**: Respects `prefers-reduced-motion` — disables animations when set
- **Canvas accessibility**: Flow designer provides an accessible table/list alternative for screen readers to view states and transitions [Inferred]

---

## 7. Technical Architecture

### 7.1 System Overview

```
┌─────────────┐     HTTPS      ┌──────────────────────┐     SQL      ┌────────────┐
│  React SPA  │ ◄────────────► │   FastAPI Monolith   │ ◄──────────► │ PostgreSQL │
│  (Browser)  │                │                      │              │            │
│             │ ◄──WebSocket──►│  ┌────┐ ┌─────┐     │              └────────────┘
└─────────────┘                │  │auth│ │teams│     │
                               │  └────┘ └─────┘     │
┌─────────────┐   REST API     │  ┌─────┐ ┌─────┐   │
│  3rd Party  │ ◄────────────► │  │tasks│ │flows│   │
│  Clients    │                │  └─────┘ └─────┘   │
└─────────────┘                │  ┌─────────────┐    │     HTTP      ┌────────────┐
                               │  │integrations │────│─────────────► │   Slack    │
┌─────────────┐   Webhooks     │  └─────────────┘    │              │   Notion   │
│  Webhook    │ ◄──────────────│  ┌──────────────┐   │              │   G. Meet  │
│  Consumers  │                │  │notifications │   │              └────────────┘
└─────────────┘                │  └──────────────┘   │
                               └──────────────────────┘
```

### 7.2 Technology Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| **Frontend** | React 18+ (TypeScript) | Component ecosystem, TypeScript safety |
| **Canvas** | React Flow | Purpose-built for node editors, React-native |
| **State (UI)** | Zustand | Lightweight, minimal boilerplate |
| **State (Server)** | TanStack Query | Caching, optimistic updates, auto-refetch |
| **Styling** | Tailwind CSS | Utility-first, fast iteration |
| **Build** | Vite | Fast dev server, optimized builds |
| **Backend** | FastAPI (Python) | Async, auto OpenAPI docs, Pydantic validation |
| **ORM** | SQLAlchemy 2.0 | Mature, async support, migration via Alembic |
| **Database** | PostgreSQL 15+ | JSONB support, reliability, scalability |
| **Auth** | python-jose (JWT), bcrypt, authlib (OAuth) | Standard libraries, well-maintained |
| **WebSocket** | FastAPI WebSocket (Starlette) | Built-in, no additional dependency |
| **Testing** | pytest, httpx, Vitest, Playwright | Industry standard for each layer |

### 7.3 API Requirements

All endpoints prefixed with `/api/v1/`. Full endpoint listing in design spec. Key schemas:

**Task Object**
```
{
  id: uuid,
  flow_id: uuid,
  current_state_id: uuid,
  title: string,
  description: string | null,
  assigned_to: uuid | null,
  created_by: uuid,
  priority: "low" | "medium" | "high" | "urgent",
  due_date: date | null,
  metadata: object,
  created_at: datetime,
  updated_at: datetime
}
```

**Flow Object**
```
{
  id: uuid,
  team_id: uuid,
  name: string,
  description: string | null,
  is_template: boolean,
  states: [FlowState],
  transitions: [FlowTransition],
  canvas_layout: object,
  created_by: uuid,
  created_at: datetime
}
```

**FlowState Object**
```
{
  id: uuid,
  name: string,
  shape: "rectangle" | "rounded_rectangle" | "diamond" | "parallelogram" | "circle",
  color: string (hex),
  position_x: float,
  position_y: float,
  is_start: boolean,
  is_end: boolean
}
```

**Transition Request (POST /tasks/{id}/transition)**
```
{
  to_state_id: uuid,
  comment: string | null
}
```

**Webhook Payload**
```
{
  event: string,
  timestamp: datetime,
  team_id: uuid,
  data: object (full entity)
}
Header: X-Flow-Signature: HMAC-SHA256 hash
```

Authentication: JWT Bearer token for user requests, API key via `X-API-Key` header for programmatic access.

Rate limiting: Token bucket per API key. 429 response with `Retry-After` header when exceeded.

### 7.4 Data Model

See design spec Section "Data Model" for complete entity definitions. Key relationships:

```
Team 1──N TeamMember N──1 User
Team 1──N Flow
Flow 1──N FlowState
Flow 1──N FlowTransition
FlowTransition N──1 FlowState (from) + N──1 FlowState (to)
Flow 1──N Task
Task N──1 FlowState (current)
Task N──0..1 User (assigned_to)
Task 1──N TaskHistory
Flow 1──N AssignmentRule
Team 1──N Integration
Team 1──N Webhook
User 1──N Notification
```

All IDs are UUIDs (v4). Timestamps are UTC. JSONB columns used for: canvas_layout, task metadata, rule config, integration config, webhook events, notification payload.

### 7.5 Existing Infrastructure Integration

This is a greenfield project — no existing infrastructure. The modular monolith architecture is designed so that:
- Each module can be extracted into a microservice if scaling demands it
- The public API is the integration surface — all external systems connect through it
- WebSocket connections can be migrated to a Redis pub/sub backbone for multi-server deployments

### 7.6 Offline Strategy

**MVP: Online-only with graceful degradation.**

- Task board shows cached data (TanStack Query cache) if network drops temporarily
- Edits queue locally and retry when connection restores [Inferred]
- Clear "offline" indicator in the UI when connection is lost
- No full offline mode in MVP — Flow's collaborative nature makes offline conflict resolution complex. Defer to post-MVP if user demand warrants it.

---

## 8. Platform-Specific Considerations

### 8.1 Web (Primary Platform)

- **Browser support**: Latest 2 versions of Chrome, Firefox, Safari, Edge
- **Responsive design**: Functional on tablet (1024px+), optimized for desktop (1280px+). Mobile web is view-only [Inferred].
- **PWA**: Not in MVP. Consider for post-MVP to enable mobile home screen install [Inferred].
- **Keyboard shortcuts**: Ctrl+Z (undo), Ctrl+S (save), Ctrl+K (command palette) [Inferred], Tab (navigate nodes)
- **URL structure**: Deep-linkable — every flow, board, and task has a shareable URL

### 8.2 Future Mobile (iOS/Android)

- Not in MVP scope
- Architecture decisions supporting future mobile:
  - API-first means mobile app consumes the same endpoints
  - JWT auth works natively on mobile
  - WebSocket real-time works on mobile
  - React Native or Flutter as potential frameworks [Inferred]
- Mobile would likely focus on the Task Board view (daily use), not the Flow Designer (design sessions happen on desktop)

### 8.3 Future Desktop

- Not in MVP scope
- Tauri (lightweight, Rust-based) over Electron for performance if pursued [Inferred]
- Same React SPA wrapped in a native shell
- Desktop-specific: system tray notifications, global shortcuts

---

## 9. Design and UX Guidelines

### 9.1 Design Principles

1. **Clarity over cleverness**: The flowchart metaphor should make task state obvious at a glance, not require explanation
2. **Progressive disclosure**: Simple by default (create task, drag to transition), powerful when needed (custom rules, conditions, API)
3. **Real-time confidence**: Users should trust that what they see is current — live updates, timestamps, activity indicators
4. **Process as product**: The flow itself is a first-class artifact — designing it should feel intentional and satisfying, not like configuration
5. **Low friction handoffs**: Moving a task to someone else should be as easy as dragging a card

### 9.2 Visual Design

- **Color palette**: Neutral base (grays, whites) with accent colors mapped to task states. Each flowchart shape has a default color (customizable per team). [Inferred — specific palette to be defined in UI spec]
- **Typography**: System font stack (Inter or similar sans-serif) for clean readability at all sizes [Inferred]
- **Iconography**: Minimal, functional icons (Lucide or Heroicons set) [Inferred]. Flowchart shapes are the primary visual language — icons are secondary.
- **Spacing**: 4px base grid, 8px increments. Consistent padding across cards, panels, and toolbars. [Inferred]
- **Canvas aesthetic**: Light background with subtle dot grid (like n8n), clean connection lines with slight curves

### 9.3 Interaction Patterns

- **Drag-and-drop**: Primary interaction for both flow design and task management. Smooth animations, clear drop targets, snap-back on invalid drops.
- **Side panels**: Configuration happens in slide-over panels (right side), not modals — keeps context visible
- **Toasts**: Non-blocking feedback for actions (saved, assigned, error). Auto-dismiss after 5 seconds. [Inferred]
- **Skeleton screens**: Show layout skeletons during initial data fetch, not spinners
- **Empty states**: Friendly, actionable — "No tasks yet. Create your first one." with a CTA button
- **Hover states**: Cards elevate slightly on hover. Canvas nodes highlight connection handles on hover.
- **Transitions**: 200ms ease-out for UI transitions. Cards animate smoothly between columns. [Inferred]

### 9.4 Brand Alignment

- Flow's brand centers on the idea that **work should flow, not stall**. The visual identity should feel fluid, structured, and purposeful.
- The flowchart metaphor is the brand — it should be immediately recognizable in marketing, in-app, and in the API docs.
- Avoid enterprise heaviness. The aesthetic should feel approachable for small teams while looking professional enough for growing organizations.

---

## 10. Analytics and Monitoring

### 10.1 Event Tracking

| Event | Properties | Purpose |
|-------|-----------|---------|
| `flow.created` | template_used, state_count | Understand template adoption |
| `flow.designed` | session_duration, nodes_added, edges_drawn | Measure designer engagement |
| `task.created` | flow_id, has_assignee, has_due_date | Track task creation patterns |
| `task.transitioned` | from_state, to_state, method (drag/api/slack) | Understand how work moves |
| `task.assigned` | method (manual/rule/claim/round_robin) | Measure assignment mode adoption |
| `task.claimed` | time_in_pool | Measure claim latency |
| `integration.connected` | provider | Track integration adoption |
| `api_key.generated` | scope | Measure developer adoption |
| `board.viewed` | task_count, filter_applied | Understand daily usage |
| `canvas.saved` | node_count, edge_count | Measure flow complexity |

### 10.2 Crash and Error Monitoring

- **Backend**: Structured logging (JSON) with correlation IDs per request. Sentry for exception tracking. [Inferred]
- **Frontend**: Sentry browser SDK for JavaScript errors. React error boundaries catch component crashes with recovery UI. [Inferred]
- **WebSocket**: Connection drop rate, reconnection success rate, message delivery latency
- **Alerting**: PagerDuty or similar for 5xx spike, WebSocket connection failures, database connection pool exhaustion [Inferred]

### 10.3 Performance Monitoring

- **API latency**: p50, p95, p99 per endpoint — tracked via middleware [Inferred]
- **Database query time**: Slow query log (> 100ms) [Inferred]
- **WebSocket**: Connection count, message throughput, latency percentiles
- **Frontend**: Core Web Vitals (LCP, FID, CLS) via web-vitals library [Inferred]
- **Canvas**: Frame rate during drag operations with 50+ nodes

---

## 11. Release and Rollout Strategy

### 11.1 MVP Scope (v1.0)

**In scope:**
- Email/password + Google/GitHub OAuth authentication
- Team creation, invitations, role management
- Flow designer with canvas, all 5 shape types, transitions, 3 preset templates + custom
- Task board with drag-to-transition, detail drawer, filters
- All 4 assignment modes (manual, rule-based, claim, round-robin)
- WebSocket real-time updates with polling fallback
- Slack integration (notifications + slash commands)
- Notion integration (bidirectional sync)
- Google Meet integration (lightweight — attach/auto-create links)
- Webhook system (outbound events with signed payloads)
- API key management with scoped permissions
- In-app notifications
- Auto-generated API documentation (OpenAPI/Swagger)

**Deferred to post-MVP:**
- Native mobile and desktop apps
- SSO/SAML authentication
- Email notifications and digests
- Deep calendar integration
- Billing and payments
- File attachments on tasks
- Time tracking
- Advanced analytics dashboard
- Flow versioning and rollback
- Custom fields beyond metadata JSONB
- Full offline mode

### 11.2 Phased Rollout

| Phase | Description | Duration [Inferred] |
|-------|-------------|---------|
| **Alpha** | Internal testing, core team only | 2-3 weeks |
| **Closed Beta** | 10-20 invited small teams, feedback collection | 4-6 weeks |
| **Open Beta** | Public signup, feature flag for experimental features | 4-6 weeks |
| **GA (v1.0)** | Production launch, all MVP features stable | — |

Feature flags for:
- New integration providers (enable per team during testing)
- UI experiments (canvas layout algorithms, card designs)
- Performance features (virtual scrolling threshold)

### 11.3 Web Deployment

- **Hosting**: Cloud provider (AWS/GCP/Fly.io) [Inferred] — containerized with Docker
- **CI/CD**: GitHub Actions → build → test → deploy [Inferred]
- **Frontend**: Static build deployed to CDN (Cloudflare/Vercel) [Inferred]
- **Backend**: Dockerized FastAPI behind reverse proxy (Nginx/Caddy) [Inferred]
- **Database**: Managed PostgreSQL (RDS/Cloud SQL/Supabase) [Inferred]
- **Domain**: Custom domain with SSL via Let's Encrypt or cloud provider [Inferred]

---

## 12. Dependencies and Risks

### 12.1 External Dependencies

| Dependency | Purpose | Risk Level |
|-----------|---------|-----------|
| React Flow | Canvas/node editor | Medium — core to UX, no easy replacement. Well-maintained open source. |
| Slack API | Slack integration | Low — stable, well-documented API |
| Notion API | Notion integration | Medium — API is newer, rate limits can be restrictive |
| Google Meet API | Meet link creation | Low — lightweight usage, well-documented |
| PostgreSQL | Primary database | Low — industry standard, multiple hosting options |
| OAuth providers (Google, GitHub) | Social login | Low — standard OAuth 2.0, well-supported |

### 12.2 Risks and Mitigations

| Risk | Impact | Likelihood | Mitigation |
|------|--------|-----------|-----------|
| React Flow doesn't support custom shapes well enough | High — flowchart shapes are core to the product | Low — custom nodes are a documented React Flow feature | Prototype custom shape rendering in week 1 of development |
| WebSocket scaling under load | Medium — affects real-time experience | Medium — single-server MVP is fine, multi-server needs work | Design connection manager with Redis pub/sub extraction path. Polling fallback ensures functionality. |
| Notion API rate limits block bidirectional sync | Medium — sync delays frustrate users | Medium — Notion API has 3 req/sec limit | Queue sync operations, batch where possible, show sync status to users |
| Scope creep from "all of the above" decisions | High — delays launch | High — broad feature set for MVP | Strict MVP boundary defined in Section 11.1. Features deferred to post-MVP are non-negotiable for v1.0. |
| Complex assignment rules create unexpected behavior | Medium — tasks route to wrong people | Medium — rule interactions are inherently complex | Priority ordering with clear rule evaluation logs in task history. "Dry run" mode for testing rules before enabling. [Inferred] |
| Canvas performance with large flows (100+ nodes) | Medium — UX degradation | Low — most small teams won't hit this | Virtual rendering (React Flow supports this), auto-layout, performance testing with large flows |

### 12.3 Open Questions

1. **Billing model**: Freemium? Per-seat pricing? Usage-based? — Deferred from MVP but architecture should not preclude any model.
2. **Data residency**: Any requirements for where data is stored geographically? Relevant for EU teams and GDPR.
3. **Branding/identity**: Logo, color palette, and visual identity need to be defined before UI implementation begins.
4. **Email service**: Which provider for transactional emails (invites, password reset)? — SendGrid, Resend, or similar. [Inferred: Resend for simplicity]
5. **Auto-save vs. manual save**: Should the flow designer auto-save, or require explicit save? Current spec says both (auto-save after 30s + save button). Confirm this is the desired behavior.
6. **Task comments**: The detail drawer mentions comments, but there is no Comment entity in the data model. Add a `TaskComment` table (id, task_id, user_id, content, created_at)?
7. **Search**: Global search across tasks, flows, and team members? Not in current spec. Determine if MVP-critical.

---

## 13. Appendix

### 13.1 Glossary

| Term | Definition |
|------|-----------|
| **Flow** | A visual pipeline defining how tasks move through states. The core organizational unit in Flow. |
| **State** | A stage in a flow, represented as a flowchart shape (e.g., "In Progress" as a rectangle). |
| **Transition** | A connection between two states defining a valid path for tasks to move. |
| **Task** | A unit of work that moves through a flow's states. |
| **Canvas** | The visual editor where flows are designed using drag-and-drop nodes and edges. |
| **Board** | The Kanban-style daily view where team members manage tasks. |
| **Claim** | A team member self-assigning an unassigned task from a pool. |
| **Round-robin** | Automatic assignment that distributes tasks evenly across eligible members. |
| **Webhook** | An HTTP callback triggered by events in Flow, used for external integrations. |
| **Decision point** | A diamond-shaped state where tasks can branch based on conditions or user choice. |

### 13.2 References

- Design Specification: `docs/superpowers/specs/2026-04-01-flow-design.md`
- n8n (UI inspiration): Node-based workflow automation tool
- React Flow: Node-based UI library for React

### 13.3 Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-04-01 | Brainstorming session | Initial PRD |
