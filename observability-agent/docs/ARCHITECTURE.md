# Azure Observability Agent - Architecture & Implementation Specification

## 🎯 Overview

The **Azure Observability Agent** is an AI-powered assessment tool that validates Azure monitoring and observability posture across brownfield environments. It identifies gaps in logging, diagnostics, alerting, and SIEM integration, providing actionable remediation guidance.

The **Observability Agent (Agent 5)** is invoked by **Discovery Agent (Agent 1)** as part of the brownfield assessment workflow. Instead of directly querying Azure subscriptions, it receives a structured resource inventory from the Discovery Agent and performs observability validation on those discovered resources.

### Implementation Approach

**Current Implementation**: `observability_agent_pdf_prompt.py` - Agentic approach with PDF-based knowledge

**Key Characteristics:**
- ✅ Azure AI Agent (gpt-4o-mini) with Semantic Kernel
- ✅ CAF/WAF best practices extracted from PDF documents and embedded in prompts
- ✅ Kernel functions provide resource data access (no Azure API calls)
- ✅ Agent autonomously analyzes resources against best practices
- ✅ Structured output with findings, severity, and recommendations

### Data Source Strategy

**The Observability Agent does NOT query Azure APIs directly.** All observability configuration data is pre-populated by the Discovery Agent in the `DiscoveryInventory` input.

**Division of Responsibilities:**

| Agent | Responsibility | Azure API Calls |
|-------|---------------|-----------------|
| **Discovery Agent (Agent 1)** | Data Collection | ✅ YES - Queries Azure to get diagnostic settings, Log Analytics linkages, alert rules, dependencies |
| **Observability Agent (Agent 5)** | Validation & Analysis | ❌ NO - Parses pre-populated `observability_config` from Discovery Agent input |

**Benefits of This Approach:**
- ✅ **Single Source of Truth**: One comprehensive Azure scan by Discovery Agent
- ✅ **No Duplicate API Calls**: Avoids redundant queries across analysis agents
- ✅ **Better Performance**: Observability Agent focuses on validation logic, not data collection
- ✅ **Consistency**: All agents (2, 3, 4, 5) analyze the same resource snapshot
- ✅ **Separation of Concerns**: Discovery = data collection, Analysis = validation

**Discovery Agent Queries Azure for:**
- Diagnostic settings per resource (`GET /diagnosticSettings`)
- Log Analytics workspaces and linkages (`GET /OperationalInsights/workspaces`)
- Alert rules and thresholds (`GET /Insights/metricAlerts`)
- Application Insights configurations (`GET /Insights/components`)
- Resource dependencies (Azure Resource Graph queries)

**Observability Agent Receives:**
- Pre-populated `observability_config` with all the above data
- Validates against WAF/CAF policies extracted from PDF documents
- Generates findings and recommendations
- Returns assessment report to Discovery Agent

### Validation Baseline

**All observability checks are validated against Azure Well-Architected Framework (WAF) best practices and Microsoft Cloud Adoption Framework (CAF) guidelines extracted from official PDF documents:**

