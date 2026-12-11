# TELCO RISE - Telco Revenue Transformation Factory

**A flagship AI-led Salesforce Revenue Cloud transformation offering for telecommunications customers**

> **Don't just migrate your Salesforce CPQ. Modernise how your telecommunications business designs, sells, prices, fulfils, bills and grows revenue - without putting existing revenue at risk.**

**Product positioning:** An AI-powered transformation factory for the telecommunications revenue lifecycle.

**Tagline:** From legacy revenue systems to intelligent revenue operations.

---

## Executive summary

Build **TELCO RISE** (Telco Revenue Transformation Factory) - an AI-assisted, metadata-driven migration and transformation platform that helps telecommunications companies understand their existing Salesforce estate, design their future Revenue Cloud architecture, migrate incrementally, validate business continuity, and unlock new revenue models.

The proposition should work for both business and technology stakeholders:

- **Business Transformation Studio:** CIOs, CTOs, Chief Digital Officers, CFOs, Chief Commercial Officers, Sales Operations, Product Managers and Revenue Operations.
- **Engineering Migration Studio:** Salesforce architects, developers, integration teams, data engineers, testers, DevOps and operations teams.

Both experiences should use the same underlying migration intelligence.

The platform should be positioned not merely as a CPQ-to-Revenue-Cloud migration utility, but as a way to discover why a customer should move, quantify the value, prove the migration on a small scale, and then transform the commercial operating model.

---

# 1. Salesforce Revenue Cloud Foundations: what it gives us

