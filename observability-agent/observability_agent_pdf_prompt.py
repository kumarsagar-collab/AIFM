"""
Azure Observability Assessment Agent - AGENTIC APPROACH with PDF Knowledge Base
Dynamically discovers CAF/WAF best practices from provided PDF documents
Uses Azure AI Agent with Semantic Kernel
"""

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict
from dotenv import load_dotenv

from azure.identity.aio import DefaultAzureCredential
from semantic_kernel.agents import AzureAIAgent
from semantic_kernel import Kernel

from agents.models import DiscoveryInventory, ObservabilityAssessment, Finding
from agents.plugin import ObservabilityPlugin
from agents.pdf_knowledge import PDFKnowledgeBase

# Load environment variables
load_dotenv()

# Paths
SCRIPT_DIR = Path(__file__).parent
AGENT_INSTRUCTIONS_DIR = SCRIPT_DIR / "agent-instructions"


def load_prompt_template(filename: str) -> str:
    """Load prompt template from agent-instructions folder."""
    template_path = AGENT_INSTRUCTIONS_DIR / filename
    if not template_path.exists():
        raise FileNotFoundError(f"Prompt template not found: {template_path}")
    
    with open(template_path, 'r', encoding='utf-8') as f:
        return f.read()


def parse_agent_response_to_findings(response_text: str, resources: list) -> tuple[list[Finding], float, int]:
    """
    Parse agent's text response into structured findings
    Expects the new structured format with **FINDING: resource_name** sections
    
    Returns:
        tuple: (findings_list, compliance_percentage, compliant_count)
    """
    import re
    
    findings = []
    
    # Extract compliance percentage from COMPLIANCE SUMMARY section
    compliance_match = re.search(r'Compliance\s+Percentage[:\s*]+(\d+(?:\.\d+)?)%', response_text, re.IGNORECASE)
    compliance_percentage = float(compliance_match.group(1)) if compliance_match else 0.0
    
    # Parse FINDINGS section with the structured format
    # Pattern: **FINDING: resource-name**
    #          - **SEVERITY:** high
    #          - **CATEGORY:** diagnostic_settings
    #          - **ISSUE:** description
    #          - **RECOMMENDATION:** action
    
    finding_pattern = r'\*\*FINDING:\s+([^\*]+?)\*\*\s+' \
                      r'- \*\*SEVERITY:\*\*\s+(\w+)\s+' \
                      r'- \*\*CATEGORY:\*\*\s+([^\n]+?)\s+' \
                      r'- \*\*ISSUE:\*\*\s+([^\n]+?)\s+' \
                      r'- \*\*RECOMMENDATION:\*\*\s+([^\n]+?)(?=\n\n|\*\*FINDING:|$)'
    
    matches = re.finditer(finding_pattern, response_text, re.DOTALL | re.MULTILINE)
    
    # Create a lookup map for resource details
    resource_map = {r.name: r for r in resources}
    
    for match in matches:
        resource_name = match.group(1).strip()
        severity = match.group(2).strip().lower()
        category = match.group(3).strip()
        issue = match.group(4).strip()
        recommendation = match.group(5).strip()
        
        # Get resource details from inventory
        resource = resource_map.get(resource_name)
        if not resource:
            # Try to find a partial match
            for r_name, r_obj in resource_map.items():
                if resource_name.lower() in r_name.lower() or r_name.lower() in resource_name.lower():
                    resource = r_obj
                    break
        
        # Use resource details if found, otherwise use defaults
        resource_id = resource.id if resource else f"/unknown/{resource_name}"
        resource_type = resource.type if resource else "Unknown"
        
        finding = Finding(
            resource_name=resource_name,
            resource_id=resource_id,
            resource_type=resource_type,
            severity=severity,
            category=category,
            issue=issue,
            recommendation=recommendation
        )
        findings.append(finding)
    
    # Calculate compliant count
    total_resources = len(resources)
    non_compliant = len(set(f.resource_name for f in findings if f.severity in ['high', 'medium']))
    compliant_count = total_resources - non_compliant
    
    return findings, compliance_percentage, compliant_count