1. **Diagnostic Settings**: Each resource type has defined required log categories and metrics per [Azure Monitor best practices](https://learn.microsoft.com/azure/azure-monitor/essentials/diagnostic-settings)
2. **Log Analytics Workspace**: Centralized logging with appropriate retention policies (30-90 days minimum per compliance requirements)
3. **Application Insights**: Enabled for all App Services, Functions, and containerized workloads with distributed tracing
4. **Alert Rules**: Critical resource metrics (CPU >80%, Memory >85%, availability <99.9%) must have alerts configured
5. **Sentinel Integration**: Security-sensitive resources must send logs to Azure Sentinel for SIEM correlation

**Knowledge Source**: CAF and WAF best practices are extracted from PDF documents (`knowledge/azure-cloud-adoption-framework.pdf`, `knowledge/azure-well-architected.pdf`) and embedded in the agent's prompt for each assessment.
---

## 🏗️ Architecture

### System Block Diagram

```
┌────────────────────────────────────────────────────────────────────────┐
│                    OBSERVABILITY AGENT (Agent 5)                       │
│                   (observability_agent_pdf_prompt.py)                  │
└────────────────────────────────────────────────────────────────────────┘
                                    ▲
                                    │
                  ┌─────────────────┴────────────────┐
                  │ INPUT: DiscoveryInventory (JSON) │
                  │ {                                │
                  │   discovery_id: "disc-001",      │
                  │   subscription_ids: [...],       │
                  │   resources: [{                  │
                  │     id, name, type, location,    │
                  │     observability_config: {      │
                  │       diagnostic_settings: {...} │
                  │       log_analytics_linked: bool │
                  │       application_insights: {...}│
                  │       alert_rules: [...]         │
                  │       sentinel_integration: bool │
                  │     }                            │
                  │   }]                             │
                  │ }                                │
                  └──────────────────────────────────┘
                                    │
                                    ▼
   ┌────────────────────────────────────────────────────────────┐
   │                     main() Function                         │
   │  1. Load CAF/WAF PDFs (knowledge_base_cache.json)          │
   │  2. Extract monitoring best practices                       │
   │  3. Load prompt templates from agent-instructions/          │
   │  4. Create Azure AI Agent with ObservabilityPlugin          │
   │  5. Invoke agent with PDF guidance embedded in prompt       │
   │  6. Return raw agent response                               │
   │  7. Save to output/assessment/                              │
   └────────────────────────────────────────────────────────────┘
          │                                            │
          │                                            │
          ▼                                            ▼
┌─────────────────────────┐        ┌──────────────────────────────────┐
│ PDFKnowledgeBase        │        │ AzureAIAgent (gpt-4o-mini)       │
│ (agents/pdf_knowledge)  │        │ + Semantic Kernel                │
│                         │        │                                  │
│ • Extracts sections from│        │ • Receives embedded PDF guidance │
│   CAF/WAF PDFs          │        │   in assessment prompt           │
│ • Caches to JSON        │        │ • Auto-invokes kernel functions  │
│ • Returns top N sections│        │ • Analyzes compliance gaps       │
│                         │        │ • Returns structured findings    │
│ PDF Sources:            │        └──────────────────────────────────┘
│ - CAF (azure-cloud-     │                       │
│   adoption-framework)   │                       │
│ - WAF (azure-well-      │        ┌──────────────┴──────────────┐
│   architected)          │        │ Prompt Template Components  │
│                         │        │ (agent-instructions/)       │
└─────────────────────────┘        │                             │
                                   │ • agent_system_instructions │
                                   │ • assessment_prompt_template│
                                   │                             │
                                   │ Embedded Knowledge:         │
                                   │ {pdf_guidance}              │
                                   │ {total_resources}           │
                                   └─────────────────────────────┘
                                              │
                                              ▼
        ┌──────────────────────────────────────────────────────────┐
        │      ObservabilityPlugin (agents/plugin.py)               │
        │      Provides Resource Data Access (No Azure APIs)        │
        │                                                           │
        │  ┌──────────────────────────────────────────────────┐   │
        │  │ @kernel_function                                  │   │
        │  │ get_resource_inventory() -> str                   │   │
        │  │                                                    │   │
        │  │   Returns ALL resources as JSON with:             │   │
        │  │   • total_resources count                         │   │
        │  │   • Full list with observability_config           │   │
        │  │                                                    │   │
        │  │   Purpose: Give agent complete overview           │   │
        │  └──────────────────────────────────────────────────┘   │
        │                                                           │
        │  ┌──────────────────────────────────────────────────┐   │
        │  │ @kernel_function                                  │   │
        │  │ analyze_resource_compliance(resource_name) -> str │   │
        │  │                                                    │   │
        │  │   Returns ONE specific resource details:          │   │
        │  │   • Full observability_config                     │   │
        │  │   • Diagnostic settings                           │   │
        │  │   • Alert rules                                   │   │
        │  │                                                    │   │
        │  │   Purpose: Deep dive into specific resource       │   │
        │  └──────────────────────────────────────────────────┘   │
        │                                                           │
        │  Note: Agent decides which functions to call based on    │
        │  system instructions. No orchestrator class.             │
        └──────────────────────────────────────────────────────────┘
                                      │
                    ┌─────────────────┴─────────────────┐
                    │ PROCESSING: Agent Analysis        │
                    │ (No Azure API calls)              │
                    │ - Parse observability_config      │
                    │ - Validate against CAF/WAF PDF    │
                    │ - Generate findings & gaps        │
                    │ - Create recommendations          │
                    └─────────────────┬─────────────────┘
                                      │
                                      ▼
                    ┌─────────────────────────────────────┐
                    │ OUTPUT: Raw Agent Response          │
                    │ {                                   │
                    │   "raw_agent_response": "...text"   │
                    │ }                                   │
                    │                                     │
                    │ Agent returns structured findings:  │
                    │ - FINDING 1: [resource] [issue]     │
                    │   Severity: HIGH/MEDIUM/LOW         │
                    │   Reference: [CAF-X], [WAF-Y]       │
                    │   Recommendation: ...               │
                    │                                     │
                    │ - COMPLIANCE SUMMARY                │
                    │ - TOP 3 RECOMMENDATIONS             │
                    └───────────────────────────────────┘
                                      │
                                      ▼
                         Saved to output/assessment/
                         assessment_agentic_{discovery_id}.json

┌─────────────────────────────────────────────────────────────────┐
│  LEGEND:                                                         │
│  ━━━━━  Data Flow (Input → Processing → Output)                 │
│  ┌───┐  Component/System Block                                  │
│  ▼     Direction of data/control flow                           │
│                                                                  │
│  NOTE: All Azure data collection is performed by Discovery      │
│        Agent. Observability Agent only validates pre-populated  │
│        observability_config from DiscoveryInventory input.      │
└─────────────────────────────────────────────────────────────────┘


### Workflow Sequence

```
1. Load Discovery Data (input/discovery_inventory_{id}.json)
   ↓
2. Load CAF/WAF PDF Knowledge Base
   • Extract monitoring best practices
   • Cache to knowledge/knowledge_base_cache.json
   ↓
3. Load Prompt Templates
   • agent-instructions/agent_system_instructions.txt
   • agent-instructions/assessment_prompt_template.txt
   ↓
4. Create Azure AI Agent
   • Model: gpt-4o-mini
   • System Instructions: Loaded from file
   • Plugin: ObservabilityPlugin with 2 functions
   ↓
5. Format Assessment Prompt
   • Embed PDF guidance sections
   • Add resource count
   • Provide structured output format
   ↓
6. Invoke Agent
   • Agent calls get_resource_inventory() for overview
   • Agent calls analyze_resource_compliance(name) for details
   • Agent analyzes against CAF/WAF best practices
   • Agent generates findings with references
   ↓
7. Return Raw Agent Response
   • Structured text with FINDINGS sections
   • COMPLIANCE SUMMARY
   • TOP 3 RECOMMENDATIONS
   ↓
8. Save Output
   • output/assessment/assessment_agentic_{discovery_id}.json
   • Format: {"raw_agent_response": "..."}
```

---

## 📂 Project Structure

```
observability-agent/
├── agent-instructions/                        # NEW: Externalized prompts
│   ├── assessment_prompt_template.txt         # Main assessment prompt
│   ├── agent_system_instructions.txt          # Agent role/workflow
│   ├── filesearch_assessment_prompt_template.txt
│   ├── filesearch_agent_system_instructions.txt
│   └── README.md                              # Prompt documentation
│
├── agents/
│   ├── __init__.py
│   ├── plugin.py                              # 2 kernel functions
│   ├── models.py                              # Pydantic data models
│   ├── pdf_knowledge.py                       # PDF extraction & caching
│   └── validators.py                          # (not currently used)
│
├── knowledge/                                 # CAF/WAF PDF documents
│   ├── azure-cloud-adoption-framework.pdf
│   ├── azure-well-architected.pdf
│   └── knowledge_base_cache.json              # Extracted sections cache
│
├── input/                                     # Discovery data
│   └── discovery_inventory_*.json
│
├── output/
│   └── assessment/                            # Assessment results
│       ├── assessment_agentic_*.json          # PDF Prompt agent
│       └── assessment_filesearch_*.json       # File Search agent
│
├── docs/
│   ├── ARCHITECTURE.md                        # This file
│   ├── COMPARISON_ANALYSIS.md                 # Agent comparison
│   └── ADO_BACKLOG_TASKS.md                   # Implementation tasks
│
├── observability_agent_pdf_prompt.py          # ⭐ Main implementation
├── observability_agent_filesearch.py          # Alternative approach
├── .env.example                               # Environment template
├── .gitignore
├── README.md                                  # User guide
└── requirements.txt                           # Python dependencies
```

---

## 📥 Input Specifications

> **Note:** The Observability Agent is invoked by **Agent 1: Discovery Agent** as part of the brownfield assessment workflow. It receives a structured inventory of discovered resources rather than querying subscriptions directly.

### 1. Environment Variables

**File:** `.env`

```bash
# ===== Azure AI Foundry Configuration =====
AZURE_AI_AGENT_ENDPOINT=https://<ai-foundry-name>.services.ai.azure.com/api/projects/<project-name>
AZURE_AI_AGENT_MODEL_DEPLOYMENT_NAME=gpt-4o-mini

# ===== Azure Authentication =====
AZURE_TENANT_ID=<tenant-id>

# Optional: Service Principal authentication (if not using managed identity)
# AZURE_CLIENT_ID=<service-principal-client-id>
# AZURE_CLIENT_SECRET=<service-principal-secret>

# ===== Assessment Configuration =====
# Minimum severity level to report (critical, high, medium, low, all)
MIN_SEVERITY_LEVEL=high

# ===== Logging Configuration =====
LOG_LEVEL=INFO
LOG_FORMAT=json  # or 'text'

# ===== OpenTelemetry Tracing =====
ENABLE_TRACING=true
OTEL_EXPORTER_OTLP_ENDPOINT=https://your-collector:4318
```

### 2. Discovery Agent Input Format

The Observability Agent receives input from **Agent 1: Discovery Agent** in the following JSON structure:

**Input Model:**
```python
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class DiscoveredResource(BaseModel):
    """Individual resource discovered by Agent 1"""
    
    resource_id: str = Field(..., description="Full Azure resource ID")
    resource_name: str = Field(..., description="Resource name")
    resource_type: str = Field(..., description="Azure resource type (e.g., Microsoft.Compute/virtualMachines)")
    location: str = Field(..., description="Azure region")
    resource_group: str = Field(..., description="Resource group name")
    subscription_id: str = Field(..., description="Parent subscription ID")
    tags: Optional[Dict[str, str]] = Field(default_factory=dict, description="Resource tags")
    properties: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Resource-specific properties")
    sku: Optional[Dict[str, str]] = Field(None, description="SKU information if applicable")
    identity: Optional[Dict[str, Any]] = Field(None, description="Managed identity configuration")
    
class DiscoveryInventory(BaseModel):
    """Complete inventory output from Discovery Agent (Agent 1)"""
    
    discovery_id: str = Field(..., description="Unique identifier for this discovery run")
    discovery_timestamp: datetime = Field(..., description="When the discovery was performed")
    tenant_id: str = Field(..., description="Azure tenant ID")
    
    subscriptions: List[Dict[str, str]] = Field(
        ..., 
        description="List of subscriptions scanned",
        examples=[[
            {
                "subscription_id": "12345678-1234-1234-1234-123456789abc",
                "subscription_name": "Production",
                "state": "Enabled"
            }
        ]]
    )
    
    resources: List[DiscoveredResource] = Field(
        ..., 
        description="Complete list of discovered resources across all subscriptions"
    )
    
    resource_summary: Dict[str, int] = Field(
        ...,
        description="Summary counts by resource type",
        examples=[{
            "Microsoft.Compute/virtualMachines": 45,
            "Microsoft.Network/networkSecurityGroups": 23,
            "Microsoft.Web/sites": 12,
            "Microsoft.Storage/storageAccounts": 18
        }]
    )
    
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional discovery metadata"
    )

