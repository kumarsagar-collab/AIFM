# GitHub Copilot Prompt: Azure Observability Agent

## 🎯 Objective
Create an **Azure Observability Agent** using **Semantic Kernel** and **AzureAIAgent** that validates Azure monitoring posture and identifies observability gaps across brownfield Azure environments.

> **Important:** This agent is invoked by **Agent 1: Discovery Agent** and receives a structured resource inventory rather than querying subscriptions directly.

## 📋 Epic Requirements: Azure Monitoring and Observability Assessment

### User Stories to Implement

#### 5.1: Logging and Diagnostics Validation
- Validate all critical resources send logs to Log Analytics or Event Hub
- Check diagnostic settings for activity logs, NSG flow logs, and PaaS services
- Identify resources without diagnostic settings enabled
- Verify log retention policies meet compliance requirements
- Generate compliance report by resource type and region

#### 5.2: Monitoring Coverage Assessment
- Inventory all alert rules and action groups
- Identify resources without alerting configured
- Validate alert thresholds against best practices
- Check for missing metric coverage (CPU, memory, disk, availability)
- Recommend additional alerts for critical services

#### 5.3: SIEM Integration Validation
- Verify Sentinel workspace connectivity
- Check if key resources send security logs to Sentinel
- Identify missing data connectors for Azure services
- Validate log analytics workspace configuration
- Provide examples of gaps with specific resource names and regions

#### 5.4: Application Insights Linkage
- List all Application Insights instances
- Check workspace linkage for each App Insights resource
- Identify unlinked or misconfigured instances
- Validate instrumentation key usage
- Provide remediation steps with ARM templates or CLI commands

---

## 🏗️ Agent Architecture

```
observability-agent/
├── agents/
│   ├── __init__.py
│   ├── observability_orchestrator_agent.py    # Main orchestrator
│   ├── observability_plugin.py                # Kernel functions
│   ├── models.py                               # Data models (incl. Discovery input)
│   ├── logging_config.py                       # Logging setup
│   ├── tracing_config.py                       # OpenTelemetry tracing
│   └── mcp_tools.py                            # MCP client wrapper
├── docs/
│   └── ARCHITECTURE.md
├── requirements.txt
├── .env.example
└── README.md
```

---

## 📥 Inputs

### Environment Variables (.env)
```bash
# Azure AI Foundry Configuration
AZURE_AI_AGENT_ENDPOINT=https://<your-ai-foundry>.services.ai.azure.com/api/projects/<project>
AZURE_AI_AGENT_MODEL_DEPLOYMENT_NAME=gpt-4o-mini

# Azure Authentication
AZURE_TENANT_ID=<tenant-id>

# Optional: Severity filtering
MIN_SEVERITY_LEVEL=high
```

### Discovery Agent Input (Primary Input)
The agent receives a **DiscoveryInventory** object from **Agent 1: Discovery Agent**:

```python
{
    "discovery_id": "disc-2024-11-18-001",
    "discovery_timestamp": "2024-11-18T14:00:00.000Z",
    "tenant_id": "87654321-4321-4321-4321-210987654321",
    "subscriptions": [
        {
            "subscription_id": "12345678-1234-1234-1234-123456789abc",
            "subscription_name": "Production",
            "state": "Enabled"
        }
    ],
    "resources": [
        {
            "resource_id": "/subscriptions/.../virtualMachines/vm-web-01",
            "resource_name": "vm-web-01",
            "resource_type": "Microsoft.Compute/virtualMachines",
            "location": "eastus",
            "resource_group": "rg-prod-web",
            "subscription_id": "12345678-1234-1234-1234-123456789abc",
            "tags": {"environment": "production"},
            "properties": {"vmSize": "Standard_D4s_v3"}
        }
        // ... more resources
    ],
    "resource_summary": {
        "Microsoft.Compute/virtualMachines": 45,
        "Microsoft.Network/networkSecurityGroups": 23
    },
    "metadata": {
        "total_resources": 106,
        "discovery_method": "AzOps + MCP"
    }
}
```

