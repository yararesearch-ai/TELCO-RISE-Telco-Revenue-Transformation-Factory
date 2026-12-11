# **Recommended folder structure for vibe coding with AI coding agents**

If you're building a serious software product using coding agents such as **Claude Code, Cursor, Antigravity, GitHub Copilot, OpenAI Codex, or Gemini CLI**, I recommend adopting an **AI-Agent-First Project Structure** rather than a traditional software development folder structure.

The fundamental principle is:

> Your repository should function as the operating environment for your coding agents. It must tell them what to build, why to build it, how to build it, what rules to follow, how to test their work, and how to verify that they haven't broken anything.

I would design the structure around six principles:

1. **Context engineering:** Give agents the right context without overwhelming them.
2. **Specification-driven development:** Requirements and architecture should exist before implementation.
3. **Agent interoperability:** Multiple coding agents should understand the same project.
4. **Task-oriented execution:** Agents should be able to pick up independent tasks.
5. **Quality gates:** Every implementation must have automated verification.
6. **Knowledge preservation:** Decisions, discoveries and lessons should survive context-window resets.

## **1. My recommended folder structure**

I recommend this structure for a medium-to-large product, especially when you switch between coding agents or use multiple agents working on different modules.

**my-product/**

Recommended

AI-native, spec-driven, multi-agent-ready repository

```
my-product/
│
├── AGENTS.md
├── CLAUDE.md
├── GEMINI.md
├── README.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── Makefile
├── .gitignore
├── .env.example
│
├── .agents/
│   ├── rules/
│   ├── skills/
│   ├── workflows/
│   └── templates/
│
├── .claude/
│   ├── rules/
│   ├── skills/
│   ├── agents/
│   ├── hooks/
│   └── settings.json
│
├── .cursor/
│   └── rules/
│
├── .github/
│   ├── workflows/
│   ├── instructions/
│   └── ISSUE_TEMPLATE/
│
├── .vscode/
│   ├── extensions.json
│   └── settings.json
│
├── product/
│   ├── VISION.md
│   ├── PRD.md
│   ├── ROADMAP.md
│   ├── PERSONAS.md
│   ├── USE_CASES.md
│   └── RELEASE_PLAN.md
│
├── specs/
│   ├── README.md
│   ├── 001-foundation/
│   │   ├── spec.md
│   │   ├── design.md
│   │   ├── tasks.md
│   │   └── acceptance.md
│   ├── 002-authentication/
│   │   ├── spec.md
│   │   ├── design.md
│   │   ├── tasks.md
│   │   └── acceptance.md
│   └── 003-dashboard/
│       ├── spec.md
│       ├── design.md
│       ├── tasks.md
│       └── acceptance.md
│
├── docs/
│   ├── architecture/
│   │   ├── SYSTEM_OVERVIEW.md
│   │   ├── COMPONENTS.md
│   │   ├── DATA_MODEL.md
│   │   ├── API_DESIGN.md
│   │   └── SECURITY.md
│   ├── decisions/
│   │   ├── ADR-001-technology-stack.md
│   │   └── ADR-002-database.md
│   ├── diagrams/
│   ├── guides/
│   ├── references/
│   └── GLOSSARY.md
│
├── apps/
│   ├── web/
│   ├── api/
│   ├── admin/
│   └── desktop/
│
├── packages/
│   ├── shared/
│   ├── types/
│   ├── ui/
│   ├── config/
│   └── sdk/
│
├── infrastructure/
│   ├── database/
│   ├── deployment/
│   ├── monitoring/
│   └── scripts/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   ├── performance/
│   ├── security/
│   └── fixtures/
│
├── evals/
│   ├── test-cases/
│   ├── regression/
│   └── quality/
│
├── scripts/
│   ├── setup.sh
│   ├── validate.sh
│   ├── check-agent-context.sh
│   └── generate-docs.sh
│
├── .project/
│   ├── CURRENT_STATE.md
│   ├── SESSION_HANDOFF.md
│   ├── BACKLOG.md
│   ├── KNOWN_ISSUES.md
│   └── CHANGE_LOG.md
│
└── .agent-runtime/
    ├── plans/
    ├── reports/
    ├── scratch/
    └── logs/
```

Conceptual structure. Include apps and packages based on your actual architecture; don't create empty folders just to follow the template.

## **2. Understand the purpose of each layer**

This is the most important part. Don't just create folders; give every folder a clear responsibility.

| Layer             | Responsibility                                  |
| ----------------- | ----------------------------------------------- |
| `.agents/`        | Shared agent capabilities, skills and workflows |
| `.claude/`        | Claude-specific configuration                   |
| `.cursor/`        | Cursor-specific rules                           |
| `product/`        | Business vision and product requirements        |
| `specs/`          | Feature-by-feature implementation contracts     |
| `docs/`           | Technical knowledge and architectural decisions |
| `apps/`           | Actual applications                             |
| `packages/`       | Reusable libraries and shared components        |
| `tests/`          | Software verification                           |
| `evals/`          | AI and agent quality evaluation                 |
| `.project/`       | Current project state and handover              |
| `.agent-runtime/` | Temporary agent execution artifacts             |

### **A. Agent instruction layer**

This is the brain of your coding environment.

I strongly recommend having one canonical `AGENTS.md` file containing common project instructions.

Then use lightweight adapters:

| Coding agent       | Recommended configuration                            |
| ------------------ | ---------------------------------------------------- |
| OpenAI Codex       | `AGENTS.md`                                          |
| Cursor             | `AGENTS.md` + `.cursor/rules/`                       |
| Claude Code        | `CLAUDE.md` importing `AGENTS.md` + `.claude/rules/` |
| Google Antigravity | `GEMINI.md` + `.agents/rules/`                       |
| GitHub Copilot     | `AGENTS.md` + `.github/instructions/`                |

Compatibility and instruction discovery can differ between versions, so verify each tool's native configuration rather than assuming every tool reads every file.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://opensource.adobe.com\&sz=32)

Repository Harnesses for AI Coding Agents+2



**What should AGENTS.md contain?**

- Project overview.
- Technology stack.
- Folder structure.
- Coding conventions.
- Architecture constraints.
- Build, test and run commands.
- Security requirements.
- Database and API conventions.
- What agents must not change without approval.
- Definition of done.

Keep it concise. Don't put your entire product documentation inside it.

Example:

```
# AGENTS.md

## Project
Product: My Product
Architecture: Modular Monolith
Package Manager: pnpm

## Core Rules
- Read product/PRD.md before implementing features.
- Read docs/architecture/SYSTEM_OVERVIEW.md.
- Follow existing architectural patterns.
- Never introduce dependencies without justification.
- Never hardcode secrets.
- Never modify database schema without a migration.
- Never remove existing functionality without approval.

## Development Workflow
1. Understand the requirement.
2. Read the relevant specification.
3. Prepare an implementation plan.
4. Implement in small increments.
5. Write or update tests.
6. Run lint, typecheck and tests.
7. Review the Git diff.
8. Update documentation.

## Definition of Done
- Acceptance criteria satisfied.
- Tests passing.
- No new lint errors.
- No exposed secrets.
- Documentation updated.
```

### **B. Product specification layer**

Keep business requirements separate from implementation instructions.

For example:

- `VISION.md`: Why are we building this?
- `PRD.md`: What are we building?
- `ROADMAP.md`: What comes next?
- `PERSONAS.md`: Who will use it?
- `USE_CASES.md`: What problems does it solve?

This prevents a coding agent from making product decisions simply because a particular implementation is easier.

### **C. Feature specification layer**

This is where I would invest the most effort.

Every meaningful feature gets its own folder.

Example:

```
specs/
└── 004-payment-management/
    ├── spec.md
    ├── design.md
    ├── tasks.md
    └── acceptance.md
```

Each document serves a different purpose:

| Document        | What it answers                       |
| --------------- | ------------------------------------- |
| `spec.md`       | What needs to be built and why?       |
| `design.md`     | How should it be implemented?         |
| `tasks.md`      | What individual tasks need execution? |
| `acceptance.md` | How do we know it works?              |

This is essentially Spec-Driven Development. You can also look at [GitHub Spec Kit](https://github.com/github/spec-kit?utm_source=chatgpt.com) for a practical implementation of this methodology.

## **3. The most important addition: Agent Skills**

I would not put every instruction into `AGENTS.md`.

Instead, create reusable skills that agents can load when needed.

For example:

```
.agents/
├── rules/
│   ├── coding-standards.md
│   ├── architecture-rules.md
│   ├── security-rules.md
│   └── testing-rules.md
│
├── skills/
│   ├── product-discovery/
│   │   └── SKILL.md
│   ├── requirements-analysis/
│   │   └── SKILL.md
│   ├── architecture-design/
│   │   └── SKILL.md
│   ├── frontend-development/
│   │   └── SKILL.md
│   ├── backend-development/
│   │   └── SKILL.md
│   ├── database-engineering/
│   │   └── SKILL.md
│   ├── api-development/
│   │   └── SKILL.md
│   ├── test-engineering/
│   │   └── SKILL.md
│   ├── code-review/
│   │   └── SKILL.md
│   ├── security-audit/
│   │   └── SKILL.md
│   └── release-management/
│       └── SKILL.md
│
├── workflows/
│   ├── new-feature.md
│   ├── bug-fix.md
│   ├── refactoring.md
│   ├── code-review.md
│   └── release.md
│
└── templates/
    ├── feature-spec.md
    ├── implementation-plan.md
    ├── bug-report.md
    └── adr-template.md
```

**Why skills instead of huge instruction files?**

Imagine asking an agent:

"Build a new authentication module."

It should load:

- Authentication requirements.
- Security engineering skill.
- Backend development skill.
- Database engineering skill.
- Testing skill.

It shouldn't need to load frontend animation guidelines, deployment procedures or unrelated domain knowledge.

This is called progressive disclosure of context.

You can use the open [Agent Skills specification](https://agentskills.io/?utm_source=chatgpt.com) and adapt the skill files to your preferred coding agent.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://agentskills.codes\&sz=32)

Agent Skills+1



## **4. Project memory: prevent agents from forgetting**

One of the biggest problems with vibe coding is context loss.

You start building something, switch agents, open a new session, and the new agent doesn't know:

- What has already been implemented?
- What is currently broken?
- Which architectural decisions have been made?
- What was the previous agent working on?
- What should happen next?

I recommend maintaining a project state directory.

```
.project/
├── CURRENT_STATE.md
├── SESSION_HANDOFF.md
├── BACKLOG.md
├── KNOWN_ISSUES.md
├── CHANGE_LOG.md
└── ACTIVE_FEATURE.md
```

Responsibilities:

| File                 | Purpose                                 |
| -------------------- | --------------------------------------- |
| `CURRENT_STATE.md`   | Current overall implementation status   |
| `SESSION_HANDOFF.md` | Instructions for the next agent/session |
| `BACKLOG.md`         | Remaining work                          |
| `KNOWN_ISSUES.md`    | Known bugs and limitations              |
| `CHANGE_LOG.md`      | Significant implementation changes      |
| `ACTIVE_FEATURE.md`  | Feature currently being developed       |

Example `SESSION_HANDOFF.md`:

```
# Session Handoff

## Current Feature
Authentication Module

## Completed
- User registration
- Login API
- Password hashing

## In Progress
- Refresh token implementation

## Outstanding
- Token rotation
- Logout endpoint
- Integration tests

## Important Decisions
- Using JWT access tokens.
- Refresh tokens stored securely.
- Authentication logic belongs in the auth module.

## Next Action
Complete refresh token rotation and add integration tests.

## Verification
- Unit tests: Passing
- Integration tests: Pending
- Typecheck: Passing
```

**Important:** Treat these as maintained project artifacts, not automatic truth. The agent should update them at meaningful milestones and verify their contents against the codebase.

## **5. Application structure: organize by business capability**

Inside `apps/api` and `apps/web`, I recommend organizing code by feature or domain rather than creating giant folders containing every controller, service and component.

For example:

```
apps/
├── api/
│   └── src/
│       ├── modules/
│       │   ├── authentication/
│       │   │   ├── controllers/
│       │   │   ├── services/
│       │   │   ├── repositories/
│       │   │   ├── schemas/
│       │   │   ├── types/
│       │   │   └── tests/
│       │   │
│       │   ├── users/
│       │   ├── billing/
│       │   ├── notifications/
│       │   └── reporting/
│       │
│       ├── common/
│       ├── config/
│       ├── middleware/
│       └── main.ts
│
└── web/
    └── src/
        ├── features/
        │   ├── authentication/
        │   ├── dashboard/
        │   ├── billing/
        │   └── reporting/
        │
        ├── components/
        ├── layouts/
        ├── hooks/
        ├── services/
        ├── stores/
        ├── routes/
        ├── styles/
        └── main.ts
```

The key principle:

**One business capability = one relatively independent module.**

This is particularly helpful when you ask different agents to work on different features simultaneously.

## **6. Testing and evaluation layer**

Don't treat testing as something to do at the end.

In an AI-generated codebase, verification is essential because code that compiles isn't necessarily correct.

I would have two separate layers:

**Software testing**

```
tests/
├── unit/
├── integration/
├── e2e/
├── performance/
├── security/
└── fixtures/
```

Verifies whether the application behaves correctly.

**Agent and AI evaluation**

```
evals/
├── test-cases/
├── regression/
├── quality/
├── benchmarks/
└── results/
```

Verifies whether AI-generated functionality and agent workflows meet expected quality.

For example, if your application includes an AI agent:

- Does it select the correct tools?
- Does it produce the expected output?
- Does it handle malformed inputs?
- Does it respect permission boundaries?
- Does it recover from tool failures?
- Does it stay within cost and latency limits?

These deserve evaluation cases, not just conventional unit tests.

## **7. Architecture decisions: never let agents repeatedly reinvent decisions**

Use Architecture Decision Records (ADRs).

```
docs/
└── decisions/
    ├── ADR-001-frontend-framework.md
    ├── ADR-002-backend-framework.md
    ├── ADR-003-database-selection.md
    ├── ADR-004-authentication-strategy.md
    └── ADR-005-deployment-architecture.md
```

Each ADR should capture:

1. Context.
2. Problem.
3. Options considered.
4. Decision.
5. Consequences.
6. Status.

For instance, if you decide to use PostgreSQL instead of MongoDB, document the reasoning. The next coding agent should not reopen that decision without a genuine reason.

## **8. The actual workflow I recommend**

The folder structure is only half the solution. You also need a consistent execution lifecycle.

## **AI-native development lifecycle**

1. **Product discovery**

   Capture the problem, users, business outcomes and constraints.

   product/
2. **Requirements and specifications**

   Create feature specs, user stories and acceptance criteria.

   specs/
3. **Architecture and planning**

   Design components, interfaces, data models and implementation tasks.

   docs/architecture/
4. **Task decomposition**

   Break features into small, independent and testable tasks.

   specs/\*/tasks.md