async def assess_observability_with_agent(
    client,
    agent: AzureAIAgent,
    inventory: DiscoveryInventory,
    thread,
    pdf_guidance: str
) -> ObservabilityAssessment:
    """
    AGENTIC assessment using dynamic knowledge discovery from PDF documents
    
    Steps:
    1. Agent receives CAF/WAF best practices extracted from PDF documents
    2. Agent gets resource inventory
    3. Agent analyzes each resource against discovered best practices
    4. Agent generates gap assessment report
    
    Args:
        agent: Azure AI Agent instance
        client: Azure AI Agent client
        inventory: Discovery inventory with resources
        thread: Agent thread
        pdf_guidance: Extracted best practices from PDF documents
    """
    
    # Load assessment prompt template and populate with data
    prompt_template = load_prompt_template("assessment_prompt_template.txt")
    prompt = prompt_template.format(
        total_resources=len(inventory.resources),
        pdf_guidance=pdf_guidance
    )

    # Send to agent and get streaming response
    print("📤 Sending AGENTIC assessment request to agent...")
    print("⏳ Agent discovering best practices and analyzing resources...")
    print("   (Agent will review PDF docs and compare against resource configs)")
    
    full_response = ""
    async for message in agent.invoke_stream(messages=prompt, thread=thread):
        if hasattr(message, 'content') and message.content:
            chunk = str(message.content)
            full_response += chunk
            # Show progress dots
            if len(full_response) % 100 == 0:
                print(".", end="", flush=True)
        # Capture the thread from the response
        if hasattr(message, 'thread') and message.thread:
            thread = message.thread
    
    print("\n✅ Agent completed assessment")
    
    # For now, just return the raw response as a simple dict
    # TODO: Parse into structured findings later
    assessment = {
        "assessment_id": f"agentic_{inventory.discovery_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "discovery_id": inventory.discovery_id,
        "subscriptions": inventory.subscriptions,
        "timestamp": datetime.now().isoformat(),
        "total_resources": len(inventory.resources),
        "assessment_type": "agentic",
        "knowledge_source": "CAF/WAF PDF documents",
        "raw_agent_response": full_response
    }
    
    return assessment, thread


async def main():
    # Configuration
    input_file = Path("input/sample_discovery_input.json")
    pdf_dir = Path("knowledge")
    output_dir = Path("output/assessment")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 80)
    print("Azure Observability Agent - AGENTIC CAF/WAF Assessment")
    print("Using Azure AI Agent with PDF Knowledge Base")
    print("=" * 80)
    print()
    
    # Load PDF knowledge base
    print("📚 Initializing PDF Knowledge Base...")
    knowledge_base = PDFKnowledgeBase(pdf_dir)
    
    # Check available PDFs (without extracting)
    caf_available = (pdf_dir / "azure-cloud-adoption-framework.pdf").exists()
    waf_available = (pdf_dir / "azure-well-architected.pdf").exists()
    print(f"   CAF PDF: {'✅ Available' if caf_available else '❌ Not found'}")
    print(f"   WAF PDF: {'✅ Available' if waf_available else '❌ Not found'}")
    print()
    
    # Extract monitoring guidance from PDFs (or load from cache)
    pdf_guidance = knowledge_base.get_monitoring_guidance()
    print()
    
    # Load input from Discovery Agent
    print(f"📥 Loading input: {input_file}")
    with open(input_file, 'r') as f:
        input_data = json.load(f)
    
    inventory = DiscoveryInventory(**input_data)
    print(f"✅ Loaded {len(inventory.resources)} resources from Discovery Agent")
    print()
    
    # Initialize Azure AI Agent
    async with (
        DefaultAzureCredential() as creds,
        AzureAIAgent.create_client(credential=creds) as client,
    ):
        print("🔧 Creating Azure AI Agent...")
        
        # Create kernel and add plugins
        kernel = Kernel()
        
        # Add observability plugin - gives agent resource data
        obs_plugin = ObservabilityPlugin(resources=inventory.resources)
        kernel.add_plugin(obs_plugin, plugin_name="ObservabilityPlugin")
        print("   ✅ Added ObservabilityPlugin (get_resource_inventory, analyze_resource_compliance)")
        
        # Load agent system instructions from file
        agent_instructions = load_prompt_template("agent_system_instructions.txt")
        
        # Create agent with AGENTIC instructions
        agent_definition = await client.agents.create_agent(
            model=os.getenv("AZURE_AI_AGENT_MODEL_DEPLOYMENT_NAME", "gpt-4o-mini"),
            name="ObservabilityAgentAgentic",
            instructions=agent_instructions,
        )
        
        # Create agent
        agent = AzureAIAgent(
            client=client,
            definition=agent_definition,
            kernel=kernel,
        )
        
        print(f"✅ Agent created: {agent.id}")
        print()
        
        # Create thread
        thread = None
        
        try:
            # Run AGENTIC assessment with PDF guidance
            print("🔍 Running AGENTIC CAF/WAF assessment...")
            assessment, thread = await assess_observability_with_agent(client, agent, inventory, thread, pdf_guidance)
            
            # Display summary
            print()
            print("=" * 80)
            print("AGENTIC Assessment Summary")
            print("=" * 80)
            print(f"Total Resources:       {assessment['total_resources']}")
            print(f"Assessment completed using dynamically discovered CAF/WAF best practices from PDF documents")
            print()
            
            # Save assessment report
            output_file = output_dir / f"assessment_agentic_{inventory.discovery_id}.json"
            with open(output_file, 'w') as f:
                json.dump(assessment, f, indent=2)
            
            print("=" * 80)
            print(f"✅ AGENTIC Assessment complete: {output_file}")
            print("=" * 80)
            
        finally:
            # Cleanup: Delete thread and agent
            if thread:
                await thread.delete()
            await client.agents.delete_agent(agent.id)
            print("\n🧹 Cleanup complete")


if __name__ == "__main__":
    asyncio.run(main())