### Assessment Request Model
```python
class ObservabilityAssessmentRequest(BaseModel):
    discovery_inventory: DiscoveryInventory        # From Agent 1
    severity_filter: str = "all"                   # critical|high|medium|low|all
    include_remediation: bool = True               # Include fix steps
    check_sentinel: bool = True                    # Check Sentinel integration
    compliance_baseline: Optional[str] = None      # azure_monitor_baseline, pci_dss
    focus_resource_types: Optional[List[str]] = None  # Filter to specific types
```

---

## 📤 Outputs

### Primary Output: Observability Assessment Report
```json
{
    "assessment_id": "obs-2024-001",
    "timestamp": "2024-11-18T10:30:00Z",
    "subscription_id": "sub-123",
    "summary": {
        "total_resources": 150,
        "resources_with_diagnostics": 98,
        "resources_without_diagnostics": 52,
        "compliance_percentage": 65.3,
        "critical_gaps": 12,
        "high_priority_gaps": 28
    },
    "findings": [
        {
            "finding_id": "OBS-001",
            "severity": "critical",
            "category": "diagnostic_settings",
            "resource_type": "Microsoft.Network/networkSecurityGroups",
            "resource_count": 5,
            "description": "NSG flow logs not enabled in 2 regions",
            "affected_resources": [
                "/subscriptions/.../nsg-prod-web",
                "/subscriptions/.../nsg-prod-db"
            ],
            "recommendation": "Enable NSG Flow Logs v2 with Traffic Analytics",
            "remediation": {
                "method": "azure_cli",
                "command": "az network watcher flow-log create..."
            }
        },
        {
            "finding_id": "OBS-002",
            "severity": "high",
            "category": "application_insights",
            "resource_type": "Microsoft.Insights/components",
            "resource_count": 3,
            "description": "App Insights not linked to Log Analytics workspace",
            "affected_resources": [...],
            "recommendation": "Link to workspace for unified query experience",
            "remediation": {
                "method": "arm_template",
                "template": "{ ... }"
            }
        }
    ],
    "recommendations": [
        "Enable diagnostic settings on all production resources",
        "Configure NSG Flow Logs with Traffic Analytics",
        "Link all App Insights to centralized Log Analytics workspace",
        "Set up Azure Monitor baseline alerts for critical resources"
    ]
}
```

---

## 🔧 MCP Tools Required

### 1. **Azure Resource Graph MCP**
```python
# Query resources and their configurations
{
    "tool": "mcp_azure_resource_graph",
    "operations": [
        "query_resources",              # Get all resources
        "query_diagnostic_settings",    # Check diagnostic configs
        "query_monitoring_resources"    # List alerts, workspaces
    ]
}
```

### 2. **Azure Monitor MCP**
```python
# Access monitoring data and configurations
{
    "tool": "mcp_azure_monitor",
    "operations": [
        "list_alert_rules",
        "get_diagnostic_settings",
        "query_logs",
        "get_metrics"
    ]
}
```

### 3. **Azure Sentinel MCP** (if available)
```python
# Check Sentinel integration
{
    "tool": "mcp_azure_sentinel",
    "operations": [
        "list_data_connectors",
        "get_workspace_status",
        "validate_log_ingestion"
    ]
}
```

---

## ⚙️ Semantic Kernel Functions (Plugin)