Repository: [SalesforceLabs/revenue-cloud-foundations](https://github.com/SalesforceLabs/revenue-cloud-foundations)

The repository is an interesting foundation because it is more than a sample Salesforce application. It provides a launchpad of Revenue Cloud implementation knowledge and engineering assets, including:

- Revenue Cloud skills and implementation patterns for coding agents.
- Salesforce documentation, metadata, API references and data-model diagrams.
- Product catalog and constraint-model examples.
- Pricing procedures, expression sets and decision tables.
- Quote configuration, ramped quotes, approvals and negotiation rounds.
- Billing, usage, rate management and consumption.
- Dynamic Revenue Orchestrator (DRO) and fulfillment.
- Asset lifecycle, amendments, cancellations and renewals.
- Contracts, document generation and data migration plans.
- Apex, LWC and deployment automation.
- Example transaction datasets and validation tools.

It supports coding agents such as Cursor, Claude Code, Codex and GitHub Copilot, making it suitable for an agent-assisted engineering factory.

**Important distinction:** The repository is a Revenue Cloud Foundations launchpad, not a complete telco migration product. Extend it with telecommunications-specific intelligence, discovery, migration orchestration, transformation patterns and validation.

---

# 2. Product vision: one factory, six transformation studios

The platform should be structured around six studios. These are not six independent tools; they share a customer-specific knowledge base, migration graph, rules engine and execution framework.

```mermaid
flowchart TB
    TRF["TELCO RISE - Telco Revenue Transformation Factory"]
    TRF --> D["1. Estate Discovery Studio (RISE Discover)"]
    TRF --> V["2. Business Value Studio (RISE Value)"]
    TRF --> A["3. Architecture Studio (RISE Architect)"]
    TRF --> M["4. Migration Factory (RISE Migrate)"]
    TRF --> Q["5. Assurance Studio (RISE Assure)"]
    TRF --> I["6. Revenue Innovation Studio (RISE Innovate)"]

    D --> K["Shared customer-specific knowledge base"]
    V --> K
    A --> K
    M --> K
    Q --> K
    I --> K

    K --> G["Migration graph, rules engine and execution framework"]
```

## 2.1 Estate Discovery Studio (RISE Discover)

Understand the existing Salesforce estate.

## 2.2 Business Value Studio (RISE Value)

Find transformation opportunities, quantify value and build the business case.

## 2.3 Architecture Studio (RISE Architect)

Design the target Revenue Cloud architecture and integration boundaries.

## 2.4 Migration Factory (RISE Migrate)

Automate data, configuration, integration and code migration.

## 2.5 Assurance Studio (RISE Assure)

Prove functional, operational and financial correctness.

## 2.6 Revenue Innovation Studio (RISE Innovate)

Unlock new revenue models, channels and AI-enabled operations.

---

# 3. Studio 1 - Estate Discovery Studio

**This should be the first capability to build and the first customer-acquisition weapon.**

The customer provides read-only access to its Salesforce metadata (with PII/commercial payload redaction and customer-isolated execution). The platform shows what exists, what it costs to maintain, what can move to Revenue Cloud, what should be redesigned, and what the migration could look like.

## 3.1 Discovery scope

| Discovery area | What to analyse |
|---|---|
| Salesforce CPQ | Products, bundles, options, features, product/price rules, discount schedules, Summary Variables, Twin Fields, QCP (Quote Calculator Plugin) JS scripts, Advanced Approvals |
| Salesforce Industries / Comms Cloud | Existing Vlocity EPC catalogues, Omniscripts, Integration Procedures and OM decomposition rules, where present |
| Salesforce Billing | Billing schedules, invoice generation, payment and tax integrations |
| Sales Cloud | Opportunities, quotes, accounts, contracts |
| Service Cloud | Customer service processes, cases, order-related workflows |
| Custom development | Apex, triggers, LWC, Visualforce, Flows |
| Data model | Custom objects, fields, relationships, historical records |
| Integrations | MuleSoft, SAP, ERP, billing, provisioning, APIs |
| Automation | Scheduled jobs, platform events, flows, asynchronous processing |
| Security | Permission sets, profiles, sharing, sensitive data |
| Analytics | Reports, dashboards, custom reporting pipelines |

## 3.2 Salesforce Estate Intelligence Engine

Do not stop at generating a metadata inventory. For every discovered component, calculate or infer:

- Business capability supported.
- Technical dependency.
- Usage and operational relevance, where measurable.
- Complexity score.
- Revenue criticality.
- Migration relevance.
- Replacement opportunity.
- Target Revenue Cloud capability.
- Recommended action.

Example discovery inventory (illustrative only):

| Metric | Example count |
|---|---:|
| Products | 420 |
| Price rules | 85 |
| Bundles | 36 |
| Flows | 125 |
| Apex classes | 64 |
| Integrations | 28 |

Illustrative migration disposition:

| Disposition | Example share |
|---|---:|
| Migrate with minimal changes | 45% |
| Redesign for Revenue Cloud | 30% |
| Retire or consolidate | 15% |
| Keep temporarily | 10% |

These are sample numbers, not benchmarks or actual customer findings.

## 3.3 Dependency Graph

Visualise the existing Salesforce implementation as an interactive graph.

Example dependency chain:

```mermaid
flowchart LR
    PB["Product Bundle"] --> PR["Product Rule"]
    PR --> PRICE["Price Rule"]
    PRICE --> QL["Quote Line"]
    QL --> O["Order"]
    O --> C["Contract"]
    C --> AS["Asset"]
    AS --> INV["Invoice"]
```

The graph should identify:

- Dependencies that must be migrated together.
- Components that can be replaced with native capabilities.
- Customisations that can be retired.
- Integrations that need redesign.
- Components with no clear future-state equivalent.

**Business value:** A fact-based migration assessment before committing to a large transformation programme.

**Technical value:** A component-level migration backlog rather than manually analysing thousands of metadata records.

---

# 4. Studio 2 - Business Value Studio

A telecom company does not buy Revenue Cloud simply because its underlying data model is better. It buys it because it wants to launch products faster, increase deal conversion, improve margins and simplify revenue operations.

The platform should translate technical findings into business outcomes.

## 4.1 Telco business transformation scenarios

| Business area | Current challenge | Revenue Cloud opportunity |
|---|---|---|
| Product management | Fragmented product catalogues | Unified commercial product catalog |
| B2B sales | Complex enterprise quoting | Guided configuration and pricing |
| CPQ | Hundreds of custom pricing rules | Standardised pricing procedures |
| Discount management | Manual discount approvals | Policy-driven approvals |
| Contract management | Disconnected commercial terms | Contract and order alignment |
| Order management | Manual order handoffs | Automated order decomposition and orchestration |
| Billing | Reconciliation between systems | Improved commercial-to-billing consistency |
| Renewals | Spreadsheet-driven renewals | Asset lifecycle and renewal automation |
| Cross-selling | Limited product visibility | Contextual product recommendations |
| Partner sales | Different pricing and catalogues | Common commercial engine across channels |
| Usage monetisation | Difficult to introduce new pricing | Consumption and rate-based commercial models |
| Revenue assurance | Quote/order/invoice discrepancies | End-to-end financial reconciliation |

## 4.2 Interactive ROI calculator

Allow customers to enter current business parameters:

- Number of products and product variants.
- Average enterprise quote turnaround.
- Number of manual approvals.
- Number of pricing exceptions.
- Average order fallout.
- Renewal processing effort.
- Revenue leakage estimates.
- Annual Salesforce maintenance costs.
- Number of sales and operations users.

Explore three scenarios:

1. **Minimal migration:** Preserve existing commercial processes.
2. **Selective transformation:** Rationalise the catalogue and pricing.
3. **Business reinvention:** Introduce new digital and consumption-based models.

Outputs:

- Estimated implementation investment.
- Estimated migration duration.
- Potential operational savings.
- Potential revenue opportunities.
- Payback period.
- Key assumptions and confidence levels.

Never present AI-generated ROI as a guaranteed saving. Every assumption should be editable and traceable.

## 4.3 Executive value demonstration

Example proposition:

> “Your current enterprise connectivity quoting process takes five days. Here is how we can redesign it to target same-day quoting using Revenue Cloud, guided selling, reusable product configurations and automated approvals.”

That is a stronger conversation than presenting an object-mapping spreadsheet.

---

# 5. Studio 3 - Architecture Studio

Create a telecommunications-specific target architecture generator. The customer provides its current Salesforce architecture, integration landscape, commercial products and business processes. The studio generates a proposed future-state architecture.

## 5.1 Reference architecture

```mermaid
flowchart TB
    subgraph CHANNELS["Engagement and Sales Channels"]
        CH1["Enterprise Sales"]
        CH2["Partner Portal"]
        CH3["Digital Commerce"]
        CH4["APIs"]
        CH5["Customer Service"]
    end

    subgraph RC["Salesforce Revenue Cloud - Commercial Revenue Layer"]
        RC1["Product Catalog"]
        RC2["Configuration"]
        RC3["Pricing"]
        RC4["Quoting"]
        RC5["Contracts"]
        RC6["Orders"]
        RC7["Assets"]
        RC8["Billing"]
        RC9["Usage"]
    end

    subgraph INT["Integration and Orchestration"]
        I1["MuleSoft"]
        I2["TM Forum Open APIs"]
        I3["Event Backbone"]
        I4["API Gateway"]
    end

    subgraph BSSOSS["Telecommunications BSS / OSS"]
        B1["CRM / Customer Management"]
        B2["Product Inventory"]
        B3["Order Management"]
        B4["Service Orchestration"]
        B5["Resource Inventory"]
        B6["Charging and Rating"]
        B7["Billing and Invoicing"]
        B8["Network Provisioning"]
    end

    CHANNELS --> RC
    RC <--> INT
    INT <--> BSSOSS
```

**Architectural principle:** Revenue Cloud should become the commercial revenue orchestration layer, not necessarily the replacement for the operator's entire BSS stack.

Do not replace a mature charging, mediation, network inventory or provisioning platform simply because Revenue Cloud has billing and orchestration capabilities. Use the appropriate systems for their strengths and establish clear ownership of commercial and technical data.

## 5.2 Architecture scenarios

1. Salesforce CPQ + Salesforce Billing → Revenue Cloud.
2. Salesforce CPQ + external billing platform → Revenue Cloud with external billing.
3. Salesforce Sales Cloud + custom CPQ → Revenue Cloud.
4. Salesforce CPQ + MuleSoft + SAP → Revenue Cloud integrated with SAP.
5. Multiple Salesforce orgs → consolidated or federated Revenue Cloud architecture.
6. Multiple country-specific catalogues → global and local product governance.
7. B2B Salesforce CRM + external telecom BSS → Revenue Cloud commercial layer.
8. Legacy CRM/CPQ + multiple ERP and billing platforms → phased transformation.

## 5.3 Automatically generated architecture artefacts

- Current-state architecture.
- Target-state architecture.
- Integration catalogue.
- API contract inventory.
- TM Forum API mapping.
- Data ownership matrix.
- Sequence diagrams.
- Security and access model.
- Deployment architecture.
- Architecture decision records.

Make TM Forum Open API alignment a first-class feature. It gives Telecom customers a familiar language for integration and BSS/OSS interoperability.

## 5.4 TM Forum ODA Boundary & Platform Decision Gate

Establish explicit TM Forum SID (`Product Offering ↔ CFS ↔ RFS`) and Open API ownership between Salesforce Revenue Cloud and the operator's OSS/BSS stack:

| Layer | System Owner | TM Forum Open APIs |
|---|---|---|
| **Commercial Layer** *(Product Offering)* | **Salesforce Revenue Cloud** | `TMF620` (Catalog), `TMF679` (Product Qualification), `TMF648` (Quote), `TMF651` (Agreement), `TMF622` (Product Order), `TMF637` (Product Inventory) |
| **Technical & Charging Layer** *(CFS / RFS / Usage)* | **Operator OSS / Billing** *(via DRO + MuleSoft)* | `TMF645` (Service Qualification), `TMF641` (Service Order), `TMF638` / `TMF639` (Service & Resource Inventory), `TMF635` (Usage), `TMF678` (Bill) |

**Core Revenue Cloud vs. Salesforce Communications Cloud:**
- Target **Core Revenue Cloud (RLM + DRO)** when modernising B2B/enterprise Salesforce CPQ estates onto core platform primitives (PCM, Pricing Procedures, Context Service) alongside existing OSS/BSS fulfillment.
- Coexist with or retain **Salesforce Communications Cloud (Industries EPC/OM)** where the operator already operates a mature TMF-native B2C/converged Vlocity stack and wants phased commercial consolidation rather than wholesale re-platforming.

---

# 6. Studio 4 - AI Migration Factory

This is the heart of the product. Automate repetitive engineering work while retaining architects and business owners as decision-makers.

Divide migration into ten specialised capabilities.

## 6.1 Product Catalog Migration

**Source:**

- Salesforce CPQ Products.
- Product Features.
- Product Options.
- Product Rules.
- Product Attributes.
- Custom product hierarchies.

**Target:**

- Revenue Cloud Product Catalog Management (PCM).
- Commercial products and Product Selling Models.
- Technical product relationships and Attribute Definitions.
- Product classifications and Context Definitions.
- Qualification/eligibility rules and Constraint Models.

AI capabilities:

- Understand existing product bundles.
- Identify duplicated products.
- Detect contradictory product rules.
- Recommend a new catalogue hierarchy.
- Map CPQ products to Revenue Cloud products.
- Generate configuration proposals.
- Produce migration scripts and test cases.

**Telco example:** An existing enterprise connectivity bundle may contain:

- Dedicated Internet Access.
- Managed router.
- Static IP addresses.
- DDoS protection.
- Installation charges.
- SLA options.
- Bandwidth options.
- Managed service subscription.

The factory should understand the commercial relationship between these components and the technical dependencies required to fulfil them. It should distinguish the commercial product from the technical service or resource it ultimately requires.

## 6.2 Pricing Migration Engine

This deserves its own dedicated engine. Telco pricing is often one of the most complicated areas of a Salesforce implementation.

| Pricing model | Example |
|---|---|
| Recurring | Monthly connectivity subscription |
| One-time | Installation and activation |
| Volume-based | Per connection or per site |
| Tiered | Bandwidth pricing tiers |
| Usage-based | Data or consumption charges |
| Commitment-based | Minimum monthly commitment |
| Location-based | Country or region-specific rates |
| Distance-based | Connectivity distance pricing |
| Promotional | Introductory pricing |
| Contractual | Negotiated enterprise rates |
| Bundled | Connectivity + managed services |
| Hybrid | Fixed fee + usage + one-time charges |

The engine should analyse existing CPQ Price Rules, Price Actions, Discount Schedules, Block Pricing, QCP (Quote Calculator Plugin) JavaScript scripts and custom Apex pricing logic - separating deterministic AST/metadata dependency parsing from AI-assisted business-intent synthesis.

Then:

1. Parse rule conditions, actions and script dependencies deterministically.
2. Interpret the business intent of each rule and group related pricing logic.
3. Detect duplicate or conflicting rules.
4. Map the logic to Revenue Cloud Pricing Procedures, Expression Sets, Context Definitions, Lookup Tables and Decision Matrices.
5. Generate proposed pricing procedures and supporting configuration.
6. Run equivalent transactions against old and new pricing.
7. Highlight differences for business approval.

This is a major opportunity to use the repository's pricing procedures, expression sets, decision tables and pricing wiring skills, including **serviceability-driven pricing** (`On-Net` rate cards vs. `Near-Net` build NRC vs. `Off-Net` wholesale carrier tail markups via `TMF645`).

## 6.3 Quote and Contract Migration

Support:

- New enterprise quotes.
- Multi-site quotes.
- Complex bundles.
- Contractual pricing.
- Ramp pricing.
- Multi-year agreements.
- Amendments.
- Co-termination.
- Renewals.
- Mid-term upgrades.
- Early termination.
- Contractual discounts.

AI should translate existing quote configurations and business logic into Revenue Cloud implementation proposals - explicitly addressing **large multi-site quote scale** (500+ line quotes via Quote Line Groups, async transaction processing, and split-order generation) and **in-flight open quotes** during cutover.

## 6.4 Order and Fulfillment Transformation

A customer purchases 50 enterprise internet connections across 20 locations. The commercial order should be decomposed into appropriate fulfilment tasks:

- Validate service availability.
- Check network coverage.
- Perform feasibility checks.
- Reserve required network resources.
- Schedule installation.
- Provision connectivity.
- Activate service.
- Confirm completion.
- Update commercial asset records.

Revenue Cloud DRO can be used for commercial order orchestration where appropriate, while technical fulfilment remains integrated with the operator's OSS and provisioning platforms.

## 6.5 Asset and Subscription Migration

Migrate and reconcile:

- Existing subscriptions.
- Active commercial assets.
- Installed services.
- Contract relationships.
- Renewal dates.
- Asset hierarchies.
- Amendments.
- Cancellations.
- Suspensions.
- Renewals.

Do not blindly migrate every historical transaction into the new platform. Consolidate legacy CPQ `SBQQ__Subscription__c` and `Asset` records into Revenue Cloud's unified **`Asset` / `AssetAction` / `AssetStatePeriod`** lifecycle for MACD operations, define cutover handling for **in-flight partial-fulfillment orders**, and leave non-active history in an archive.

## 6.6 Billing and Usage Migration

Cover:

- Billing schedules.
- Billing accounts.
- Billing treatments.
- Invoice line items.
- Usage records.
- Rating structures.
- Adjustments.
- Credits.
- Tax treatment.
- Payment integration.
- Collections and disputes.

**Important boundary:** For high-volume network usage, charging and rating may remain in a dedicated telecom charging platform. Evaluate Revenue Cloud usage management against actual volume, latency, rating and mediation requirements rather than assuming it replaces those systems.

## 6.7 Integration Migration

Discover:

- REST APIs.
- SOAP services.
- MuleSoft flows.
- Platform Events.
- Change Data Capture.
- Custom Apex callouts.
- External objects.
- Batch interfaces.
- File-based interfaces.

Map existing integrations to Revenue Cloud business APIs and appropriate TM Forum Open APIs.

Generate:

- API mapping.
- Data transformation specifications.
- RAML/OpenAPI proposals.
- MuleSoft implementation scaffolding.
- Contract tests.
- Integration sequence diagrams.
- Error handling and retry patterns.

## 6.8 Custom Code Modernisation

Analyse Apex, LWC, Visualforce and Flows.

For each component, determine whether it should be:

- Replaced with standard Revenue Cloud functionality.
- Reimplemented using Revenue Cloud APIs.
- Retained as an extension.
- Replaced with a Flow.
- Replaced with a reusable LWC.
- Retired.

Do not simply convert Apex code into new Apex code. The objective is to eliminate unnecessary customisation.

## 6.9 Reporting Migration

Analyse existing reports and dashboards. Map their data dependencies to the new Revenue Cloud data model.

Generate:

- Report mapping.
- Dashboard redesign proposals.
- Data reconciliation reports.
- Historical reporting strategy.
- Revenue analytics requirements.

## 6.10 DevOps and Environment Migration

Support:

- Sandbox assessment.
- Metadata packaging.
- Deployment sequencing.
- Environment configuration.
- Feature activation.
- Data migration plans.
- Deployment validation.
- Rollback planning.
- Post-deployment checks.

The Foundations repository's CumulusCI flows, build harness and validation tooling provide a starting point.

---

# 7. Studio 5 - Migration Assurance Studio

This is potentially the biggest trust builder.

Telecom customers will ask:

> “How do we know that we haven't broken our existing commercial processes or lost revenue during migration?”

The answer must be demonstrable.

## 7.1 Revenue Equivalence Engine

Run the same business scenarios against the existing CPQ environment and the new Revenue Cloud environment, and compare the outcomes. To make comparisons reliable across architectures, the engine should:

- Normalise canonical test scenarios across legacy CPQ SKUs/fields and target Revenue Cloud PCM attributes and selling models.
- Isolate or stub external tax, FX and credit-check integrations so deltas reflect commercial pricing logic rather than environment drift.
- Handle synchronous vs. asynchronous calculation timing and configured rounding/currency tolerances.

Illustrative example - Enterprise Connectivity Quote:

| Measure | Source CPQ | Target Revenue Cloud |
|---|---:|---:|
| Monthly recurring charges | €12,450 | €12,450 |
| One-time charges | €8,000 | €8,000 |
| Pricing equivalence | Matched | Matched |
| Discount application | Matched | Matched |
| Contract term | Matched | Matched |
| Order decomposition | Review needed | Review needed |

Actual matching requires defined tolerances, currencies, taxes, rounding rules and business approvals. The values above are illustrative only.

## 7.2 Telecom scenario library

### Commercial tests

- New connectivity quote.
- Multi-site enterprise quote.
- Bundle configuration.
- Discount and approval.
- Contract renewal.
- Mid-term amendment.
- Early termination.
- Cross-sell.
- Promotional pricing.

### Operational tests

- Order decomposition.
- Service feasibility.
- Network provisioning handoff.
- Order fallout.
- Partial fulfilment.
- Order cancellation.
- Asset creation.
- Service activation.

### Financial tests

- Recurring charge calculation.
- One-time charge calculation.
- Usage charge calculation.
- Invoice reconciliation.
- Credit and adjustment.
- Tax calculation.
- Contractual discount.
- Revenue recognition integration checks.

### Technical tests

- API contract validation.
- Integration regression.
- Apex regression.
- Flow regression.
- Data integrity.
- Performance.
- Security.
- Deployment validation.

## 7.3 Digital Migration Twin

Maintain a digital representation of the customer's old and new revenue processes.

It should know:

- What the original configuration did.
- What the new configuration does.
- Which scenarios have been tested.
- Which business rules have changed.
- Which differences have been approved.
- Which migration records have been reconciled.

This becomes a living evidence base throughout migration.

---

# 8. Studio 6 - Revenue Innovation Studio

Migration should not be the end of the journey. Use it to introduce capabilities that were difficult or uneconomical to deliver in the legacy environment.

## 8.1 Private 5G as-a-Service

Sell private 5G connectivity with recurring subscriptions, installation charges, capacity tiers and managed services.

## 8.2 SD-WAN and SASE Bundles

Dynamically configure connectivity, security, bandwidth, managed routers and SLA tiers.

## 8.3 IoT Connectivity Monetisation

Introduce device-based subscriptions, pooled usage, tiered consumption and overage pricing.

## 8.4 Fiber and Wholesale Connectivity

Support partner pricing, capacity-based commercial offers, location-specific products and wholesale agreements.

## 8.5 API-led Digital Commerce

Expose consistent commercial catalogues and pricing to partners, enterprise portals and digital channels.

## 8.6 Agentic Sales and Revenue Operations

Use Agentforce to assist with quote creation, product recommendations, renewal identification and pricing exception workflows.

These scenarios make the business case for Revenue Cloud much more compelling than simply promising a modernised CPQ.

---

# 9. The AI Agent Workforce

Build an agentic system, but not a collection of agents chatting with each other without control.

Use specialised agents with defined responsibilities, tools, inputs, outputs and approval boundaries.

```mermaid
flowchart TB
    CT["Migration Control Tower Agent<br/>Planning · Routing · Dependencies · Approvals · Progress"]

    CT --> ED["Estate Discovery Agent"]
    CT --> BA["Telco Business Analyst"]
    CT --> CA["Catalog Architect"]
    CT --> PA["Pricing Architect"]
    CT --> IA["Integration Architect"]
    CT --> DMA["Data Migration Agent"]
    CT --> AMA["Apex Modernisation Agent"]
    CT --> TA["Testing Agent"]
    CT --> DRO["DRO / Fulfillment Agent"]
    CT --> FA["Financial Assurance Agent"]

    ED --> SH["Shared execution and knowledge layer"]
    BA --> SH
    CA --> SH
    PA --> SH
    IA --> SH
    DMA --> SH
    AMA --> SH
    TA --> SH
    DRO --> SH
    FA --> SH

    SH --> SK["Revenue Cloud Skills"]
    SH --> ON["Telco Ontology"]
    SH --> MG["Customer Metadata Graph"]
    SH --> MR["Migration Registry"]
    SH --> API["API Tools"]
    SH --> VE["Validation Engine"]
```

## 9.1 Agent responsibilities

| Agent | Responsibility |
|---|---|
| Migration Control Tower | Planning, routing, dependencies, approvals and progress |
| Estate Discovery Agent | Metadata and dependency analysis |
| Telco Business Analyst | Business processes and requirements |
| Catalog Architect | Product and bundle transformation |
| Pricing Architect | Pricing and rule transformation |
| Integration Architect | API and middleware migration |
| Data Migration Agent | Mappings and data pipelines |
| Apex Modernisation Agent | Custom code analysis |
| Testing Agent | Regression and equivalence |
| DRO/Fulfillment Agent | Order decomposition and fulfilment |
| Financial Assurance Agent | Billing and revenue reconciliation |

## 9.2 Controlled agent workflow

For example, the Pricing Architect Agent must not directly change production pricing configurations.

Its workflow:

1. Analyse the source pricing implementation.
2. Identify pricing patterns.
3. Propose target Revenue Cloud pricing procedures.
4. Generate implementation artefacts in a feature branch.
5. Execute validation in a sandbox.
6. Produce pricing differences.
7. Request commercial approval.
8. Promote through the controlled deployment pipeline.

Similarly, the Data Migration Agent should generate mapping plans and migration jobs, but destructive or irreversible operations must require explicit approval.

## 9.3 Open, agent-agnostic tooling architecture

Avoid building another generic agent framework or tying the platform to a proprietary external delivery stack. Build on open standards and repo-owned, modular interfaces:

- **Open Agent Skills (`skills/`):** Adopt upstream `SalesforceLabs/revenue-cloud-foundations` skills and author TELCO RISE skills (Telco ontology, CPQ-to-Revenue-Cloud migration playbooks, TM Forum mappings, assurance standards) using portable `SKILL.md` conventions.
- **Domain MCP & Standard Connectors (`mcp/`, `connectors/`):** Use standard Salesforce DX / Git MCP servers and native Salesforce APIs for repository and org operations, paired with a thin `rise-mcp` domain server exposing Metadata Graph queries, Migration Registry state and Equivalence Runner triggers.
- **RISE CLI (`rise`):** A lightweight, repo-owned CLI wrapping core Python services for headless estate discovery, migration planning, sandbox execution and equivalence checks in local or CI/CD pipelines.
- **Coding agents:** Claude Code, Cursor, Codex and GitHub Copilot as interchangeable engineering interfaces consuming the same skills, CLI and MCP layer.

This makes it possible to distribute the same migration intelligence across delivery teams and customer environments with zero external vendor or platform lock-in.

---

# 10. Migration without a big bang

This is where the offering becomes commercially attractive.

A telecom operator may have thousands of products, millions of commercial assets, years of contractual commitments and critical billing processes. Do not sell a single massive migration programme. Sell a sequence of controlled transformations.

Salesforce describes multiple migration paths, including Lift and Shift, Selective Transformation, Full Rationalisation and New Business Unit/New Product Line. It also describes Pilot-First, Bridge and Cohort-Based rollout approaches.

## 10.1 Five migration patterns

### Pattern 1 - New Business First

New products and new customers are created in Revenue Cloud. Existing CPQ customers and contracts remain operational in the legacy system.

Best for: operators wanting to prove the platform before migrating their existing estate.

```mermaid
flowchart LR
    CH["Sales / Digital Channels"]
    CH --> RC["Revenue Cloud<br/>New products and customers"]
    CH --> LEG["Legacy CPQ<br/>Existing customers and contracts"]
    RC <--> INT["Coexistence Integration"]
    LEG <--> INT
    INT --> BSS["Shared BSS / OSS / ERP"]
```

### Pattern 2 - Product Family Migration

Migrate one commercial product family at a time: connectivity first, managed services next, IoT afterwards.

Best for: large operators with distinct product portfolios.

### Pattern 3 - Customer Cohort Migration

Migrate customer groups based on geography, enterprise segment, contract size or renewal date.

Best for: operators with large customer and asset populations.

### Pattern 4 - Commercial Capability Migration

Introduce new quoting and pricing in Revenue Cloud, then progressively migrate orders, assets and billing responsibilities according to agreed ownership boundaries.

Best for: companies with complex BSS and ERP integrations.

### Pattern 5 - Renewal-led Migration

Keep existing contracts in CPQ and migrate eligible customers when they renew, amend or purchase additional services.

Best for: reducing the need to reconstruct every historical transaction.

## 10.2 Preferred approach: Hybrid Bridge Migration

Combine Patterns 1, 2 and 5:

- New product launches go to Revenue Cloud.
- New customer cohorts are progressively onboarded.
- Existing contracts remain in CPQ until eligible for migration.
- Renewals and amendments transition according to defined rules.
- Legacy CPQ is retained for historical access and controlled coexistence.
- Billing remains in the existing billing platform until there is a justified reason to change it.

**Critical design decision:** Establish a clear system of record for every commercial transaction. Do not allow the same quote, contract or asset to be independently mutated in both systems.

Design coexistence explicitly around:

- Quote-to-order ownership and Account/Contract/Asset master data synchronisation.
- Cross-system amendments and co-termination (e.g., an existing CPQ customer adding a new Revenue Cloud product line).
- Consolidated invoicing when active charges span legacy CPQ/Billing and Revenue Cloud.
- Renewals, pricing updates and unified customer service visibility.

## 10.3 Migration control plane

Build a central migration registry that tracks every object, record and transformation.

| Entity | Migration state |
|---|---|
| Product | Discovered → Mapped → Approved → Migrated |
| Price rule | Analysed → Redesigned → Tested → Activated |
| Contract | Assessed → Eligible → Migrated |
| Asset | Identified → Reconciled → Migrated |
| Integration | Discovered → Remapped → Tested → Activated |
| Business scenario | Baseline → Executed → Compared → Signed off |

This lets customers see precisely where they are in the transformation.

Example entity lifecycle:

```mermaid
stateDiagram-v2
    [*] --> Discovered
    Discovered --> Analysed
    Analysed --> Mapped
    Mapped --> AwaitingApproval
    AwaitingApproval --> Approved
    AwaitingApproval --> Rework
    Rework --> Analysed
    Approved --> Migrated
    Migrated --> Reconciled
    Reconciled --> SignedOff
    SignedOff --> [*]
```

---

# 11. Frugal but robust technology architecture

Do not build a massive proprietary migration platform from scratch. Reuse the SalesforceLabs repository, open-source engineering tools, open agent standards (Agent Skills, MCP) and native Salesforce APIs.

## 11.1 Proposed technology stack

| Layer | Recommended technology |
|---|---|
| Frontend | SvelteKit + Tailwind |
| Architecture visualisation | Svelte Flow (`@xyflow/svelte`) or Cytoscape.js |
| Backend | Python + FastAPI |
| Workflow engine | LangGraph or Temporal where durable orchestration is needed |
| Agent interface | Coding agents (Claude Code, Cursor, Codex, Copilot) + Open Agent Skills (`skills/`) |
| Tool integration | `rise-mcp` (thin domain facade) + standard Salesforce/Git MCPs + Salesforce APIs |
| CLI | Repo-owned `rise` CLI (Python Typer) over core services |
| Metadata extraction | Salesforce CLI (`sf`), Metadata API, Tooling API |
| Code analysis | Salesforce Code Analyzer, PMD, Apex/JS AST parsing |
| Knowledge | Revenue Cloud Foundations + Telco ontology |
| Vector/search | PostgreSQL + pgvector |
| Graph relationships | PostgreSQL initially; graph database only if justified |
| Migration | Bulk API, REST APIs, SFDMU where appropriate |
| Transformation | Python mapping and validation pipelines |
| Deployment | Salesforce CLI + GitHub/GitLab CI/CD |
| Testing | Apex tests, Jest, API tests and Playwright |
| Observability | OpenTelemetry + structured execution logs |

**Docker constraint:** The Foundations repository includes a Docker/devcontainer path, but also provides a local installation route. To avoid Docker dependency, use the local toolchain and native Salesforce CLI installation.

## 11.2 Reuse, extend, build, avoid

| Decision | Scope |
|---|---|
| **Reuse** | Salesforce Revenue Cloud configuration patterns, Foundations skills, data plans, API knowledge, Salesforce CLI (`sf`), SFDMU, CumulusCI and standard Git/CI tooling |
| **Extend** | Telco ontology, estate discovery, migration mapping, coexistence management, scenario generation and migration registry |
| **Build** | Migration intelligence, business value engine, dependency graph, Revenue Equivalence Engine, thin `rise` CLI / `rise-mcp` facade and unified control tower |
| **Avoid** | Another generic LLM framework, monolithic general-purpose MCP gateway, ETL platform, Salesforce deployment tool or complete telecom BSS |

The result should be a relatively small proprietary platform sitting above a large body of proven implementation assets.

---

# 12. Customer-facing demonstration

Create one complete end-to-end telecom demonstration rather than ten disconnected feature demos.

## Demo: Migrate a Telecom Enterprise Connectivity Business

Create a simulated telecom customer called **EuroConnect Telecom**.

Illustrative demo estate:

- 400 commercial products.
- 35 product bundles.
- 120 pricing rules.
- 70 Apex classes.
- 45 Flows.
- 25 integrations.
- 50,000 enterprise contracts.
- 200,000 commercial assets.

These are illustrative demo data, not production benchmarks.

## 12.1 Demo migration journey

```mermaid
flowchart TD
    S["Start: EuroConnect legacy Salesforce estate"]
    S --> D["1. Discover existing estate"]
    D --> C["2. Understand commercial complexity"]
    C --> A["3. Generate target architecture"]
    A --> M["4. Migrate one product family"]
    M --> T["5. Execute commercial scenarios"]
    T --> V["6. Validate financial equivalence"]
    V --> I["7. Launch innovation scenario"]
    I --> E["End: Demonstrated Revenue Cloud transformation"]
```

## 12.2 Six live demo moments

| Audience | What they see |
|---|---|
| CIO | Migration risk, roadmap and investment |
| CFO | Revenue assurance and business case |
| Chief Commercial Officer | Faster product launches and better quoting |
| Sales leadership | Guided enterprise connectivity quoting |
| Solution Architect | Automated architecture and dependency analysis |
| Engineering leadership | AI-generated migration plans and tested implementation artefacts |

This is how to get business and technical teams excited in the same room.

---

# 13. 90-day product development roadmap

Do not try to build all six studios simultaneously. Focus the 90-day MVP strictly on a working **P0 vertical slice** for one Enterprise Connectivity product family, deferring full Digital Twin, automated Architecture Generation, Billing reconciliation and P1/P2 capabilities to Days 91+.

```mermaid
gantt
    title TELCO RISE - 90-day P0 MVP roadmap
    dateFormat YYYY-MM-DD
    axisFormat %d %b

    section Foundation
    Foundations setup, Telco ontology, skills & CLI :a1, 2027-01-01, 15d

    section Discovery
    Read-only CPQ/QCP scanner & dependency graph :a2, after a1, 15d

    section Mapping & Value
    Connectivity catalog/pricing mapping & ROI baseline :a3, after a2, 15d

    section Migration
    Single-family sandbox migration & registry :a4, after a3, 15d

    section Assurance
    Quote & pricing equivalence runner :a5, after a4, 15d

    section Experience & Demo
    Unified control tower & EuroConnect E2E demo :a6, after a5, 15d
```

*The dates above are an illustrative sequencing baseline; shift the start date to the actual programme kickoff.*

## Days 1–15: Revenue Cloud Foundation

- Pin and understand the `SalesforceLabs/revenue-cloud-foundations` repository.
- Establish release compatibility and local development without Docker.
- Create initial Telco Enterprise Connectivity ontology and migration data model.
- Build synthetic EuroConnect CPQ source dataset and target Revenue Cloud demo org.
- Adopt upstream Revenue Cloud skills, author core TELCO RISE skills (`skills/`), and scaffold the `rise` CLI and `rise-mcp` skeleton.

## Days 16–30: Estate Discovery (P0)

- Read-only Salesforce CPQ metadata, Price Rule, QCP script and Apex/Flow inventory scanner.
- Deterministic product-to-pricing dependency graph builder.
- Product and pricing complexity scorer and migration disposition engine.
- Executive estate assessment report export.

## Days 31–45: Catalog, Pricing & Value Intelligence (P0)

- Map one complete Enterprise Connectivity product family to Revenue Cloud PCM (products, attributes, selling models, constraints).
- Pricing transformation proposals (Price Rules/QCP → Pricing Procedures, Expression Sets, Decision Matrices).
- Editable ROI & business case baseline for the target product family.

## Days 46–60: Migration Factory (P0)

- Repeatable sandbox migration pipeline for the target product family and pricing configuration.
- Migration Registry tracking entity states (`Discovered → Approved → Migrated → Reconciled`).
- Automated sandbox deployment and rollback validation via `sf` CLI / CI.

## Days 61–75: Quote & Pricing Assurance (P0)

- Canonical scenario runner executing representative enterprise quotes against source CPQ and target Revenue Cloud.
- Automated quote and pricing equivalence comparison with tolerance thresholds and exception sign-off.
- Evidence bundle export for business and audit approval.

## Days 76–90: Unified Control Tower & Demo

- Unified web console combining executive business-case views with engineering backlog, dependency graph and equivalence evidence.
- Controlled agent workflow integration over `rise` CLI and `rise-mcp`.
- End-to-end EuroConnect live demo and customer assessment workshop pack.

**Post-MVP (Days 91+):** Automated target-architecture & TM Forum API generator, full Digital Migration Twin, DRO order decomposition, asset/billing reconciliation, and P1/P2 innovation packs (Private 5G, IoT, Partner Commerce).

## 13.1 MVP acceptance criteria

| Capability | MVP success criteria |
|---|---|
| Discovery | Read-only inventory of core CPQ metadata |
| Dependency analysis | Trace key product-to-pricing dependencies |
| Transformation | Map one complete telco product family |
| Pricing | Compare representative pricing scenarios |
| Migration | Execute repeatable sandbox data/configuration migration |
| Assurance | Produce evidence-backed reconciliation |
| Business | Generate an editable transformation business case |
| Security | Customer-specific isolation, audit trail and approvals |

---

# 14. Commercialise this as a Salesforce Practice offering

Package it as a productised service rather than giving it away as a migration utility.

## 14.1 Four commercial offerings

| Offering | What the customer buys | Commercial model |
|---|---|---|
| Revenue Cloud Readiness Assessment | Estate discovery, complexity assessment, business case | Fixed fee |
| Revenue Cloud Transformation Blueprint | Target architecture, migration strategy, ROI and roadmap | Fixed fee |
| Revenue Cloud Migration Factory | Engineering automation and migration execution | Programme-based |
| Revenue Cloud Evolution Services | New products, pricing models, optimisation and AI | Managed services / subscription |

## 14.2 Land-and-expand model

```mermaid
flowchart TD
    P1["Phase 1 - Discover<br/>2–3 week assessment"]
    P2["Phase 2 - Design<br/>4–6 week blueprint"]
    P3["Phase 3 - Prove<br/>8–16 week pilot"]
    P4["Phase 4 - Transform<br/>Scale product families and cohorts"]
    P5["Phase 5 - Optimise<br/>Continuous evolution and managed services"]

    P1 --> P2 --> P3 --> P4 --> P5
```

### Phase 1 - Discover (2–3 weeks)

Customer gets an evidence-based assessment of its Salesforce estate and migration opportunities.

### Phase 2 - Design (4–6 weeks)

Customer gets the migration architecture, business case, prioritised backlog and pilot design.

### Phase 3 - Prove (8–16 weeks)

Migrate one product family and demonstrate end-to-end commercial and technical equivalence.

### Phase 4 - Transform

Roll out additional product families, customer cohorts, channels and capabilities.

### Phase 5 - Optimise

Operate the migration control tower, introduce new revenue models and optimise the Revenue Cloud estate.

The commercial advantage is that the customer can start with a relatively small assessment rather than immediately committing to a multi-year migration. The practice gets opportunities across architecture, implementation, integration, data migration, testing, managed services and AI transformation.

---

# 15. Prioritised Telco customer showcase portfolio

| Scenario | Business appeal | Technical appeal | Priority |
|---|---|---|---|
| CPQ estate discovery | High | High | P0 |
| Product catalogue migration | High | High | P0 |
| Pricing rule transformation | Very high | Very high | P0 |
| Quote equivalence testing | Very high | Very high | P0 |
| Hybrid coexistence migration | Very high | Very high | P0 |
| Enterprise order orchestration | Very high | High | P1 |
| Asset and contract migration | High | Very high | P1 |
| MuleSoft/TM Forum integration transformation | High | Very high | P1 |
| Billing and usage transformation | Very high | Very high | P1 |
| Agentic sales operations | Very high | High | P1 |
| Private 5G and IoT monetisation | Very high | High | P2 |
| Partner digital commerce | High | High | P2 |

**Recommendation:** Make P0 the first product release, and use P1/P2 as expansion opportunities.

---

# 16. Risks and design guardrails

1. **Revenue Cloud is not a direct CPQ upgrade.** Its architecture, product model and pricing engine are materially different. Treat migration as business and architecture transformation, not metadata conversion.
2. **Do not migrate historical data indiscriminately.** Distinguish active assets, contractual obligations, historical quotes, orders, invoices and records required for audit.
3. **Do not promise automatic migration of every pricing rule.** Some legacy pricing behaviour will require commercial interpretation and redesign.
4. **Do not assume Revenue Cloud replaces a telecom charging platform.** High-volume rating, mediation, network provisioning and specialist OSS/BSS functions need individual architectural decisions.
5. **Do not underestimate licensing and coexistence.** Revenue Cloud entitlements, org strategy, integration ownership and dual-running costs must be addressed during assessment.
6. **Enforce AI data governance and deterministic verification.** Redact PII and sensitive commercial terms before LLM processing, enforce customer-isolated / zero-data-retention model endpoints, and rely on deterministic parsing and automated equivalence tests - not LLM confidence - for financial sign-off.

---

# 17. Product identity: TELCO RISE

**TELCO RISE - Revenue Intelligence & Systems Evolution**

> From legacy revenue systems to intelligent revenue operations.

An AI-powered transformation factory for the telecommunications revenue lifecycle.

```mermaid
flowchart LR
    D["01 - Discover"]
    T["02 - Transform"]
    A["03 - Accelerate"]
    D --> T --> A
```

## Product modules

- **RISE Discover** - Salesforce estate intelligence.
- **RISE Value** - Business case and transformation ROI.
- **RISE Architect** - Telco target architecture.
- **RISE Migrate** - AI-assisted migration factory.
- **RISE Assure** - Revenue and migration assurance.
- **RISE Innovate** - New revenue models and Agentforce.

---

# 18. Proposed repository structure

Maintain a separate product repository and consume Salesforce Revenue Cloud Foundations as an upstream implementation foundation, rather than modifying SalesforceLabs' repository into the proprietary product.

```text
telco-rise/
│
├── apps/
│   └── web/                       # Unified SvelteKit app (Business Studio, Engineering Studio, Control Tower views)
│
├── cli/                           # Repo-owned `rise` CLI wrapping core services
├── mcp/                           # Thin `rise-mcp` domain server
│
├── services/
│   ├── estate-discovery/
│   ├── dependency-engine/
│   ├── transformation-engine/
│   ├── migration-orchestrator/
│   ├── validation-engine/
│   └── business-value-engine/
│
├── agents/                        # Orchestration workflows aligned to §9.1 roles
│   ├── control-tower/
│   ├── discovery/
│   ├── business-analyst/
│   ├── catalog-architect/
│   ├── pricing-architect/
│   ├── integration-architect/
│   ├── data-migration/
│   ├── apex-modernisation/
│   ├── dro-fulfillment/
│   ├── testing/
│   └── financial-assurance/
│
├── skills/                        # Open Agent Skills (upstream Foundations + TELCO RISE packs)
│   ├── revenue-cloud/
│   ├── telecom/
│   ├── migration/
│   ├── tm-forum/
│   └── assurance/
│
├── ontology/
│   ├── telecom/
│   ├── revenue-cloud/
│   ├── commercial-products/
│   ├── pricing/
│   └── integrations/
│
├── connectors/
│   ├── salesforce/
│   ├── mulesoft/
│   ├── tm-forum/
│   ├── git/
│   └── cicd/
│
├── migration-packs/
│   ├── cpq-to-revenue-cloud/
│   ├── custom-cpq-to-revenue-cloud/
│   ├── telecom-b2b/
│   ├── enterprise-connectivity/
│   ├── sdwan/
│   ├── private-5g/
│   └── iot/
│
├── assurance/
│   ├── pricing/
│   ├── quoting/
│   ├── contracts/
│   ├── assets/
│   ├── billing/
│   └── fulfillment/
│
├── integrations/
├── synthetic-data/
├── deployment/
├── documentation/
└── tests/
```

Keep the upstream SalesforceLabs dependency pinned to a tested release and maintain customer-specific extensions separately. Verify the upstream Apache-2.0 licence, Salesforce product licensing and the terms applicable to any third-party assets before commercial distribution.

---

# 19. References and further reading

1. [Salesforce Revenue Cloud Foundations - GitHub](https://github.com/SalesforceLabs/revenue-cloud-foundations) - Engineering foundation.
2. [Salesforce: Migrate to Revenue Cloud](https://help.salesforce.com/s/articleView?id=ind.rev_data_migration.htm&type=5) - Official migration guidance.
3. [Revenue Cloud Migration Planning](https://help.salesforce.com/s/articleView?id=ind.rev_migration_planning.htm&type=5) - Business and capability assessment.
4. [Salesforce CPQ Migration Strategy](https://www.salesforce.com/sales/cpq/migrations/) - Migration paths and rollout approaches.
5. [TM Forum Open APIs](https://www.tmforum.org/oda/open-apis/) - Telecom interoperability.
6. [Salesforce Revenue Cloud Developer Resources](https://developer.salesforce.com/docs/revenue) - Developer documentation.

---

# 20. Final recommendation

Make **TELCO RISE** a flagship AI-led transformation offering, starting with one specific product:

## CPQ-to-Revenue Cloud Intelligence & Migration Accelerator

Build an end-to-end demonstrator for enterprise telecommunications connectivity.

It must demonstrate five things:

1. Scan and understand an existing Salesforce CPQ estate.
2. Identify business and technical transformation opportunities.
3. Automatically propose a Revenue Cloud product and pricing architecture.
4. Migrate one complete product family into a Revenue Cloud sandbox.
5. Prove quote, pricing, contract and asset equivalence through automated testing.

**Business pitch:** Reduce migration uncertainty, avoid unnecessary redevelopment, protect existing revenue and unlock new commercial capabilities.

**Engineering pitch:** Replace manual discovery and repetitive migration engineering with reusable, AI-assisted, evidence-driven automation.

The most important strategic insight:

> **Don't position this as a tool that helps customers migrate to Revenue Cloud. Position it as a tool that helps customers discover why they should move to Revenue Cloud, quantify the value, prove the migration on a small scale, and then transform their entire commercial operating model.**

That creates a stronger entry point into Tier-1 Telecom accounts and a repeatable delivery model for the Salesforce practice.

---

# Appendix A - Notes on interpretation

- All illustrative estate sizes, migration percentages, financial values and sample customer details are examples for demonstration, not Salesforce benchmarks or customer facts.
- Architecture is conceptual. Exact system ownership, Revenue Cloud capabilities, integration patterns and data model choices must be verified against the customer's licensed Salesforce release and BSS/OSS landscape.
- The proposed 90-day plan is an MVP roadmap for a single-product-family P0 vertical slice, not a promise of production readiness for all migration scenarios.
- Migration automation should be governed by approvals, audit trails, sandbox validation, rollback plans and customer-specific security controls.
- Validate all Salesforce documentation links, current product capabilities, API availability, licensing and repository licensing before committing to a customer delivery.
