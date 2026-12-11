---
name: telecom
description: >-
  Telecommunications B2B commercial-to-OSS domain modeling and TM Forum ODA/SID alignment.
  Use when modeling telco offers, separating commercial products from CFS/RFS technical services,
  designing On-Net/Near-Net/Off-Net serviceability pricing, or mapping TM Forum Open APIs.
---

# Telecommunications Domain & TM Forum Skill

## TM Forum SID & Open API Boundaries
- **Commercial Layer (Salesforce Revenue Cloud):** `Product Offering` domain owning `TMF620` (Catalog), `TMF679` (Qualification), `TMF648` (Quote), `TMF651` (Agreement), `TMF622` (Product Order), and `TMF637` (Product Inventory).
- **Technical & Charging Layer (Operator OSS/BSS via DRO + MuleSoft):** `CFS` / `RFS` domains owning `TMF645` (Service Qualification), `TMF641` (Service Order), `TMF638`/`TMF639` (Service & Resource Inventory), `TMF635` (Usage), and `TMF678` (Billing).

## Telco Migration Checklist
- Separate commercial offers (`EC-DIA-BASE`) from technical fulfillment tags (`CFS_DIA_ACCESS`).
- Model **On-Net / Near-Net / Off-Net** serviceability cost and NRC rules explicitly.
- Account for **500+ line multi-site quotes** (Quote Line Groups, split orders) and **Asset / AssetAction / AssetStatePeriod** MACD migrations rather than blindly copying legacy `SBQQ__Subscription__c` history.