### ObservabilityPlugin Class
```python
from semantic_kernel.functions import kernel_function
from typing import Annotated, Optional

class ObservabilityPlugin:
    """Azure Observability validation functions working with Discovery inventory"""
    
    def __init__(self, mcp_client):
        self.mcp_client = mcp_client
    
    @kernel_function(
        name="check_diagnostic_settings",
        description="Validate diagnostic settings on resources from Discovery inventory"
    )
    async def check_diagnostic_settings(
        self,
        resources_json: Annotated[str, "JSON array of resources from Discovery Agent"],
        resource_type_filter: Annotated[Optional[str], "Resource type filter"] = None
    ) -> str:
        """
        Checks which resources from Discovery inventory have diagnostic settings enabled.
        Returns JSON with compliant/non-compliant resources by type and region.
        
        Input: JSON string of DiscoveredResource[] from Agent 1
        Output: Diagnostic settings compliance report
        """
        pass
    
    @kernel_function(
        name="validate_log_analytics",
        description="Validate Log Analytics workspaces from Discovery inventory"
    )
    async def validate_log_analytics(
        self,
        resources_json: Annotated[str, "JSON array of resources from Discovery Agent"],
        subscription_ids: Annotated[str, "Comma-separated subscription IDs"]
    ) -> str:
        """
        Validates Log Analytics workspaces found in Discovery inventory.
        Checks retention policies, data sources, and connected resources.
        
        Input: JSON string of resources + subscription IDs
        Output: Log Analytics workspace validation report
        """
        pass
    
    @kernel_function(
        name="check_application_insights",
        description="Validate Application Insights from Discovery inventory"
    )
    async def check_application_insights(
        self,
        resources_json: Annotated[str, "JSON array of resources from Discovery Agent"]
    ) -> str:
        """
        Lists App Insights instances from Discovery inventory and validates workspace linkage.
        Identifies unlinked or misconfigured instances.
        
        Input: JSON string of DiscoveredResource[]
        Output: Application Insights validation report
        """
        pass
    
    @kernel_function(
        name="validate_alert_coverage",
        description="Check alert rule coverage for resources from Discovery inventory"
    )
    async def validate_alert_coverage(
        self,
        resources_json: Annotated[str, "JSON array of resources from Discovery Agent"],
        subscription_ids: Annotated[str, "Comma-separated subscription IDs"],
        critical_resource_types: Annotated[Optional[str], "Resource types requiring alerts"] = "Microsoft.Compute/virtualMachines,Microsoft.Web/sites"
    ) -> str:
        """
        Validates alert rule coverage across resources from Discovery inventory.
        Identifies resources without monitoring alerts.
        
        Input: JSON resources + subscription IDs + critical types
        Output: Alert coverage validation report
        """
        pass
    
    @kernel_function(
        name="check_sentinel_integration",
        description="Validate Sentinel integration for discovered resources"
    )
    async def check_sentinel_integration(
        self,
        resources_json: Annotated[str, "JSON array of resources from Discovery Agent"],
        subscription_ids: Annotated[str, "Comma-separated subscription IDs"]
    ) -> str:
        """
        Validates Azure Sentinel integration for resources in Discovery inventory.
        Checks Sentinel workspaces, data connectors, and log ingestion.
        
        Input: JSON resources + subscription IDs
        Output: Sentinel integration validation report
        """
        pass
```

---
    
    @kernel_function(
        name="check_sentinel_integration",
        description="Validate Azure Sentinel integration and data connectors"
    )
    async def check_sentinel_integration(
        self,
        subscription_id: Annotated[str, "Azure subscription ID"]
    ) -> str:
        """
        Checks Sentinel workspace connectivity and data connectors.
        Validates security log ingestion.
        """
        pass
```

---

## 🔌 Agent Implementation Pattern

### Main Orchestrator Agent
```python
import asyncio
import json
from azure.identity.aio import DefaultAzureCredential
from semantic_kernel.agents import AzureAIAgent, AzureAIAgentSettings, AzureAIAgentThread
from semantic_kernel.functions import kernel_function
from agents.observability_plugin import ObservabilityPlugin
from agents.models import DiscoveryInventory, ObservabilityAssessmentRequest
from agents.logging_config import get_logger

logger = get_logger(__name__)

