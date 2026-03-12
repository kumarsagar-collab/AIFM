# Agent Instructions

This folder contains prompt templates and system instructions for the Observability Agent.

## Files

### PDF Prompt Approach (`observability_agent_pdf_prompt.py`)

#### `pdf_agent_instructions.txt`
**Purpose**: Defines the agent's role, capabilities, and workflow  
**Used by**: Agent creation (`client.agents.create_agent()`)  
**When loaded**: During agent initialization in `main()`

**Variables**: None (static instructions)

**Description**:
- Defines the AGENTIC approach (discover, extract, analyze, produce)
- Lists available tools (get_resource_inventory, analyze_resource_compliance)
- Describes the complete workflow from PDF review to findings generation
- Sets expectations for severity levels and documentation references

---

#### `pdf_assessment_prompt.txt`
**Purpose**: Main assessment prompt sent to the agent for each run  
**Used by**: Assessment execution (`assess_observability_with_agent()`)  
**When loaded**: During each assessment run

**Variables**:
- `{resource_count}` - Number of resources to assess
- `{caf_guidance}` - Extracted CAF best practices from PDF
- `{waf_guidance}` - Extracted WAF best practices from PDF

**Description**:
- Provides the knowledge base (CAF/WAF guidance)
- Defines the 4-step agentic workflow
- Specifies the exact output format for findings
- Includes parsing rules and severity definitions

---

### File Search Approach (`observability_agent_filesearch.py`)

#### `filesearch_agent_instructions.txt`
**Purpose**: Defines the agent's role with File Search capability  
**Used by**: Agent creation (`client.agents.create_agent()`)  
**When loaded**: During agent initialization in `main()`

**Variables**: None (static instructions)

**Description**:
- Explains File Search tool for automatic CAF/WAF PDF querying
- Lists available tools (file_search, get_resource_inventory, analyze_resource_compliance)
- Describes workflow with real-time knowledge retrieval
- Sets expectations for findings with CAF/WAF citations

---

#### `filesearch_assessment_prompt.txt`
**Purpose**: Main assessment prompt for File Search approach  
**Used by**: Assessment execution (`assess_observability_with_agent()`)  
**When loaded**: During each assessment run

**Variables**:
- `{resource_count}` - Number of resources to assess

**Description**:
- No embedded PDF content (File Search retrieves on-demand)
- Defines the 4-step workflow
- Specifies finding format with CAF/WAF references
- Instructions for compliance calculation

---

## Usage

### Loading Prompts

The prompts are loaded using the `load_prompt()` function:

```python
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
INSTRUCTIONS_DIR = SCRIPT_DIR / "agent-instructions"

def load_prompt(filename: str) -> str:
    """Load prompt from text file"""
    prompt_path = INSTRUCTIONS_DIR / filename
    with open(prompt_path, 'r', encoding='utf-8') as f:
        return f.read().strip()

# Example usage - PDF approach
instructions = load_prompt("pdf_agent_instructions.txt")
prompt_template = load_prompt("pdf_assessment_prompt.txt")
prompt = prompt_template.format(
    resource_count=len(resources),
    caf_guidance=caf_text,
    waf_guidance=waf_text
)

# Example usage - File Search approach
instructions = load_prompt("filesearch_agent_instructions.txt")
prompt_template = load_prompt("filesearch_assessment_prompt.txt")
prompt = prompt_template.format(resource_count=len(resources))
```

def load_prompt_template(filename: str) -> str:
    """Load prompt template from agent-instructions folder."""
    template_path = AGENT_INSTRUCTIONS_DIR / filename
    with open(template_path, 'r', encoding='utf-8') as f:
        return f.read()
```

### System Instructions

```python
# Load during agent creation
agent_instructions = load_prompt_template("agent_system_instructions.txt")

agent_definition = await client.agents.create_agent(
    model="gpt-4o-mini",
    name="ObservabilityAgentAgentic",
    instructions=agent_instructions,
)
```

### Assessment Prompt

```python
# Load and populate template during assessment
prompt_template = load_prompt_template("assessment_prompt_template.txt")
prompt = prompt_template.format(
    total_resources=len(inventory.resources),
    pdf_guidance=extracted_guidance
)

# Send to agent
async for message in agent.invoke_stream(messages=prompt, thread=thread):
    # Process response
```

---

## Prompt Design Principles

### 1. **Clear Role Definition**
- Agent knows it's an "AGENTIC observability expert"
- Understands it discovers (not hardcodes) best practices

### 2. **Explicit Workflow**
- Step-by-step instructions (STEP 1, STEP 2, etc.)
- Clear transitions between discovery and analysis

### 3. **Structured Output**
- Exact format specified for parsing
- Consistent markers (`**FINDING:**`, `**SEVERITY:**`)
- Required sections (FINDINGS, COMPLIANCE SUMMARY, TOP 3)

### 4. **Context Injection**
- PDF guidance embedded in prompt
- Resource count provided
- Variables clearly marked with `{}`

### 5. **Reference Requirements**
- Must cite CAF/WAF sections (e.g., [CAF-5])
- Link findings to discovered documentation
- No assumptions or hardcoded values

---

## Modifying Prompts

### Adding New Variables

1. Add placeholder in template file:
   ```
   Your new variable: {new_variable}
   ```

2. Update the `format()` call:
   ```python
   prompt = prompt_template.format(
       total_resources=len(inventory.resources),
       pdf_guidance=pdf_guidance,
       new_variable=value  # Add here
   )
   ```

### Changing Output Format

1. Update the format specification in `assessment_prompt_template.txt`
2. Update the parser in `parse_agent_response_to_findings()` to match new format
3. Test with sample outputs

### Adding New Instructions

1. Edit `agent_system_instructions.txt`
2. Keep the AGENTIC approach principles
3. Maintain clear workflow sections
4. Test agent behavior with new instructions

---

## Best Practices

### ✅ DO:
- Keep prompts focused and concise
- Use clear section markers for parsing
- Provide examples of expected output
- Document all variables used
- Test prompts with real data before deploying

### ❌ DON'T:
- Hardcode specific values (use variables)
- Mix system instructions with assessment prompts
- Use ambiguous formatting (breaks parser)
- Assume agent knowledge (be explicit)
- Embed large amounts of static content

---

## Testing Prompts

### Manual Testing
```python
# Load template
template = load_prompt_template("assessment_prompt_template.txt")

# Populate with test data
test_prompt = template.format(
    total_resources=5,
    pdf_guidance="Sample guidance..."
)

# Inspect output
print(test_prompt)
```

### Validation Checklist
- [ ] All `{}` variables populated
- [ ] No syntax errors in format strings
- [ ] Output format matches parser expectations
- [ ] Instructions are clear and unambiguous
- [ ] Examples provided where helpful

---

## File Locations

```
observability-agent/
├── agent-instructions/           ← This folder
│   ├── README.md                 ← You are here
│   ├── agent_system_instructions.txt
│   └── assessment_prompt_template.txt
│
└── observability_agent_pdf_prompt.py  ← Loads these prompts
```

---

## Version History

### v1.0 (Current)
- Initial refactoring from inline prompts to text files
- Two separate files: system instructions and assessment prompt
- Support for variable substitution
- Clear separation of concerns

### Future Enhancements
- Add prompt versioning for A/B testing
- Create prompt validation utilities
- Add support for multi-language prompts
- Implement prompt performance metrics
