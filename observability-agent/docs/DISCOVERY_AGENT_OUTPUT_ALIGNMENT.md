# Discovery Agent Output to Observability Agent Input Alignment

## Document Purpose

This document validates that the **Observability Agent (Agent 5)** input model correctly aligns with the **Discovery Agent (Agent 1)** output specification defined in `overview.MD`.

---

## Discovery Agent Output Specification (from overview.MD)

### Epic: Azure Resource Inventory and Discovery

**User Story 1.1: Comprehensive Resource Discovery**
- Discovers all resource types (VMs, databases, storage, networking, etc.)
- **Captures resource configurations, tags, locations, and metadata**
- Generates a structured inventory report (JSON/CSV format)

**User Story 1.2: Configuration Baseline Export**
- **Exports detailed configuration for each resource**
- **Includes ARM template representations where applicable**
- **Captures dependencies between resources**
- Stores baseline in version control-compatible format
- Supports incremental updates to detect changes over time

### Key Discovery Agent Capabilities
1. ✅ Resource enumeration across all subscriptions
2. ✅ Configuration extraction for each resource
3. ✅ ARM template representation
4. ✅ Dependency mapping
5. ✅ Metadata collection (tags, locations, SKUs, etc.)

---

## Observability Agent Input Requirements

### What Observability Agent Needs to Validate

The Observability Agent performs the following validations:

| Validation Area | Required Data from Discovery |
|-----------------|------------------------------|
| **Diagnostic Settings** | Resource ID, Type, existing diagnostic configs |
| **Log Analytics** | Workspace linkages, retention policies, log categories |
| **Application Insights** | App Insights connections, instrumentation keys |
| **Alert Coverage** | Alert rules, thresholds, enabled state |
| **Monitoring Gaps** | Resources without monitoring, missing metrics/logs |
| **Retention Policies** | Log retention days, compliance with policies |
| **Sentinel Integration** | Security event forwarding, workspace connections |

### Critical Observability Data Points

For each resource, the Observability Agent needs:
- ✅ **Basic identity**: resource_id, name, type, location, subscription
- ✅ **Resource properties**: SKU, OS type, size (for capacity-based thresholds)
- ✅ **Tags**: environment, criticality, cost-center (for policy scoping)
- ✅ **Diagnostic settings**: Current logs/metrics configuration
- ✅ **Log Analytics connections**: Which workspaces receive data
- ✅ **Alert rules**: Existing alerts configured on the resource
- ✅ **Dependencies**: Related resources that should also be monitored

---

## Updated Input Model Alignment

### Enhanced DiscoveredResource Model

```python
class ObservabilityConfiguration(BaseModel):
    """Observability-specific configuration extracted from resource"""
    
    diagnostic_settings: Optional[List[Dict[str, Any]]] = Field(
        default_factory=list,
        description="Diagnostic settings configured on the resource"
    )
    
    log_analytics_workspaces: Optional[List[str]] = Field(
        default_factory=list,
        description="Log Analytics workspace IDs the resource sends data to"
    )
    
    application_insights: Optional[Dict[str, Any]] = Field(
        None,
        description="Application Insights configuration if applicable"
    )
    
    alert_rules: Optional[List[Dict[str, Any]]] = Field(
        default_factory=list,
        description="Alert rules configured for this resource"
    )
    
    metrics_enabled: bool = Field(
        default=False,
        description="Whether metrics collection is enabled"
    )
    
    logs_enabled: bool = Field(
        default=False,
        description="Whether logs collection is enabled"
    )
    
    retention_days: Optional[int] = Field(
        None,
        description="Log retention period in days"
    )

class DiscoveredResource(BaseModel):
    """Individual resource discovered by Agent 1: Discovery Agent"""
    
    # Core identification (required by all analysis agents)
    resource_id: str = Field(..., description="Full Azure resource ID")
    resource_name: str = Field(..., description="Resource name")
    resource_type: str = Field(..., description="Azure resource type")
    location: str = Field(..., description="Azure region")
    resource_group: str = Field(..., description="Resource group name")
    subscription_id: str = Field(..., description="Parent subscription ID")
    
    # Resource metadata (from Discovery Agent baseline)
    tags: Optional[Dict[str, str]] = Field(default_factory=dict)
    properties: Optional[Dict[str, Any]] = Field(default_factory=dict)
    sku: Optional[Dict[str, str]] = Field(None)
    identity: Optional[Dict[str, Any]] = Field(None)
    
    # Observability-specific fields (NEW - from Discovery Agent config export)
    observability_config: Optional[ObservabilityConfiguration] = Field(
        None,
        description="Observability configuration for monitoring validation"
    )
    
    # From Discovery Agent "ARM template representation" capability
    arm_template: Optional[Dict[str, Any]] = Field(
        None,
        description="ARM template representation of the resource"
    )
    
    # From Discovery Agent "dependency capture" capability
    dependencies: Optional[List[str]] = Field(
        default_factory=list,
        description="Resource IDs of dependent resources"
    )
```