class ObservabilityAssessmentRequest(BaseModel):
    """Request model for observability assessment from Discovery Agent"""
    
    discovery_inventory: DiscoveryInventory = Field(
        ..., 
        description="Complete resource inventory from Agent 1: Discovery Agent"
    )
    
    severity_filter: str = Field(
        default="all",
        description="Minimum severity level: critical, high, medium, low, all"
    )
    
    include_remediation: bool = Field(
        default=True,
        description="Include remediation steps in output"
    )
    
    check_sentinel: bool = Field(
        default=True,
        description="Include Sentinel integration checks"
    )
    
    compliance_baseline: Optional[str] = Field(
        default=None,
        description="Compliance framework: azure_monitor_baseline, pci_dss, hipaa"
    )
    
    focus_resource_types: Optional[List[str]] = Field(
        default=None,
        description="Optionally filter assessment to specific resource types"
    )
```

**Function Signature:**
```python
async def run_assessment(
    discovery_inventory: DiscoveryInventory,
    severity_filter: str = "all",
    include_remediation: bool = True,
    check_sentinel: bool = True,
    compliance_baseline: Optional[str] = None,
    focus_resource_types: Optional[List[str]] = None
) -> dict
```

**Example Input from Discovery Agent:**
```json
{
  "discovery_id": "disc-2024-11-18-001",
  "discovery_timestamp": "2024-11-18T14:00:00.000Z",
  "tenant_id": "87654321-4321-4321-4321-210987654321",
  "subscriptions": [
    {
      "subscription_id": "12345678-1234-1234-1234-123456789abc",
      "subscription_name": "Production",
      "state": "Enabled"
    },
    {
      "subscription_id": "abcdef12-3456-7890-abcd-ef1234567890",
      "subscription_name": "Development",
      "state": "Enabled"
    }
  ],
  "resources": [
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
        "cost-center": "IT-001"
      },
      "properties": {
        "vmSize": "Standard_D4s_v3",
        "osType": "Linux"
      },
      "observability_config": {
        "diagnostic_settings": [
          {
            "name": "diag-law-centralus",
            "logs": [
              {"category": "Administrative", "enabled": true, "retentionDays": 90},
              {"category": "Security", "enabled": true, "retentionDays": 90}
            ],
            "metrics": [
              {"category": "AllMetrics", "enabled": true, "retentionDays": 30}
            ],
            "workspaceId": "/subscriptions/12345.../providers/Microsoft.OperationalInsights/workspaces/law-centralmonitoring"
          }
        ],
        "log_analytics_workspaces": [
          "/subscriptions/12345.../providers/Microsoft.OperationalInsights/workspaces/law-centralmonitoring"
        ],
        "metrics_enabled": true,
        "logs_enabled": true,
        "retention_days": 90,
        "alert_rules": [
          {
            "name": "vm-cpu-high",
            "severity": "Warning",
            "condition": "CPU > 80%",
            "enabled": true
          }
        ]
      },
      "dependencies": [
        "/subscriptions/12345.../providers/Microsoft.Network/networkInterfaces/vm-web-01-nic",
        "/subscriptions/12345.../providers/Microsoft.Network/networkSecurityGroups/nsg-web-01"
      ]
    },
    {
      "resource_id": "/subscriptions/12345678-1234-1234-1234-123456789abc/resourceGroups/rg-prod-web/providers/Microsoft.Network/networkSecurityGroups/nsg-web-01",
      "resource_name": "nsg-web-01",
      "resource_type": "Microsoft.Network/networkSecurityGroups",
      "location": "eastus",
      "resource_group": "rg-prod-web",
      "subscription_id": "12345678-1234-1234-1234-123456789abc",
      "tags": {
        "environment": "production"
      },
      "observability_config": {
        "diagnostic_settings": [],
        "log_analytics_workspaces": [],
        "metrics_enabled": false,
        "logs_enabled": false,
        "retention_days": null
      },
      "dependencies": []
    }
  ],
  "resource_summary": {
    "Microsoft.Compute/virtualMachines": 45,
    "Microsoft.Network/networkSecurityGroups": 23,
    "Microsoft.Web/sites": 12,
    "Microsoft.Storage/storageAccounts": 18,
    "Microsoft.Sql/servers": 8
  },
  "metadata": {
    "total_resources": 106,
    "total_subscriptions": 2,
    "discovery_method": "AzOps + MCP"
  }
}
```

**Example Usage:**
```python
from agents.models import ObservabilityAssessmentRequest, DiscoveryInventory

# Receive inventory from Discovery Agent
discovery_data = {
    "discovery_id": "disc-2024-11-18-001",
    "discovery_timestamp": "2024-11-18T14:00:00.000Z",
    "tenant_id": "87654321-4321-4321-4321-210987654321",
    "subscriptions": [...],
    "resources": [...],
    "resource_summary": {...},
    "metadata": {...}
}

# Parse into Pydantic model
inventory = DiscoveryInventory(**discovery_data)

# Create assessment request
request = ObservabilityAssessmentRequest(
    discovery_inventory=inventory,
    severity_filter="high",
    compliance_baseline="azure_monitor_baseline",
    focus_resource_types=[
        "Microsoft.Compute/virtualMachines",
        "Microsoft.Network/networkSecurityGroups"
    ]
)

# Run assessment
result = await run_assessment(
    discovery_inventory=request.discovery_inventory,
    severity_filter=request.severity_filter,
    include_remediation=request.include_remediation,
    check_sentinel=request.check_sentinel,
    compliance_baseline=request.compliance_baseline,
    focus_resource_types=request.focus_resource_types
)
```

---

## 📤 Output Specifications

### Actual Output Format

The observability agent returns a **simple JSON structure** containing the raw agent response. The agent generates structured findings within the text response, but the output wrapper is minimal.

**File:** `output/assessment/assessment_agentic_{discovery_id}.json`

```json
{
  "raw_agent_response": "...full agent response text..."
}
```

### Agent Response Structure (within raw_agent_response)

The agent generates structured text output following this format:

```
FINDING 1: [Resource Name] - [Issue Description]
Severity: HIGH/MEDIUM/LOW
CAF/WAF Reference: [CAF-3], [WAF-7]
Details: ...
Recommendation: ...
Business Impact: ...