5. **Agent implementation**

   Delegate work to specialized agents with scoped access and clear responsibilities.

   apps/ + packages/
6. **Verification**

   Run tests, type checking, linting, security checks and evaluations.

   tests/ + evals/
7. **Review and integration**

   Review diffs, resolve conflicts and approve changes.

   Git + CI
8. **Knowledge update and handoff**

   Update project status, decisions, backlog and session handoff.

   .project/

### **Suggested agent roles**

You don't necessarily need to create separate agents for every role. These are responsibilities that can be assigned to different agents or sessions.

| Agent              | Responsibility                                  |
| ------------------ | ----------------------------------------------- |
| Product Analyst    | Requirements, user stories, acceptance criteria |
| Solution Architect | Architecture, design and technical decisions    |
| UI/UX Engineer     | Design system, components and UX                |
| Backend Engineer   | APIs, business logic and integrations           |
| Frontend Engineer  | UI implementation                               |
| Database Engineer  | Schema, migrations and optimization             |
| QA Engineer        | Tests and regression                            |
| Security Reviewer  | Vulnerability and security checks               |
| Code Reviewer      | Code quality and architecture compliance        |

For parallel execution, define ownership boundaries. For example, two agents should not independently modify the same database schema or shared API contract.

## **9. Five rules that will make a massive difference**

