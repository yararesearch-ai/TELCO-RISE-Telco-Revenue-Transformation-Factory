---
name: tm-forum
description: >-
  TM Forum Open API and Open Digital Architecture (ODA) integration mappings for Salesforce
  Revenue Cloud transformations. Use when designing TMF620/TMF622/TMF637/TMF641/TMF645/TMF678
  bridge contracts, MuleSoft integration facades, or ODA ownership boundaries.
---

# TM Forum Open API & ODA Integration Skill

## 1. Commercial vs. OSS/BSS Ownership Boundaries (`§5.4`)
- **Salesforce Revenue Cloud (Commercial Core):**
  - `TMF620` Product Catalog Management -> `Product2`, `AttributeDefinition`, `ProductSellingModel`
  - `TMF679` Product Offering Qualification -> `ProductQualification` / eligibility rules
  - `TMF648` Quote Management -> `Quote` / `QuoteLineItem` / Sales Transaction API
  - `TMF622` Product Order Management -> `Order` + Dynamic Revenue Orchestrator (`DRO`)
  - `TMF637` Product Inventory Management -> `Asset` + `AssetAction` + `AssetStatePeriod`
- **External Operator OSS / Network / Billing (via MuleSoft / Bridge):**
  - `TMF645` Service Qualification -> Fiber / On-Net / Near-Net / Off-Net availability check
  - `TMF641` Service Order Management -> Downstream CFS/RFS provisioning & activation
  - `TMF638` / `TMF639` Service & Resource Inventory -> Network circuit & IP allocation records
  - `TMF635` / `TMF678` Usage & Customer Bill Management -> CDR/IPDR mediation, rating & invoicing

## 2. Bridge Generation Workflow
- Run `rise architect <snapshot>` to generate the ODA boundary decision matrix and TM Forum contract mapping.
- Run `rise package <snapshot> --with-metadata` to emit `metadata/tmf-bridge-openapi.json` (`OpenAPI 3.1`) for `TMF645` and `TMF678` bridge endpoints.
- Never allow dual active mutation of the same Quote, Contract, or Asset between legacy CPQ and Revenue Cloud during coexistence (`§10.2`).