FINDING 2: ...
...

COMPLIANCE SUMMARY:
- Total Resources: 100
- Compliant: 65 (65%)
- Non-Compliant: 35 (35%)
- Critical Issues: 8
- High Priority: 22

TOP 3 RECOMMENDATIONS:
1. [Priority Action]
   Impact: ...
   Effort: LOW/MEDIUM/HIGH
   
2. [Second Priority]
   ...
   
3. [Third Priority]
   ...
```

### Real Example Output

**File:** `output/assessment/assessment_agentic_disc-test-001.json`

```json
{
  "raw_agent_response": "FINDING 1: law-disc-test-002 - Non-compliant Log Analytics Workspace Retention\nSeverity: HIGH\nCAF/WAF Reference: [CAF-3], [WAF-7]\nDetails: The Log Analytics workspace 'law-disc-test-002' has a retention period of 30 days. According to [CAF-3] and [WAF-7], production workspaces should maintain a minimum retention of 90 days to support compliance audits, security investigations, and long-term trend analysis.\nRecommendation: Increase the retention period to at least 90 days to align with cloud adoption framework guidelines and well-architected framework best practices.\nBusiness Impact: Short retention periods increase risk during compliance audits and limit the ability to investigate security incidents that occurred beyond 30 days.\n\nFINDING 2: All 3 resources missing diagnostic settings\nSeverity: CRITICAL\nCAF/WAF Reference: [CAF-5], [WAF-2]\nDetails: None of the 3 discovered resources have diagnostic settings enabled. This violates fundamental monitoring requirements outlined in [CAF-5] and [WAF-2], leaving the environment without visibility into resource health, performance, and security events.\nRecommendation: Enable diagnostic settings on all resources, routing logs to the Log Analytics workspace 'law-disc-test-002'. At minimum, enable administrative, security, and service health logs.\nBusiness Impact: Without diagnostic settings, you cannot detect security incidents, troubleshoot performance issues, or demonstrate compliance with regulatory frameworks (PCI DSS, HIPAA, SOC 2).\n\nFINDING 3: No Application Insights configured for web/function apps\nSeverity: MEDIUM\nCAF/WAF Reference: [CAF-4], [WAF-8]\nDetails: The environment contains no Application Insights resources. [CAF-4] and [WAF-8] recommend implementing distributed tracing for all application workloads to enable end-to-end performance monitoring and rapid troubleshooting.\nRecommendation: Deploy Application Insights for web applications and Azure Functions, linking them to workspace 'law-disc-test-002' for unified analytics.\nBusiness Impact: Lack of Application Insights increases mean time to resolution (MTTR) for application issues and prevents proactive performance optimization.\n\nCOMPLIANCE SUMMARY:\n- Total Resources Assessed: 3\n- Compliant: 0 (0%)\n- Non-Compliant: 3 (100%)\n- Critical Issues: 1 (missing diagnostic settings)\n- High Priority: 1 (workspace retention)\n- Medium Priority: 1 (Application Insights)\n\nTOP 3 RECOMMENDATIONS:\n\n1. ENABLE DIAGNOSTIC SETTINGS IMMEDIATELY (Critical)\n   Impact: Enables security monitoring, compliance auditing, and operational visibility\n   Effort: LOW - Use Azure Policy to bulk-enable across all resources\n   Timeline: Complete within 1 week\n\n2. INCREASE LOG ANALYTICS RETENTION TO 90 DAYS (High)\n   Impact: Supports compliance requirements and security investigations\n   Effort: LOW - Single configuration change per workspace\n   Timeline: Complete within 1 week\n\n3. DEPLOY APPLICATION INSIGHTS FOR APPLICATION WORKLOADS (Medium)\n   Impact: Improves troubleshooting speed and application reliability\n   Effort: MEDIUM - Requires application code instrumentation\n   Timeline: Complete within 2-4 weeks"
}
```

### Comparison with Alternative Approach

**File Search Agent Output** (`observability_agent_filesearch.py`) produces similar structure but with less specific CAF/WAF citations:

```json
{
  "raw_agent_response": "Based on the analysis of the discovery data...\n\n**Observability Assessment**\n\n1. **Log Analytics Workspace**\n   - Workspace 'law-disc-test-002' has 30-day retention\n   - Recommendation: Increase to 90 days per best practices\n\n..."
}
```

**Key Difference**: PDF Prompt agent includes explicit `[CAF-3]` style references linking findings to specific sections of the Cloud Adoption Framework and Well-Architected Framework documents. This provides better traceability and enables users to deep-dive into the referenced best practices.

### Why Simple Output Format?

The simple `{"raw_agent_response": "..."}` wrapper was chosen because:

1. ✅ **Agent handles structuring**: The AI agent generates well-formatted findings based on prompt instructions
2. ✅ **Flexibility**: No rigid schema enforcement allows agent to adapt output based on findings
3. ✅ **Human-readable**: Findings are in natural language with clear structure
4. ✅ **Easy to extend**: Future parsing into structured objects can be added without breaking existing workflow
5. ✅ **Focus on quality**: Agent focuses on analysis quality rather than fitting predefined JSON schema

**Future Enhancement**: The `parse_agent_response_to_findings()` function exists in the codebase (lines 37-113 of `observability_agent_pdf_prompt.py`) but is not currently used. This function could be activated to parse the raw response into structured `Finding` objects if structured output becomes required.
      "azure_monitor_mcp"
    ]
  }
}
```

---

## ⚙️ Kernel Functions (Plugin)

### ObservabilityPlugin Class

**File:** `agents/plugin.py`

The ObservabilityPlugin provides 2 simple kernel functions that give the Azure AI Agent access to resource data. These functions do **NOT** query Azure APIs or perform validation—they simply return resource data. The agent performs all validation logic using CAF/WAF knowledge embedded in its prompt.