class ObservabilityOrchestrator:
    """Orchestrates observability assessment from Discovery Agent inventory"""
    
    def __init__(self, mcp_client):
        self.plugin = ObservabilityPlugin(mcp_client)
        
    async def run_assessment(self, discovery_inventory: DiscoveryInventory, **kwargs) -> dict:
        """
        Main entry point for observability assessment
        
        Args:
            discovery_inventory: Resource inventory from Agent 1: Discovery Agent
            **kwargs: Additional assessment parameters (severity_filter, etc.)
        
        Returns:
            Assessment report dict with findings and recommendations
        """
        async with DefaultAzureCredential() as creds:
            async with AzureAIAgent.create_client(credential=creds) as client:
                
                # Extract subscription IDs from inventory
                subscription_ids = [
                    sub["subscription_id"] 
                    for sub in discovery_inventory.subscriptions
                ]
                
                # Serialize resources for plugin functions
                resources_json = json.dumps([
                    r.dict() for r in discovery_inventory.resources
                ])
                
                # Create agent with ObservabilityPlugin
                agent_definition = await client.agents.create_agent(
                    model=AzureAIAgentSettings().model_deployment_name,
                    name="ObservabilityAgent",
                    instructions=f"""You are an Azure Observability Expert analyzing a brownfield environment.
                    
                    Discovery Context:
                    - Discovery ID: {discovery_inventory.discovery_id}
                    - Total Resources: {len(discovery_inventory.resources)}
                    - Subscriptions: {len(discovery_inventory.subscriptions)}
                    - Resource Types: {len(discovery_inventory.resource_summary)} types
                    
                    Your role is to:
                    1. Validate diagnostic settings on discovered resources
                    2. Check Log Analytics workspace configurations
                    3. Verify Application Insights linkage
                    4. Validate alert rule coverage
                    5. Check Azure Sentinel integration (if enabled)
                    
                    You have access to kernel functions that accept the discovery inventory:
                    - check_diagnostic_settings(resources_json, resource_type_filter)
                    - validate_log_analytics(resources_json, subscription_ids)
                    - check_application_insights(resources_json)
                    - validate_alert_coverage(resources_json, subscription_ids, critical_types)
                    - check_sentinel_integration(resources_json, subscription_ids)
                    
                    Provide concise, actionable recommendations with:
                    - Specific resource names and IDs from the inventory
                    - Severity levels (critical/high/medium/low)
                    - Remediation steps (CLI commands, ARM templates)
                    - Compliance percentages
                    
                    Format output as structured JSON."""
                )
                
                agent = AzureAIAgent(
                    client=client,
                    definition=agent_definition,
                    plugins=[self.plugin]
                )
                
                # Create assessment thread
                thread = None
                
                try:
                    # Execute assessment workflow
                    subscription_ids_str = ",".join(subscription_ids)
                    
                    assessment_query = f"""
                    Perform a comprehensive observability assessment using the Discovery Agent inventory.
                    
                    Discovery Summary:
                    - Total Resources: {len(discovery_inventory.resources)}
                    - Subscriptions: {subscription_ids_str}
                    - Top Resource Types: {', '.join(list(discovery_inventory.resource_summary.keys())[:5])}
                    
                    Execute these checks using the provided kernel functions:
                    
                    1. check_diagnostic_settings(resources_json=<inventory>, resource_type_filter=None)
                       - Validate diagnostic settings across all discovered resources
                       
                    2. validate_log_analytics(resources_json=<inventory>, subscription_ids="{subscription_ids_str}")
                       - Check Log Analytics workspace configurations
                       
                    3. check_application_insights(resources_json=<inventory>)
                       - Verify Application Insights linkage
                       
                    4. validate_alert_coverage(resources_json=<inventory>, subscription_ids="{subscription_ids_str}")
                       - Validate alert coverage for critical resources
                       
                    5. check_sentinel_integration(resources_json=<inventory>, subscription_ids="{subscription_ids_str}")
                       - Check Sentinel integration
                    
                    Aggregate findings and provide a JSON report with:
                    - Summary statistics
                    - Findings by category and severity
                    - Remediation recommendations
                    """
                    
                    logger.info(f"Starting observability assessment for discovery: {discovery_inventory.discovery_id}")
                    
                    response = await agent.get_response(
                        messages=assessment_query,
                        thread=thread
                    )
                    
                    logger.info("Assessment completed successfully")
                    return self._parse_response(response, discovery_inventory)
                    
                finally:
                    if thread:
                        await thread.delete()
                    await client.agents.delete_agent(agent.id)
    
    def _parse_response(self, response, discovery_inventory: DiscoveryInventory) -> dict:
        """Parse agent response into structured assessment report"""
        # Extract JSON from agent response
        # Add discovery metadata
        # Validate against output schema
        # Return structured report
        pass
