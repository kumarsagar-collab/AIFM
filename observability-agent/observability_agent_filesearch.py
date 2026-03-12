"""
Azure Observability Assessment Agent - File Search Approach
Uses Azure AI Agent's native File Search capability for CAF/WAF knowledge
Clean, efficient implementation without embedding PDFs in prompts
"""

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from azure.identity.aio import DefaultAzureCredential
from semantic_kernel.agents import AzureAIAgent
from semantic_kernel import Kernel

from agents.models import DiscoveryInventory
from agents.plugin import ObservabilityPlugin

# Load environment variables
load_dotenv()

# Paths
SCRIPT_DIR = Path(__file__).parent
INSTRUCTIONS_DIR = SCRIPT_DIR / "agent-instructions"


def load_prompt(filename: str) -> str:
    """Load prompt from text file"""
    prompt_path = INSTRUCTIONS_DIR / filename
    with open(prompt_path, 'r', encoding='utf-8') as f:
        return f.read().strip()


async def assess_observability_with_agent(
    agent: AzureAIAgent,
    inventory: DiscoveryInventory,
    thread
) -> tuple[dict, object]:
    """
    Perform observability assessment using File Search for CAF/WAF knowledge
    
    Args:
        agent: Azure AI Agent with File Search enabled
        inventory: Discovery inventory with resources
        thread: Agent thread (or None)
    
    Returns:
        Tuple of (assessment_dict, thread)
    """
    
    # Load assessment prompt from file
    prompt_template = load_prompt("filesearch_assessment_prompt.txt")
    prompt = prompt_template.format(resource_count=len(inventory.resources))

    # Send to agent with streaming
    print("📤 Sending assessment request to agent...")
    print("⏳ Agent will search CAF/WAF docs and analyze resources...")
    
    full_response = ""
    async for message in agent.invoke_stream(messages=prompt, thread=thread):
        if hasattr(message, 'content') and message.content:
            chunk = str(message.content)
            full_response += chunk
            # Show progress dots
            if len(full_response) % 100 == 0:
                print(".", end="", flush=True)
        # Capture thread
        if hasattr(message, 'thread') and message.thread:
            thread = message.thread
    
    print("\n✅ Agent completed assessment")
    
    # Return raw response
    assessment = {
        "assessment_id": f"filesearch_{inventory.discovery_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "discovery_id": inventory.discovery_id,
        "subscriptions": inventory.subscriptions,
        "timestamp": datetime.now().isoformat(),
        "total_resources": len(inventory.resources),
        "assessment_type": "file_search",
        "knowledge_source": "CAF/WAF PDFs via Azure File Search",
        "raw_agent_response": full_response
    }
    
    return assessment, thread


async def main():
    # Configuration - use absolute paths relative to script location
    script_dir = Path(__file__).parent
    input_file = script_dir / "input/sample_discovery_input.json"
    pdf_dir = script_dir / "knowledge"
    output_dir = script_dir / "output/assessment"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 80)
    print("Azure Observability Agent - File Search Implementation")
    print("Using Azure AI Agent's native File Search for CAF/WAF knowledge")
    print("=" * 80)
    print()
    
    # Check PDFs exist
    caf_pdf = pdf_dir / "azure-cloud-adoption-framework.pdf"
    waf_pdf = pdf_dir / "azure-well-architected.pdf"
    
    if not caf_pdf.exists() or not waf_pdf.exists():
        print("❌ Error: PDF files not found in knowledge/ folder")
        print(f"   CAF: {caf_pdf.exists()}")
        print(f"   WAF: {waf_pdf.exists()}")
        return
    
    print(f"✅ Found PDFs: CAF ({caf_pdf.name}), WAF ({waf_pdf.name})")
    print()
    
    # Load input
    print(f"📥 Loading input: {input_file}")
    with open(input_file, 'r') as f:
        input_data = json.load(f)
    
    inventory = DiscoveryInventory(**input_data)
    print(f"✅ Loaded {len(inventory.resources)} resources")
    print()
    
    # Initialize Azure AI Agent
    async with (
        DefaultAzureCredential() as creds,
        AzureAIAgent.create_client(credential=creds) as client,
    ):
        print("📤 Uploading PDF files to Azure AI Agent service...")
        
        # Upload CAF PDF
        with open(caf_pdf, 'rb') as f:
            caf_file = await client.agents.files.upload(file=f, purpose="assistants")
        print(f"   ✅ Uploaded CAF PDF (ID: {caf_file.id[:20]}...)")
        
        # Upload WAF PDF
        with open(waf_pdf, 'rb') as f:
            waf_file = await client.agents.files.upload(file=f, purpose="assistants")
        print(f"   ✅ Uploaded WAF PDF (ID: {waf_file.id[:20]}...)")
        print()
        
        # Create vector store with both PDFs
        print("🔍 Creating vector store for semantic search...")
        vector_store = await client.agents.vector_stores.create(
            body={
                "name": "CAF-WAF-Knowledge",
                "file_ids": [caf_file.id, waf_file.id]
            }
        )
        print(f"   ✅ Vector store created (ID: {vector_store.id[:20]}...)")
        print()
        
        # Create kernel and plugins
        print("🔧 Creating Azure AI Agent with File Search...")
        kernel = Kernel()
        
        # Add observability plugin
        obs_plugin = ObservabilityPlugin(resources=inventory.resources)
        kernel.add_plugin(obs_plugin, plugin_name="ObservabilityPlugin")
        print("   ✅ Added ObservabilityPlugin")
        
        # Load agent instructions from file
        agent_instructions = load_prompt("filesearch_agent_instructions.txt")
        
        # Create agent with File Search tool
        agent_definition = await client.agents.create_agent(
            model=os.getenv("AZURE_AI_AGENT_MODEL_DEPLOYMENT_NAME", "gpt-4o-mini"),
            name="ObservabilityAgentFileSearch",
            tools=[{"type": "file_search"}],  # Enable File Search
            tool_resources={
                "file_search": {
                    "vector_store_ids": [vector_store.id]
                }
            },
            instructions=agent_instructions
        )
        
        # Create Semantic Kernel agent wrapper
        agent = AzureAIAgent(
            client=client,
            definition=agent_definition,
            kernel=kernel,
        )
        
        print(f"   ✅ Agent created (ID: {agent.id[:20]}...)")
        print()
        
        # Run assessment
        thread = None
        
        try:
            print("🔍 Running assessment...")
            assessment, thread = await assess_observability_with_agent(agent, inventory, thread)
            
            # Display summary
            print()
            print("=" * 80)
            print("Assessment Summary")
            print("=" * 80)
            print(f"Total Resources:       {assessment['total_resources']}")
            print(f"Knowledge Source:      {assessment['knowledge_source']}")
            print()
            
            # Save output
            output_file = output_dir / f"assessment_filesearch_{inventory.discovery_id}.json"
            with open(output_file, 'w') as f:
                json.dump(assessment, f, indent=2)
            
            print("=" * 80)
            print(f"✅ Assessment complete: {output_file}")
            print("=" * 80)
            
        finally:
            # Cleanup
            print("\n🧹 Cleaning up...")
            if thread:
                await thread.delete()
            await client.agents.delete_agent(agent.id)
            await client.agents.vector_stores.delete(vector_store.id)
            # Note: Files remain for reuse in future runs
            print("   ✅ Cleanup complete")


if __name__ == "__main__":
    asyncio.run(main())