### Mapping: Discovery Spec → Input Model

| Discovery Agent Capability | Observability Agent Field | Purpose |
|---------------------------|---------------------------|---------|
| "Discovers all resource types" | `resource_id`, `resource_type`, `resource_name` | Identify what to assess |
| "Captures configurations" | `properties`, `observability_config` | Validate monitoring setup |
| "Captures tags, locations, metadata" | `tags`, `location`, `sku`, `identity` | Policy scoping & compliance |
| "ARM template representations" | `arm_template` | Infrastructure-as-code analysis |
| "Captures dependencies" | `dependencies` | Ensure dependent resources monitored |
| "Detailed configuration for each resource" | `observability_config.*` | Current monitoring state |

---

## Enhanced Example: Full Resource with Observability Data

```json
{
  "resource_id": "/subscriptions/12345678-1234-1234-1234-123456789abc/resourceGroups/rg-prod-web/providers/Microsoft.Compute/virtualMachines/vm-web-01",
  "resource_name": "vm-web-01",
  "resource_type": "Microsoft.Compute/virtualMachines",
  "location": "eastus",
  "resource_group": "rg-prod-web",
  "subscription_id": "12345678-1234-1234-1234-123456789abc",
  
  "tags": {
    "environment": "production",
    "application": "web-frontend",
    "cost-center": "IT-001",
    "criticality": "high"
  },
  
  "properties": {
    "vmSize": "Standard_D4s_v3",
    "osType": "Linux",
    "availabilitySet": null,
    "zones": ["1"]
  },
  
  "sku": {
    "name": "Standard_D4s_v3",
    "tier": "Standard"
  },
  
  "identity": {
    "type": "SystemAssigned",
    "principalId": "abcd-1234-ef56-7890-ghij"
  },
  
  "observability_config": {
    "diagnostic_settings": [
      {
        "name": "diag-law-centralus",
        "logs": [
          {
            "category": "Administrative",
            "enabled": true,
            "retentionDays": 90
          },
          {
            "category": "Security",
            "enabled": true,
            "retentionDays": 90
          }
        ],
        "metrics": [
          {
            "category": "AllMetrics",
            "enabled": true,
            "retentionDays": 30
          }
        ],
        "workspaceId": "/subscriptions/12345.../providers/Microsoft.OperationalInsights/workspaces/law-centralmonitoring"
      }
    ],
    "log_analytics_workspaces": [
      "/subscriptions/12345.../providers/Microsoft.OperationalInsights/workspaces/law-centralmonitoring"
    ],
    "application_insights": null,
    "alert_rules": [
      {
        "name": "vm-cpu-high",
        "severity": "Warning",
        "condition": "Percentage CPU > 80",
        "enabled": true,
        "actionGroups": [
          "/subscriptions/12345.../actionGroups/ag-ops-team"
        ]
      },
      {
        "name": "vm-memory-high",
        "severity": "Warning",
        "condition": "Available Memory Bytes < 1GB",
        "enabled": true,
        "actionGroups": [
          "/subscriptions/12345.../actionGroups/ag-ops-team"
        ]
      }
    ],
    "metrics_enabled": true,
    "logs_enabled": true,
    "retention_days": 90
  },
  
  "arm_template": {
    "type": "Microsoft.Compute/virtualMachines",
    "apiVersion": "2023-03-01",
    "properties": {
      "hardwareProfile": {
        "vmSize": "Standard_D4s_v3"
      },
      "storageProfile": {
        "imageReference": {
          "publisher": "Canonical",
          "offer": "UbuntuServer",
          "sku": "18.04-LTS",
          "version": "latest"
        }
      }
    }
  },
  
  "dependencies": [
    "/subscriptions/12345.../providers/Microsoft.Network/networkInterfaces/vm-web-01-nic",
    "/subscriptions/12345.../providers/Microsoft.Network/networkSecurityGroups/nsg-web-01",
    "/subscriptions/12345.../providers/Microsoft.Compute/disks/vm-web-01-osdisk"
  ]
}
```

---

## Validation: Does This Meet Observability Needs?

### ✅ Diagnostic Settings Validation
- **Data Available**: `observability_config.diagnostic_settings[]`
- **Agent Can Validate**:
  - ✅ Are diagnostic settings enabled?
  - ✅ Which log categories are captured?
  - ✅ Which metrics are captured?
  - ✅ What is the retention period?
  - ✅ Where are logs sent (workspace ID)?

### ✅ Log Analytics Validation
- **Data Available**: `observability_config.log_analytics_workspaces[]`
- **Agent Can Validate**:
  - ✅ Is the resource sending logs to a workspace?
  - ✅ Which workspace(s) receive the data?
  - ✅ Is retention policy compliant (90+ days for production)?

### ✅ Application Insights Validation
- **Data Available**: `observability_config.application_insights`
- **Agent Can Validate**:
  - ✅ Are web apps/function apps linked to App Insights?
  - ✅ Is instrumentation key present?