```

---

## 📦 Dependencies (requirements.txt)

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

# Observability
opentelemetry-api>=1.20.0
opentelemetry-sdk>=1.20.0
```

---

## 🎯 Implementation Steps

### Phase 1: Core Setup (MVP)
1. ✅ Create folder structure
2. ✅ Implement ObservabilityPlugin with 5 kernel functions
3. ✅ Create ObservabilityOrchestrator agent
4. ✅ Set up logging and tracing
5. ✅ Test basic agent creation and function calling

### Phase 2: MCP Integration
1. ⏳ Integrate Azure Resource Graph MCP for resource queries
2. ⏳ Integrate Azure Monitor MCP for diagnostics/alerts
3. ⏳ Add Azure Sentinel MCP for SIEM validation
4. ⏳ Implement error handling and retries

### Phase 3: Output & Reporting
1. ⏳ Generate structured JSON reports
2. ⏳ Add remediation templates (ARM/CLI)
3. ⏳ Calculate compliance scores
4. ⏳ Create executive summary output

### Phase 4: Testing & Refinement
1. ⏳ Unit tests for each kernel function
2. ⏳ Integration tests with real Azure resources
3. ⏳ Performance optimization
4. ⏳ Documentation and examples

---

## 🔐 Required Azure RBAC Permissions

The agent's identity (Service Principal or Managed Identity) requires:

```bash
# Minimum permissions
- "Reader" on target subscription(s)
- "Monitoring Reader" on target subscription(s)
- "Log Analytics Reader" on Log Analytics workspaces
- "Azure Sentinel Reader" on Sentinel workspaces (if used)

# For remediation (future enhancement)
- "Contributor" on specific resource groups
- "Monitoring Contributor" for creating alerts
```

---

## 💡 Key Design Principles

1. **Stateless Design**: Each assessment run is independent
2. **Idempotent**: Safe to run multiple times without side effects
3. **Non-Destructive**: Only reads and reports, no modifications (for now)
4. **Structured Output**: JSON format for downstream processing
5. **Severity-Based**: Prioritize critical/high findings
6. **Actionable**: Every finding includes remediation guidance

---

## 🚀 Usage Example

```python
from agents.observability_orchestrator_agent import ObservabilityOrchestrator

async def main():
    orchestrator = ObservabilityOrchestrator()
    
    # Run assessment
    report = await orchestrator.run_assessment(
        subscription_id="your-subscription-id"
    )
    
    # Process results
    print(f"Compliance: {report['summary']['compliance_percentage']}%")
    print(f"Critical gaps: {report['summary']['critical_gaps']}")
    
    # Export report
    with open("observability_report.json", "w") as f:
        json.dump(report, f, indent=2)

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 📝 Notes

- Model the solution after `intake-agent` folder structure
- Use **semantic-kernel 1.15.0** for `create_agent()` API compatibility
- Keep functions **focused and single-purpose**
- Return **structured data** (JSON strings) from kernel functions
- Include **error handling** and **logging** throughout
- Follow **async/await patterns** consistently
- Use **OpenTelemetry** for distributed tracing

---

## ✅ Acceptance Criteria

- [ ] Agent successfully creates with AzureAIAgent
- [ ] All 5 kernel functions are callable
- [ ] Functions return valid JSON responses
- [ ] Agent can execute full assessment workflow
- [ ] Output matches the defined JSON schema
- [ ] Logging and tracing are functional
- [ ] No hardcoded credentials or secrets
- [ ] README with setup instructions
- [ ] Environment variable template (.env.example)
- [ ] Can run against real Azure subscription