```python
from semantic_kernel.functions import kernel_function
from typing import List, Annotated
import json
from agents.models import Resource

class ObservabilityPlugin:
    """
    Semantic Kernel plugin providing resource data access to Azure AI Agent.
    Functions provide read-only access to pre-populated resource inventory.
    No Azure API calls or validation logic - agent handles all analysis.
    """
    
    def __init__(self, resources: List[Resource]):
        """
        Initialize plugin with resource inventory from Discovery Agent.
        
        Args:
            resources: List of Resource objects with observability_config populated
        """
        self.resources = resources
    
    @kernel_function(
        name="get_resource_inventory",
        description="""Returns complete resource inventory as JSON.
        Use this to get an overview of all discovered Azure resources.
        Each resource includes observability_config with diagnostic settings,
        Log Analytics linkages, Application Insights, and alert rules.
        Returns: JSON with total_resources count and full resource list."""
    )
    def get_resource_inventory(
        self
    ) -> Annotated[str, "JSON string with complete resource inventory"]:
        """
        Returns ALL resources as JSON for agent analysis.
        
        Output Structure:
        {
            "total_resources": 100,
            "resources": [
                {
                    "name": "vm-web-01",
                    "type": "Microsoft.Compute/virtualMachines",
                    "location": "eastus",
                    "resource_group": "rg-prod",
                    "subscription_id": "...",
                    "observability_config": {
                        "diagnostic_settings": {...},
                        "log_analytics_linked": true,
                        "application_insights": {...},
                        "alert_rules": [...],
                        "sentinel_integration": false
                    },
                    "tags": {...}
                },
                ...
            ]
        }
        """
        # Serialize all resources to JSON
        resource_dicts = [r.model_dump() for r in self.resources]
        return json.dumps({
            "total_resources": len(self.resources),
            "resources": resource_dicts
        }, indent=2)
    
    @kernel_function(
        name="analyze_resource_compliance",
        description="""Returns detailed configuration for ONE specific resource by name.
        Use this when you need deep details about a specific resource's observability setup.
        Provide the resource name to get full observability_config details.
        Returns: JSON with resource details or error if not found."""
    )
    def analyze_resource_compliance(
        self,
        resource_name: Annotated[str, "Exact name of the resource to analyze"]
    ) -> Annotated[str, "JSON string with resource details or error message"]:
        """
        Returns detailed configuration for a specific resource.
        
        Input:
        - resource_name: Exact resource name (e.g., "vm-web-01")
        
        Output Structure (if found):
        {
            "resource_name": "vm-web-01",
            "resource_type": "Microsoft.Compute/virtualMachines",
            "location": "eastus",
            "resource_group": "rg-prod",
            "subscription_id": "...",
            "observability_config": {
                "diagnostic_settings": {
                    "enabled": true,
                    "log_analytics_workspace_id": "...",
                    "categories": ["Administrative", "Security", "ServiceHealth"],
                    "metrics": ["AllMetrics"],
                    "retention_days": 90
                },
                "log_analytics_linked": true,
                "application_insights": {
                    "enabled": false
                },
                "alert_rules": [
                    {
                        "name": "High CPU",
                        "metric": "Percentage CPU",
                        "threshold": 80,
                        "severity": "warning"
                    }
                ],
                "sentinel_integration": false
            },
            "tags": {
                "Environment": "Production",
                "CostCenter": "IT-OPS"
            }
        }
        
        Output (if not found):
        {
            "error": "Resource 'vm-web-99' not found in inventory"
        }
        """
        # Find resource by name
        for resource in self.resources:
            if resource.name == resource_name:
                return json.dumps(resource.model_dump(), indent=2)
        
        return json.dumps({
            "error": f"Resource '{resource_name}' not found in inventory"
        })
        pass
    
    @kernel_function(
        name="check_sentinel_integration",
        description="""Validates Azure Sentinel (Microsoft Sentinel) integration from discovered resources.
        Checks Sentinel workspace connectivity, data connectors, and log ingestion.
        Identifies missing data connectors for Azure services and validates security log flow.
        Returns JSON with Sentinel integration validation results.
        Works with Sentinel workspaces and resources from Discovery inventory."""
    )
    async def check_sentinel_integration(
        self,
        resources_json: Annotated[str, "JSON array of resources from Discovery Agent inventory"],
        subscription_ids: Annotated[str, "Comma-separated list of subscription IDs from Discovery inventory"]
    ) -> Annotated[str, "JSON string with Sentinel integration validation report"]:
        """
        Validates Azure Sentinel integration and security log ingestion.
        
        Input Parameters:
        - resources_json: JSON string containing discovered resources (filters for Sentinel workspaces)
        - subscription_ids: Comma-separated subscription IDs to check for Sentinel
        
        Output Structure:
        {
            "sentinel_enabled": true,
            "sentinel_workspaces": [
                {
                    "workspace_id": "/subscriptions/.../workspaces/sentinel-prod",
                    "name": "sentinel-prod",
                    "location": "eastus",
                    "enabled_data_connectors": [
                        "Azure Activity",
                        "Azure Active Directory",
                        "Azure Firewall",
                        "Microsoft Defender for Cloud"
                    ],
                    "missing_recommended_connectors": [
                        "Azure Key Vault",
                        "Azure Storage"
                    ],
                    "log_ingestion_status": {
                        "AzureActivity": {"status": "healthy", "last_received": "2024-11-18T14:25:00Z"},
                        "SecurityEvent": {"status": "healthy", "last_received": "2024-11-18T14:28:00Z"}
                    }
                }
            ],
            "resources_not_sending_security_logs": [
                {
                    "resource_id": "/subscriptions/.../keyVaults/kv-prod",
                    "resource_type": "Microsoft.KeyVault/vaults",
                    "recommended_connector": "Azure Key Vault"
                }
            ],
            "recommendations": [
                {
                    "priority": "critical",
                    "description": "Enable Azure Key Vault data connector",
                    "affected_resources_count": 3
                }
            ]
        }
        """
        # Implementation uses Azure Sentinel MCP (if available)
        pass
```

### Function Return Format

All kernel functions return **JSON strings** with this structure:

```python
{
    "success": bool,           # Operation success status
    "data": dict,              # Function-specific data (see each function above)
    "errors": list,            # List of errors encountered (if any)
    "timestamp": str,          # ISO 8601 timestamp
    "execution_time_ms": int   # Function execution time
}
```

---

## 🎯 Policy Validation Engine

The Observability Agent validates resources against Azure Well-Architected Framework (WAF) and Cloud Adoption Framework (CAF) best practices. **No Azure API calls are made** - all validation is performed on pre-populated `observability_config` data from Discovery Agent.

### Validation Policies

**File:** `agents/policies.py`

```python
"""
Observability validation policies based on Azure WAF and CAF best practices.
All validation is performed on pre-populated data - no Azure API calls.
"""

from typing import Dict, Any, List
from dataclasses import dataclass


@dataclass
class DiagnosticSettingsPolicy:
    """Validate diagnostic settings against WAF best practices"""
    
    # Required log categories per resource type (from Azure Monitor docs)
    REQUIRED_LOG_CATEGORIES = {
        "Microsoft.Compute/virtualMachines": ["Administrative", "Security"],
        "Microsoft.Network/networkSecurityGroups": ["NetworkSecurityGroupEvent"],
        "Microsoft.Web/sites": ["AppServiceHTTPLogs", "AppServiceConsoleLogs"],
        "Microsoft.Sql/servers/databases": ["SQLSecurityAuditEvents"],
        "Microsoft.KeyVault/vaults": ["AuditEvent"],
    }
    
    # Minimum retention days by environment
    MIN_RETENTION_DAYS = {
        "production": 90,
        "staging": 60,
        "development": 30,
    }
    
    @staticmethod
    def validate(resource: Dict[str, Any]) -> List[str]:
        """
        Validate diagnostic settings from observability_config
        
        Args:
            resource: DiscoveredResource dict with observability_config populated
            
        Returns:
            List of findings (empty if compliant)
        """
        findings = []
        obs_config = resource.get("observability_config", {})
        
        # Check if diagnostic settings exist
        if not obs_config.get("diagnostic_settings"):
            return [f"Missing diagnostic settings on {resource['resource_name']}"]
        
        # Validate log categories
        resource_type = resource["resource_type"]
        if resource_type in DiagnosticSettingsPolicy.REQUIRED_LOG_CATEGORIES:
            required_categories = set(DiagnosticSettingsPolicy.REQUIRED_LOG_CATEGORIES[resource_type])
            
            diag_setting = obs_config["diagnostic_settings"][0]
            enabled_logs = {
                log["category"]
                for log in diag_setting.get("logs", [])
                if log.get("enabled", False)
            }
            
            missing = required_categories - enabled_logs
            if missing:
                findings.append(
                    f"Missing log categories on {resource['resource_name']}: {', '.join(missing)}"
                )
        
        # Validate retention
        environment = resource.get("tags", {}).get("environment", "development")
        min_retention = DiagnosticSettingsPolicy.MIN_RETENTION_DAYS.get(environment, 30)
        actual_retention = obs_config.get("retention_days", 0)
        
        if actual_retention < min_retention:
            findings.append(
                f"Insufficient retention on {resource['resource_name']}: "
                f"{actual_retention} days (minimum: {min_retention} for {environment})"
            )
        
        return findings


@dataclass
class AlertCoveragePolicy:
    """Validate alert coverage for critical resources"""
    
    # Resource types requiring alerts
    CRITICAL_RESOURCE_TYPES = [
        "Microsoft.Compute/virtualMachines",
        "Microsoft.Web/sites",
        "Microsoft.Sql/servers",
    ]
    
    @staticmethod
    def validate(resources: List[Dict[str, Any]]) -> List[str]:
        """Validate alert rules from observability_config"""
        findings = []
        
        for resource in resources:
            if resource["resource_type"] not in AlertCoveragePolicy.CRITICAL_RESOURCE_TYPES:
                continue
            
            obs_config = resource.get("observability_config", {})
            alert_rules = obs_config.get("alert_rules", [])
            
            if not alert_rules:
                findings.append(
                    f"Critical resource {resource['resource_name']} has no alert rules"
                )
        
        return findings
```

