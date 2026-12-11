# Spec 009: DRO Order Decomposition, `AssetStatePeriod` MACD & Hybrid Bridge Coexistence

- **Status:** Completed (Verified 2026-12-11)
- **Backlog IDs:** `F-102` (DRO Order Decomposition), `F-103` (Hybrid Bridge Coexistence & `AssetStatePeriod` MACD)

## Goal
1. Decompose multi-site `QuoteScenario` commercial orders into ordered **Revenue Cloud DRO + TM Forum (`TMF645`/`TMF641`/`TMF637`/`TMF678`)** fulfillment steps with site-level split-order groups for partial fulfillment (§6.4).
2. Map legacy CPQ `SBQQ__Subscription__c` + `Asset` transitions (`amend_bandwidth`, `site_relocation`, `renewal`, `suspension_resume`, `early_termination`) into Revenue Cloud `Asset` / `AssetAction` / `AssetStatePeriod` MACD rules (§6.5).
3. Run deterministic **Hybrid Bridge Coexistence** guardrails (§10.2) surfacing dual-mastering risks, legacy retired-SKU hooks, consolidated invoicing readiness, and multi-site quote scaling recommendations.

## Non-Goals
- Live Salesforce DRO metadata deployment or real-time OSS webhook execution.
