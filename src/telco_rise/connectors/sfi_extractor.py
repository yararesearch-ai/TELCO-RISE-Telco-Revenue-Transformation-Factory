"""Read-only Salesforce Industries (SFI / Vlocity CME) CLI extractor."""

from typing import Any

from telco_rise.connectors.salesforce import SalesforceCLIConnector
from telco_rise.discovery.loader import EstateSnapshot


class SfiExtractor(SalesforceCLIConnector):
    """Extracts read-only Vlocity EPC, Pricing, OM Decomposition, and OmniStudio metadata."""

    def extract_sfi_snapshot(self, org_alias: str) -> EstateSnapshot:
        """Query read-only SFI `vlocity_cmt__*`, OmniProcess, and OmniDataTransform objects."""
        raw_products = self._query(
            org_alias,
            "SELECT Id, ProductCode, Name, Family, IsActive, "
            "vlocity_cmt__ObjectTypeId__c, vlocity_cmt__SpecificationType__c "
            "FROM Product2 WHERE ProductCode != null LIMIT 2000",
            optional=False,
        )
        products = [
            {**p, "ProductCode": p.get("ProductCode") or p["Id"]}
            for p in raw_products
        ]
        sku_by_id = {p["Id"]: p["ProductCode"] for p in products}

        catalogs = self._query(
            org_alias,
            "SELECT Id, Name, vlocity_cmt__CatalogCode__c FROM vlocity_cmt__Catalog__c LIMIT 200",
        )
        object_classes = self._query(
            org_alias,
            "SELECT Id, Name, vlocity_cmt__ObjectApiName__c "
            "FROM vlocity_cmt__ObjectClass__c LIMIT 500",
        )
        raw_pcis = self._query(
            org_alias,
            "SELECT Id, Name, vlocity_cmt__ParentProductId__c, "
            "vlocity_cmt__ChildProductId__c, vlocity_cmt__MinQuantity__c, "
            "vlocity_cmt__MaxQuantity__c, vlocity_cmt__Quantity__c "
            "FROM vlocity_cmt__ProductChildItem__c LIMIT 5000",
        )
        pcis = [
            {
                "Id": item["Id"],
                "Name": item.get("Name", item["Id"]),
                "ParentSKU": sku_by_id.get(
                    item.get("vlocity_cmt__ParentProductId__c", ""),
                    item.get("vlocity_cmt__ParentProductId__c", ""),
                ),
                "ChildSKU": sku_by_id.get(
                    item.get("vlocity_cmt__ChildProductId__c", ""),
                    item.get("vlocity_cmt__ChildProductId__c", ""),
                ),
                "MinQuantity": int(item.get("vlocity_cmt__MinQuantity__c") or 0),
                "MaxQuantity": int(item.get("vlocity_cmt__MaxQuantity__c") or 1),
                "DefaultQuantity": int(item.get("vlocity_cmt__Quantity__c") or 1),
            }
            for item in raw_pcis
        ]

        raw_attrs = self._query(
            org_alias,
            "SELECT Id, Name, vlocity_cmt__AttributeId__c, vlocity_cmt__ObjectId__c "
            "FROM vlocity_cmt__AttributeAssignment__c LIMIT 3000",
        )
        attrs = [
            {
                "Id": a["Id"],
                "Code": a.get("vlocity_cmt__AttributeId__c") or a["Id"],
                "Name": a.get("Name") or a["Id"],
                "DataType": "Text",
                "TargetSKUs": [
                    sku_by_id[a["vlocity_cmt__ObjectId__c"]]
                ]
                if a.get("vlocity_cmt__ObjectId__c") in sku_by_id
                else [],
                "IsPricingDriver": True,
            }
            for a in raw_attrs
        ]

        raw_ples = self._query(
            org_alias,
            "SELECT Id, Name, vlocity_cmt__ProductId__c, "
            "vlocity_cmt__PricingElementId__c, vlocity_cmt__IsActive__c "
            "FROM vlocity_cmt__PriceListEntry__c LIMIT 3000",
        )
        ples = [
            {
                "Id": ple["Id"],
                "Name": ple.get("Name", ple["Id"]),
                "ProductCode": sku_by_id.get(
                    ple.get("vlocity_cmt__ProductId__c", ""),
                    ple.get("vlocity_cmt__ProductId__c", ""),
                ),
                "ChargeType": "Recurring",
                "Amount": str(ple.get("Amount") or "0.00"),
                "Currency": "EUR",
            }
            for ple in raw_ples
        ]

        context_rules = self._query(
            org_alias,
            "SELECT Id, Name, vlocity_cmt__RuleType__c, vlocity_cmt__IsActive__c "
            "FROM vlocity_cmt__ContextRule__c LIMIT 1000",
        )
        calc_matrices = self._query(
            org_alias,
            "SELECT Id, Name FROM vlocity_cmt__CalculationMatrix__c LIMIT 500",
        )
        decomps = self._query(
            org_alias,
            "SELECT Id, Name, vlocity_cmt__SourceProductId__c, "
            "vlocity_cmt__DestinationProductId__c "
            "FROM vlocity_cmt__DecompositionRelationship__c LIMIT 2000",
        )
        omni_procs = self._query(
            org_alias,
            "SELECT Id, Name, Type, IsActive FROM OmniProcess LIMIT 500",
        )
        omni_drs = self._query(
            org_alias,
            "SELECT Id, Name, Type FROM OmniDataTransform LIMIT 500",
        )
        omnistudio_components: list[dict[str, Any]] = [
            {
                "Id": op["Id"],
                "Name": op["Name"],
                "ComponentType": op.get("Type") or "OmniScript",
                "Active": bool(op.get("IsActive", True)),
                "TargetSKUs": [],
            }
            for op in omni_procs
        ] + [
            {
                "Id": dr["Id"],
                "Name": dr["Name"],
                "ComponentType": "DataRaptor",
                "Active": True,
                "TargetSKUs": [],
            }
            for dr in omni_drs
        ]

        sfi_details: dict[str, Any] = {
            "catalogs": catalogs,
            "object_classes": object_classes,
            "product_child_items": pcis,
            "attribute_assignments": attrs,
            "price_list_entries": ples,
            "context_rules": context_rules,
            "calculation_matrices": calc_matrices,
            "decomposition_relationships": decomps,
            "omnistudio_components": omnistudio_components,
        }

        return EstateSnapshot(
            estate_name=f"SFI / Comms Cloud Org ({org_alias})",
            products=products,
            features=[],
            options=[],
            product_rules=[],
            price_rules=[],
            lookup_queries=[],
            discount_schedules=[],
            qcp_scripts=[],
            apex_classes=[],
            flows=[],
            integrations=[],
            vlocity_epc_catalogs=catalogs,
            vlocity_epc_details=sfi_details,
        )