### ✅ Alert Coverage Validation
- **Data Available**: `observability_config.alert_rules[]`
- **Agent Can Validate**:
  - ✅ Are critical resources (VMs, DBs, Web Apps) covered by alerts?
  - ✅ What metrics/thresholds are monitored?
  - ✅ Are alert rules enabled?
  - ✅ Are action groups configured?

### ✅ Dependency-Based Validation
- **Data Available**: `dependencies[]`
- **Agent Can Validate**:
  - ✅ If VM is monitored, are its NICs monitored too?
  - ✅ If App Service exists, is App Insights configured?
  - ✅ If SQL Server exists, are databases monitored?

### ✅ Gap Detection
- **Data Available**: All fields above
- **Agent Can Detect**:
  - ✅ Resources without diagnostic settings
  - ✅ Production resources (via tags) without alerts
  - ✅ High-criticality resources (via tags) with insufficient retention
  - ✅ Resources not sending logs to centralized workspace

---

## How Discovery Agent Populates Observability Config

### Discovery Agent Workflow

1. **Resource Enumeration** (via AzOps/MCP)
   - List all resources across subscriptions
   - Capture basic properties (id, name, type, location, tags)

2. **Configuration Extraction** (via Azure Resource Graph / ARM API)
   - For each resource, query:
     - `Microsoft.Insights/diagnosticSettings` (child of each resource)
     - Resource properties (SKU, identity, zones, etc.)
     - ARM template representation

3. **Observability Data Collection** (via Azure Monitor APIs)
   - Query diagnostic settings per resource
   - Identify Log Analytics workspace linkages
   - Check for Application Insights connections (for web/function apps)
   - List alert rules targeting the resource

4. **Dependency Mapping** (via Azure Resource Graph)
   - Query `resources | where id =~ '{resourceId}' | project dependencies`
   - Extract referenced resource IDs (NICs, disks, NSGs, etc.)

5. **Build DiscoveryInventory**
   - Aggregate all data into `DiscoveryInventory` model
   - Include observability_config for each resource
   - Pass to Observability Agent (and other analysis agents)

---

## Summary: Alignment Validation

| Requirement | Discovery Agent Provides | Observability Agent Receives | Status |
|-------------|--------------------------|------------------------------|--------|
| Resource identity | ✅ ID, name, type, location | ✅ `resource_id`, `resource_name`, etc. | ✅ Aligned |
| Configuration baseline | ✅ Properties, SKU, identity | ✅ `properties`, `sku`, `identity` | ✅ Aligned |
| Diagnostic settings | ✅ Current diagnostic configs | ✅ `observability_config.diagnostic_settings` | ✅ Aligned |
| Log Analytics linkage | ✅ Workspace connections | ✅ `observability_config.log_analytics_workspaces` | ✅ Aligned |
| Alert rules | ✅ Configured alerts | ✅ `observability_config.alert_rules` | ✅ Aligned |
| Dependencies | ✅ Related resource IDs | ✅ `dependencies[]` | ✅ Aligned |
| ARM templates | ✅ Infrastructure as code | ✅ `arm_template` | ✅ Aligned |
| Tags & metadata | ✅ Resource tags | ✅ `tags`, `properties` | ✅ Aligned |

---

## Next Steps for Implementation

### Discovery Agent Implementation Tasks
1. ✅ Implement resource enumeration (AzOps/MCP integration)
2. ✅ Query diagnostic settings for each discovered resource
3. ✅ Extract Log Analytics workspace linkages
4. ✅ Query alert rules via Azure Monitor API
5. ✅ Map resource dependencies via Azure Resource Graph
6. ✅ Populate `ObservabilityConfiguration` for each resource
7. ✅ Build and serialize `DiscoveryInventory` JSON

### Observability Agent Implementation Tasks
1. ✅ Update input model to include `ObservabilityConfiguration`
2. ✅ Parse `observability_config` from each resource
3. ✅ Validate against Azure WAF/CAF baselines (see ARCHITECTURE.md)
4. ✅ Generate findings for non-compliant resources
5. ✅ Use dependency data to identify monitoring gaps
6. ✅ Return structured `ObservabilityAssessment` to Discovery Agent

---

## Conclusion

The **Observability Agent input model** is now **fully aligned** with the **Discovery Agent output specification** from `overview.MD`. The enhanced `DiscoveredResource` model includes:

- ✅ **Observability configuration** (diagnostic settings, Log Analytics, alerts)
- ✅ **ARM template representation** (infrastructure as code)
- ✅ **Dependency mapping** (related resources)
- ✅ **Complete metadata** (tags, properties, SKU, identity)

This ensures the Observability Agent receives all necessary data to:
- Validate monitoring coverage across all discovered resources
- Identify gaps in diagnostic settings, logging, and alerting
- Enforce Azure WAF/CAF observability best practices
- Generate actionable recommendations for brownfield environments

**Status**: ✅ **Architecture validated and aligned with Discovery Agent spec**