These are my non-negotiables for an AI-driven development repository.

| Rule                       | Why it matters                                       |
| -------------------------- | ---------------------------------------------------- |
| One source of truth        | Avoid conflicting instructions across coding agents. |
| Spec before implementation | Prevent agents from inventing requirements.          |
| Small tasks                | Reduce context loss and implementation errors.       |
| Test before completion     | Prevent broken AI-generated code from accumulating.  |
| Maintain project state     | Make switching agents and sessions seamless.         |

I would also add these safeguards:

- Never allow agents to silently change architecture.
- Never allow agents to delete existing functionality just to make tests pass.
- Never commit secrets, local environment files or credentials.
- Require human approval for destructive database operations and production deployment.
- Use Git branches or worktrees for parallel agents.
- Keep generated files and temporary agent reports out of your production source directories.

## **10. Start small, then evolve**

Don't implement the entire structure on day one.

I recommend three maturity levels:

Level 1

**Minimum viable vibe-coding setup**

```
project/
├── AGENTS.md
├── README.md
├── product/
├── specs/
├── docs/
├── src/
├── tests/
└── .project/
```

Perfect for starting a new product with one coding agent.

Level 2

**Multi-agent development setup**

Add:

```
.agents/
.claude/
.cursor/
.github/
evals/
scripts/
```