---

## 🧩 Data Models

**File:** `agents/models.py`

```python
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime

# ===== Discovery Agent Input Models =====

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
    
    resource_id: str = Field(..., description="Full Azure resource ID")
    resource_name: str = Field(..., description="Resource name")
    resource_type: str = Field(..., description="Azure resource type (e.g., Microsoft.Compute/virtualMachines)")
    location: str = Field(..., description="Azure region")
    resource_group: str = Field(..., description="Resource group name")
    subscription_id: str = Field(..., description="Parent subscription ID")
    tags: Optional[Dict[str, str]] = Field(default_factory=dict, description="Resource tags")
    properties: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Resource-specific properties")
    sku: Optional[Dict[str, str]] = Field(None, description="SKU information if applicable")
    identity: Optional[Dict[str, Any]] = Field(None, description="Managed identity configuration")
    
    # Observability-specific fields from Discovery Agent
    observability_config: Optional[ObservabilityConfiguration] = Field(
        None,
        description="Observability configuration for monitoring validation"
    )
    
    arm_template: Optional[Dict[str, Any]] = Field(
        None,
        description="ARM template representation of the resource"
    )
    
    dependencies: Optional[List[str]] = Field(
        default_factory=list,
        description="Resource IDs of dependent resources"
    )

class DiscoveryInventory(BaseModel):
    """Complete inventory output from Discovery Agent (Agent 1)"""
    
    discovery_id: str = Field(..., description="Unique identifier for this discovery run")
    discovery_timestamp: datetime = Field(..., description="When the discovery was performed")
    tenant_id: str = Field(..., description="Azure tenant ID")
    
    subscriptions: List[Dict[str, str]] = Field(
        ..., 
        description="List of subscriptions scanned with id, name, and state"
    )
    
    resources: List[DiscoveredResource] = Field(
        ..., 
        description="Complete list of discovered resources across all subscriptions"
    )
    
    resource_summary: Dict[str, int] = Field(
        ...,
        description="Summary counts by resource type"
    )
    
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional discovery metadata"
    )

class ObservabilityAssessmentRequest(BaseModel):
    """Request model for observability assessment from Discovery Agent"""
    
    discovery_inventory: DiscoveryInventory = Field(
        ..., 
        description="Complete resource inventory from Agent 1: Discovery Agent"
    )
    
    severity_filter: str = Field(
        default="all",
        description="Minimum severity level: critical, high, medium, low, all"
    )
    
    include_remediation: bool = Field(
        default=True,
        description="Include remediation steps in output"
    )
    
    check_sentinel: bool = Field(
        default=True,
        description="Include Sentinel integration checks"
    )
    
    compliance_baseline: Optional[str] = Field(
        default=None,
        description="Compliance framework: azure_monitor_baseline, pci_dss, hipaa"
    )
    
    focus_resource_types: Optional[List[str]] = Field(
        default=None,
        description="Optionally filter assessment to specific resource types"
    )

# ===== Observability Assessment Output Models =====

class SeverityLevel(str, Enum):
    """Severity levels for findings"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class FindingCategory(str, Enum):
    """Categories of observability findings"""
    DIAGNOSTIC_SETTINGS = "diagnostic_settings"
    LOG_ANALYTICS = "log_analytics"
    APPLICATION_INSIGHTS = "application_insights"
    ALERT_COVERAGE = "alert_coverage"
    SENTINEL_INTEGRATION = "sentinel_integration"

class RemediationMethod(str, Enum):
    """Remediation implementation methods"""
    AZURE_CLI = "azure_cli"
    POWERSHELL = "powershell"
    ARM_TEMPLATE = "arm_template"
    BICEP = "bicep"
    PORTAL = "portal"

class Remediation(BaseModel):
    """Remediation steps for a finding"""
    method: RemediationMethod
    command: Optional[str] = None
    template: Optional[Dict[str, Any]] = None
    documentation_url: Optional[str] = None

class ComplianceImpact(BaseModel):
    """Compliance framework impact"""
    frameworks: List[str] = Field(default_factory=list)
    controls: List[str] = Field(default_factory=list)

class Finding(BaseModel):
    """Individual observability finding"""
    finding_id: str
    severity: SeverityLevel
    category: FindingCategory
    resource_type: str
    resource_count: int
    description: str
    affected_resources: List[str] = Field(default_factory=list)
    recommendation: str
    remediation: Optional[Remediation] = None
    compliance_impact: Optional[ComplianceImpact] = None

class AssessmentSummary(BaseModel):
    """Summary statistics for assessment"""
    total_resources_scanned: int
    resources_with_diagnostics: int
    resources_without_diagnostics: int
    compliance_percentage: float = Field(ge=0, le=100)
    critical_gaps: int = 0
    high_priority_gaps: int = 0
    medium_priority_gaps: int = 0
    low_priority_gaps: int = 0

class Recommendation(BaseModel):
    """High-level recommendation"""
    priority: int
    title: str
    description: str
    estimated_effort: str  # low, medium, high
    potential_impact: str

class AssessmentScope(BaseModel):
    """Scope of the assessment"""
    resource_groups: Optional[List[str]] = None
    resource_types_filtered: Optional[List[str]] = None

class AssessmentMetadata(BaseModel):
    """Assessment execution metadata"""
    agent_version: str = "1.0.0"
    execution_duration_seconds: float
    mcp_tools_used: List[str] = Field(default_factory=list)

class AssessmentReport(BaseModel):
    """Complete observability assessment report"""
    assessment_id: str
    timestamp: datetime
    subscription_id: str
    assessment_scope: AssessmentScope
    summary: AssessmentSummary
    findings: List[Finding]
    recommendations: List[Recommendation]
    metadata: AssessmentMetadata
```

---

## 🔍 Implementation Details

### Main Orchestrator Agent

**File:** `agents/observability_orchestrator_agent.py`

