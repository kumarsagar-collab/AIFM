"""
Observability Plugin - Semantic Kernel Functions
Agentic approach: Retrieves CAF/WAF best practices dynamically using Azure documentation
"""

from typing import Annotated
from semantic_kernel.functions import kernel_function
import json


class ObservabilityPlugin:
    """
    Semantic Kernel plugin providing Azure observability validation functions.
    Works with resource inventory data from Discovery Agent.
    
    NOTE: This plugin provides RESOURCE DATA only.
    Azure documentation and best practices come from PDF documents (CAF/WAF).
    
    NO Azure API calls - all validation performed on pre-populated data from Discovery Agent.
    """
    
    def __init__(self, resources: list):
        """
        Initialize plugin with resources
        
        Args:
            resources: List of DiscoveredResource objects
        """
        self.resources = resources
    
    @kernel_function(
        name="get_resource_inventory",
        description="""Returns the complete resource inventory from Discovery Agent in JSON format.
        Includes all resource details, observability configurations, diagnostic settings, Log Analytics workspaces,
        Application Insights, alert rules, and retention policies."""
    )
    def get_resource_inventory(self) -> Annotated[str, "JSON resource inventory"]:
        """
        Get complete resource inventory for analysis
        """
        try:
            resources_data = []
            for resource in self.resources:
                res_dict = {
                    "resource_id": resource.resource_id,
                    "resource_name": resource.resource_name,
                    "resource_type": resource.resource_type,
                    "location": resource.location,
                    "environment": resource.tags.get("environment", "unknown"),
                    "criticality": resource.tags.get("criticality", "unknown"),
                    "observability_config": {
                        "has_diagnostic_settings": len(resource.observability_config.diagnostic_settings) > 0,
                        "diagnostic_settings_count": len(resource.observability_config.diagnostic_settings),
                        "log_analytics_workspaces": resource.observability_config.log_analytics_workspaces,
                        "has_application_insights": resource.observability_config.application_insights is not None,
                        "alert_rules_count": len(resource.observability_config.alert_rules),
                        "metrics_enabled": resource.observability_config.metrics_enabled,
                        "logs_enabled": resource.observability_config.logs_enabled,
                        "retention_days": resource.observability_config.retention_days,
                    }
                }
                
                # Add diagnostic settings details if present
                if resource.observability_config.diagnostic_settings:
                    diag = resource.observability_config.diagnostic_settings[0]
                    res_dict["observability_config"]["log_categories"] = [
                        log.get("category") for log in diag.logs if log.get("enabled")
                    ]
                    res_dict["observability_config"]["metrics_categories"] = [
                        metric.get("category") for metric in diag.metrics if metric.get("enabled")
                    ]
                
                # Add alert details if present
                if resource.observability_config.alert_rules:
                    res_dict["observability_config"]["alerts"] = [
                        {
                            "name": alert.name,
                            "severity": alert.severity,
                            "enabled": alert.enabled
                        }
                        for alert in resource.observability_config.alert_rules
                    ]
                
                resources_data.append(res_dict)
            
            return json.dumps({
                "total_resources": len(resources_data),
                "resources": resources_data
            }, indent=2)
            
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    @kernel_function(
        name="analyze_resource_compliance",
        description="""Analyzes a specific resource against CAF/WAF best practices.
        Takes resource name as input and returns detailed compliance analysis with gaps and recommendations."""
    )
    def analyze_resource_compliance(
        self,
        resource_name: Annotated[str, "Name of the resource to analyze"]
    ) -> Annotated[str, "Compliance analysis for the resource"]:
        """
        Analyze specific resource compliance
        
        Args:
            resource_name: Name of resource to analyze
        
        Returns:
            JSON with compliance analysis
        """
        try:
            # Find resource
            resource = next((r for r in self.resources if r.resource_name == resource_name), None)
            if not resource:
                return json.dumps({"error": f"Resource '{resource_name}' not found"})
            
            obs = resource.observability_config
            
            analysis = {
                "resource_name": resource.resource_name,
                "resource_type": resource.resource_type,
                "environment": resource.tags.get("environment", "unknown"),
                "configuration": {
                    "diagnostic_settings": {
                        "configured": len(obs.diagnostic_settings) > 0,
                        "count": len(obs.diagnostic_settings),
                        "details": []
                    },
                    "log_analytics": {
                        "configured": len(obs.log_analytics_workspaces) > 0,
                        "workspaces": obs.log_analytics_workspaces
                    },
                    "application_insights": {
                        "configured": obs.application_insights is not None
                    },
                    "alerts": {
                        "configured": len(obs.alert_rules) > 0,
                        "count": len(obs.alert_rules)
                    },
                    "retention": {
                        "days": obs.retention_days,
                        "environment": resource.tags.get("environment", "unknown")
                    }
                }
            }
            
            # Add diagnostic settings details
            if obs.diagnostic_settings:
                for diag in obs.diagnostic_settings:
                    analysis["configuration"]["diagnostic_settings"]["details"].append({
                        "name": diag.name,
                        "enabled_logs": [log.get("category") for log in diag.logs if log.get("enabled")],
                        "enabled_metrics": [m.get("category") for m in diag.metrics if m.get("enabled")]
                    })
            
            return json.dumps(analysis, indent=2)
            
        except Exception as e:
            return json.dumps({"error": str(e)})