For multiple agents, reusable skills, workflows and automated verification.

Level 3

**Production-grade AI engineering setup**

Add:

```
infrastructure/
packages/
.agent-runtime/
monitoring/
deployment/
```

For larger products, multiple applications, parallel development, CI/CD and controlled agent execution.

## **11. References worth studying**

These are useful starting points for building your own standard:

1. [Agentic Repo Template](https://github.com/swimmesberger/agentic-repo-template?utm_source=chatgpt.com) — A particularly relevant example of a multi-agent repository.
2. [AGENTS.md](https://agents.md/?utm_source=chatgpt.com) — Shared project instructions for coding agents.
3. [Agent Skills](https://agentskills.io/?utm_source=chatgpt.com) — Reusable agent capabilities.
4. [GitHub Spec Kit](https://github.com/github/spec-kit?utm_source=chatgpt.com) — Spec-driven development.
5. [Adobe AI Repo Harness Guide](https://opensource.adobe.com/ai-repo-harness-guide/?utm_source=chatgpt.com) — Repository-level agent harness architecture.

## **My final recommendation: create a reusable Vibe Coding Starter Kit**

Given the number of different AI coding tools and agent frameworks you may use, I would go one step further.

Build a reusable repository template that you can clone whenever you start a new product.

Call it something like:

**AI Engineering Project Blueprint (AEPB)**

Its purpose would be to standardize how you build software using coding agents.

I would include:

- Universal project structure.
- Cross-agent instruction system.
- Agent skills library.
- Product discovery templates.
- PRD and feature specification templates.
- Architecture and ADR templates.
- Agent task execution workflows.
- Session handoff and project memory.
- Testing and evaluation framework.
- Git branching and multi-agent collaboration guidelines.
- Automated repository validation.

The idea is that you should never have to explain your development methodology to Claude Code, Cursor, Antigravity or Codex every time you start a new project.

**One blueprint. Any technology stack. Any coding agent. Any product.**

This could also become the foundation for your broader agentic project-generator idea: eventually, a CLI that creates a fully configured project from a product description and selected technology stack.