```python
import asyncio
import logging
from datetime import datetime
from typing import Optional, List
from azure.identity.aio import DefaultAzureCredential
from semantic_kernel.agents import AzureAIAgent, AzureAIAgentSettings, AzureAIAgentThread
from agents.observability_plugin import ObservabilityPlugin
from agents.mcp_tools import MCPToolsClient
from agents.models import AssessmentReport, AssessmentRequest
from agents.logging_config import get_logger
from agents.tracing_config import trace_async_function

logger = get_logger(__name__)

class ObservabilityOrchestrator:
    """
    Main orchestrator for Azure observability assessments.
    Coordinates the assessment workflow using AzureAIAgent and ObservabilityPlugin.
    """
    
    def __init__(self):
        self.settings = AzureAIAgentSettings()
        self.mcp_client = None
        self.plugin = None
    
    @trace_async_function("run_assessment")
    async def run_assessment(
        self,
        request: AssessmentRequest
    ) -> AssessmentReport:
        """
        Execute comprehensive observability assessment.
        
        Args:
            request: Assessment request with scope and filters
            
        Returns:
            Structured assessment report
        """
        start_time = datetime.now()
        assessment_id = f"obs-{start_time.strftime('%Y-%m-%d')}-{hash(str(request)) % 1000:03d}"
        
        logger.info(f"Starting assessment {assessment_id} for subscription {request.subscription_id}")
        
        async with DefaultAzureCredential() as creds:
            # Initialize MCP tools client
            self.mcp_client = MCPToolsClient(
                endpoint=self.settings.endpoint,
                credential=creds
            )
            
            # Initialize plugin with MCP client
            self.plugin = ObservabilityPlugin(self.mcp_client)
            
            async with AzureAIAgent.create_client(credential=creds) as client:
                # Create agent with observability plugin
                agent_definition = await client.agents.create_agent(
                    model=self.settings.model_deployment_name,
                    name="ObservabilityAgent",
                    instructions=self._get_agent_instructions()
                )
                
                agent = AzureAIAgent(
                    client=client,
                    definition=agent_definition,
                    plugins=[self.plugin]
                )
                
                thread = None
                
                try:
                    # Build assessment query
                    assessment_query = self._build_assessment_query(request)
                    
                    logger.info("Executing assessment query")
                    
                    # Execute assessment via agent
                    response = await agent.get_response(
                        messages=assessment_query,
                        thread=thread
                    )
                    
                    thread = response.thread
                    
                    # Parse and structure response
                    report = self._parse_response(
                        response=response,
                        request=request,
                        assessment_id=assessment_id,
                        start_time=start_time
                    )
                    
                    logger.info(f"Assessment {assessment_id} completed successfully")
                    return report
                    
                finally:
                    # Cleanup
                    if thread:
                        await thread.delete()
                    await client.agents.delete_agent(agent.id)
    
    def _get_agent_instructions(self) -> str:
        """Get detailed instructions for the agent"""
        return """You are an Azure Observability Expert specializing in monitoring and diagnostics assessment.

Your role is to analyze Azure infrastructure and identify gaps in observability coverage.

**Assessment Areas:**
1. Diagnostic Settings - Validate log collection configuration
2. Log Analytics - Check workspace setup and data sources
3. Application Insights - Verify App Insights linkage
4. Alert Coverage - Ensure critical resources have monitoring alerts
5. Sentinel Integration - Validate security log ingestion

**Output Requirements:**
- Provide specific resource IDs for all findings
- Assign severity levels (critical, high, medium, low)
- Include actionable remediation steps
- Calculate compliance percentages
- Prioritize findings by business impact

**Response Format:**
Return a structured JSON report with:
- Summary statistics
- Detailed findings list
- Remediation recommendations
- Compliance metrics

Be concise but thorough. Focus on actionable insights."""
    
    def _build_assessment_query(self, request: AssessmentRequest) -> str:
        """Build the assessment query for the agent"""
        query = f"""
Perform a comprehensive Azure observability assessment for:

**Subscription ID:** {request.subscription_id}
"""
        
        if request.resource_groups:
            query += f"\n**Resource Groups:** {', '.join(request.resource_groups)}"
        
        if request.resource_types:
            query += f"\n**Resource Types Filter:** {', '.join(request.resource_types)}"
        
        query += f"""

**Execute these validation checks:**

1. **check_diagnostic_settings** - Validate diagnostic settings on all resources
   - Identify resources without log collection enabled
   - Check retention policies
   - Verify destination configuration (Log Analytics, Event Hub, Storage)

2. **validate_log_analytics** - Assess Log Analytics workspace configurations
   - List all workspaces and their settings
   - Check retention and quota settings
   - Identify orphaned or misconfigured workspaces

3. **check_application_insights** - Validate Application Insights setup
   - List all App Insights instances
   - Check workspace linkage
   - Identify unlinked instances

4. **validate_alert_coverage** - Assess alert rule coverage
   - Identify resources without baseline alerts
   - Validate alert thresholds
   - Check action group configurations

"""
        
        if request.check_sentinel:
            query += """
5. **check_sentinel_integration** - Validate Sentinel integration
   - Check Sentinel workspace connectivity
   - Verify data connector configuration
   - Validate security log ingestion
"""
        
        query += f"""

**Filtering:**
- Minimum severity level: {request.severity_filter}
- Include remediation steps: {request.include_remediation}

**Output Format:**
Return a structured JSON report with all findings, severity levels, affected resources, and remediation recommendations.
"""
        
        return query
    
    def _parse_response(
        self,
        response,
        request: AssessmentRequest,
        assessment_id: str,
        start_time: datetime
    ) -> AssessmentReport:
        """
        Parse agent response into structured AssessmentReport
        
        Args:
            response: Agent response object
            request: Original assessment request
            assessment_id: Unique assessment identifier
            start_time: Assessment start timestamp
            
        Returns:
            Structured AssessmentReport object
        """
        # Extract JSON from agent response
        # Parse findings, calculate metrics
        # Build AssessmentReport model
        
        # Implementation here - parse response.content
        # Extract JSON, validate with Pydantic models
        # Calculate summary statistics
        
        pass
```

---

## 📊 Logging & Tracing

### Logging Configuration

**File:** `agents/logging_config.py`

```python
import logging
import sys
from typing import Optional

def get_logger(name: str) -> logging.Logger:
    """
    Get configured logger instance
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Configured logger
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        # Configure handler
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    
    return logger
```

### Tracing Configuration

**File:** `agents/tracing_config.py`

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from functools import wraps
import asyncio

# Initialize tracer provider
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

def trace_async_function(span_name: str):
    """Decorator for tracing async functions"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            with tracer.start_as_current_span(span_name):
                return await func(*args, **kwargs)
        return wrapper
    return decorator

def trace_function(span_name: str):
    """Decorator for tracing sync functions"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            with tracer.start_as_current_span(span_name):
                return func(*args, **kwargs)
        return wrapper
    return decorator
```

---

## 🔒 Security & Permissions

### Required Azure RBAC Roles

**Minimum Read Permissions:**
```bash
# On target subscription(s)
az role assignment create \
  --assignee <service-principal-id> \
  --role "Reader" \
  --scope /subscriptions/<subscription-id>

az role assignment create \
  --assignee <service-principal-id> \
  --role "Monitoring Reader" \
  --scope /subscriptions/<subscription-id>

# On Log Analytics workspaces
az role assignment create \
  --assignee <service-principal-id> \
  --role "Log Analytics Reader" \
  --scope <workspace-resource-id>

# On Sentinel workspaces (if applicable)
az role assignment create \
  --assignee <service-principal-id> \
  --role "Azure Sentinel Reader" \
  --scope <sentinel-workspace-id>
```

### Secrets Management

All sensitive configuration stored in Azure Key Vault:
- Azure AI Foundry endpoint
- Service principal credentials (if used)
- MCP server connection strings

---

## 📦 Dependencies

**File:** `requirements.txt`

```txt
# Core AI/ML
semantic-kernel==1.15.0
pydantic==2.9.2
python-dotenv>=1.0.0

# Azure SDKs
azure-identity>=1.15.0
azure-ai-projects>=1.0.0b7
azure-mgmt-monitor>=6.0.0
azure-mgmt-loganalytics>=13.0.0
azure-mgmt-resourcegraph>=8.0.0
azure-mgmt-security>=5.0.0

# Observability
opentelemetry-api>=1.20.0
opentelemetry-sdk>=1.20.0
opentelemetry-exporter-otlp>=1.20.0

# Utilities
aiohttp>=3.8.0
```

---

## 📝 Implementation Status & Roadmap

### ✅ What's Implemented (Current v1.0)

**observability_agent_pdf_prompt.py** - Production-ready agentic approach:

- ✅ **PDF Knowledge Base**: Extracts CAF/WAF best practices from PDFs with caching
- ✅ **2-Function Plugin**: `get_resource_inventory()` and `analyze_resource_compliance()`
- ✅ **Azure AI Agent**: Integration with gpt-4o-mini via Azure AI Foundry
- ✅ **Externalized Prompts**: Prompt templates in `agent-instructions/` folder
- ✅ **Structured Findings**: Agent generates findings with CAF/WAF references
- ✅ **Simple Output**: Raw agent response in JSON wrapper
- ✅ **Comparison Analysis**: Documented PDF Prompt vs File Search approaches

**Supporting Files**:
- ✅ **Data Models**: Pydantic models in `agents/models.py`
- ✅ **PDF Extraction**: `agents/pdf_knowledge.py` with caching
- ✅ **Agent Instructions**: 4 prompt templates documented in `agent-instructions/`
- ✅ **ADO Backlog**: 47 detailed tasks for enterprise implementation

### ⚠️ What's Documented But Not Implemented

The following items appear in this architecture document but **are not implemented** in the current codebase:

- ❌ **ObservabilityOrchestrator Class**: No orchestrator class exists (just `main()` function)
- ❌ **5 Specialized Kernel Functions**: Only 2 simple data access functions implemented
  - ❌ `check_diagnostic_settings()` - Not implemented
  - ❌ `validate_log_analytics()` - Not implemented
  - ❌ `check_application_insights()` - Not implemented
  - ❌ `validate_alert_coverage()` - Not implemented
  - ❌ `check_sentinel_integration()` - Not implemented
- ❌ **MCP Client Integration**: Explored but rejected by user
- ❌ **Policy Validation Classes**: No `DiagnosticSettingsPolicy`, `AlertCoveragePolicy`, etc.
- ❌ **Structured Output Schema**: Returns simple dict, not complex JSON schema
- ❌ **Azure API Integration**: No direct Azure queries (relies on Discovery Agent data)
- ❌ **Response Parsing**: `parse_agent_response_to_findings()` exists but not used
- ❌ **Logging/Tracing Infrastructure**: Basic Python logging only
- ❌ **Unit Tests**: Test files not created

### 🔮 Future Roadmap

**Phase 1: Enhanced Validation (if needed)**
- Implement the 5 specialized kernel functions with actual validation logic
- Add policy classes for WAF/CAF compliance checking
- Enable structured output parsing using existing `parse_agent_response_to_findings()`

**Phase 2: Enterprise Features**
- Add comprehensive logging and OpenTelemetry tracing
- Create ObservabilityOrchestrator class for workflow management
- Implement retry logic and error handling
- Add progress tracking for long-running assessments

**Phase 3: Integration & Automation**
- Azure DevOps integration for automated assessment runs
- Bicep/ARM template generation for remediation
- Azure Policy integration for compliance enforcement
- Real-time monitoring dashboard

**Phase 4: Advanced Analytics**
- Trend analysis across multiple assessment runs
- Cost impact estimation for recommendations
- Custom policy framework for organization-specific requirements
- Integration with Azure Advisor recommendations

### 🎯 Current Recommendation

**Use `observability_agent_pdf_prompt.py`** - The PDF Prompt approach has been validated through comparison analysis and produces superior results with:

- ✅ Better CAF/WAF citations (`[CAF-3]`, `[WAF-7]`)
- ✅ Professional structured output
- ✅ Business impact explanations
- ✅ Traceable recommendations
- ✅ 100% coverage in comparison testing

The simple 2-function architecture is sufficient for current needs. The complex 5-function design can be implemented later if specific validation logic becomes necessary.

---

## ✅ Implementation Checklist

### Phase 1: Core Setup ✅ COMPLETE
- [x] Create project structure
- [x] Define Pydantic models (`agents/models.py`)
- [x] Create environment template (`.env.example`)
- [x] Write README with setup instructions

### Phase 2: Plugin Development ✅ COMPLETE (Simplified)
- [x] Implement `get_resource_inventory()` - Returns all resources as JSON
- [x] Implement `analyze_resource_compliance()` - Returns one resource details
- [ ] ~~Implement 5 specialized validation functions~~ - Not needed for current approach

### Phase 3: Knowledge Base ✅ COMPLETE
- [x] Implement PDF extraction (`agents/pdf_knowledge.py`)
- [x] Add caching to `knowledge/knowledge_base_cache.json`
- [x] Externalize prompts to `agent-instructions/`
- [x] Document prompt templates

### Phase 4: Agent Implementation ✅ COMPLETE
- [x] Implement main assessment function (`assess_observability_with_agent()`)
- [x] Integrate Azure AI Agent with Semantic Kernel
- [x] Add streaming support
- [x] Implement simple output format

### Phase 5: Testing & Documentation ✅ COMPLETE
- [x] Test against sample Discovery Agent output
- [x] Run comparison analysis (PDF Prompt vs File Search)
- [x] Create ADO backlog with 47 tasks
- [x] Update architecture documentation to match reality
- [ ] Add unit tests (future enhancement)
- [ ] Add integration tests (future enhancement)

---

## 📚 References

- [Azure Monitor Documentation](https://learn.microsoft.com/azure/azure-monitor/)
- [Semantic Kernel Agents](https://learn.microsoft.com/semantic-kernel/frameworks/agent/)
- [Azure Resource Graph](https://learn.microsoft.com/azure/governance/resource-graph/)
- [Azure Sentinel](https://learn.microsoft.com/azure/sentinel/)
- [Application Insights](https://learn.microsoft.com/azure/azure-monitor/app/app-insights-overview)
- [Azure Well-Architected Framework](https://learn.microsoft.com/azure/well-architected/)
- [Cloud Adoption Framework](https://learn.microsoft.com/azure/cloud-adoption-framework/)

---

**Document Version**: 2.0 (Updated to reflect actual implementation)  
**Last Updated**: 2024-11-18  
**Status**: ✅ Production-ready (observability_agent_pdf_prompt.py)
