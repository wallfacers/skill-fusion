# Skill Fusion

[中文文档](README_CN.md)

A powerful ReAct (Reason + Act) Agent framework based on OpenAI API, featuring modular architecture, extensible skill system, and cross-platform support.

## ✨ Key Features

### Core Capabilities
- 🔄 **ReAct Pattern**: Complete Thought → Action → Observation loop
- 🛠️ **Tool System**: Flexible tool registration with Pydantic validation
- 📦 **Skill System**: Progressive disclosure pattern with system/user skills
- 🌐 **Cross-Platform**: Unified shell executor for Windows/Linux/Mac
- 📁 **File Operations**: Comprehensive file and directory management
- 🔧 **Error Handling**: Separate system-level and business-level errors
- 🎯 **Environment Aware**: Automatic system environment detection

### Developer Experience
- ✅ Type-safe with Pydantic validation
- ✅ Zero-config tool registration with `@tool()` decorator
- ✅ Auto-extraction from function signatures and docstrings
- ✅ Multiple tool registration methods
- ✅ Custom OpenAI endpoint support
- ✅ Environment variable configuration

## 🚀 Quick Start

### Installation

```bash
# Clone repository
git clone <repository-url>
cd skill-fusion

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate

# Install dependencies
pip install -e .
```

### Configuration

Create a `.env` file in the project root:

```env
# Required
OPENAI_API_KEY=your-api-key-here

# Optional
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

### Basic Usage

```python
from src import ReActAgent, tool

# Create agent
agent = ReActAgent(
    model="gpt-4o-mini",
    verbose=True
)

# Simple query
result = agent.run("What is 15 * 7 + 23?")
print(result)
```

### Custom Tools

#### Method 1: Zero-config with @tool() (Recommended)

```python
from src import ReActAgent, tool

@tool()
def calculate_discount(price: float, discount_percent: int) -> str:
    """
    Calculate final price after discount.

    Args:
        price: Original price
        discount_percent: Discount percentage (0-100)
    """
    final = price * (1 - discount_percent / 100)
    return f"Original: ${price}, Discount: {discount_percent}%, Final: ${final:.2f}"

# Register tool
agent = ReActAgent()
agent.register_tool(calculate_discount)

# Use tool
result = agent.run("Calculate 20% discount on $100")
```

#### Method 2: With Pydantic Model

```python
from src import ReActAgent, tool
from pydantic import BaseModel, Field

class WeatherInput(BaseModel):
    city: str = Field(description="City name")
    unit: str = Field(default="celsius", description="Temperature unit")

@tool(input_model=WeatherInput)
def get_weather(city: str, unit: str = "celsius") -> str:
    """Get weather information for a city."""
    return f"{city}: Sunny, 25°{unit[0].upper()}"

agent = ReActAgent()
agent.register_tool(get_weather)
```

## 📦 Skills System

Skills are organized, reusable capability packages that extend the agent's functionality.

### Directory Structure

```
skills/                      # System skills (built-in)
├── pdf/
│   ├── SKILL.md            # Skill definition
│   └── scripts/            # Skill scripts
└── xlsx/
    ├── SKILL.md
    └── scripts/

/path/to/custom/skills/      # User skills (custom)
└── my_skill/
    └── SKILL.md
```

### Using Skills

```python
from src import ReActAgent

# Agent automatically loads skills from:
# 1. System skills: ./skills
# 2. User skills: from SKILLS_DIRECTORIES env var

agent = ReActAgent()

# List available skills
result = agent.run("What skills are available?")

user_input = """Create a monthly budget Excel spreadsheet with the following:

Income:
- Salary: $5,000
- Freelance: $1,200
- Investments: $300

Expenses:
- Rent: $1,500
- Utilities: $200
- Groceries: $600
- Transportation: $300
- Entertainment: $400
- Savings: $1,000

Include:
1. Formulas to calculate total income and total expenses
2. A formula for net savings (income - expenses)
3. Format currency values properly
4. Add a simple column chart showing income vs expenses
5. Use professional formatting with headers
"""
# Use a skill
result = agent.run(user_input)
```

**Result Preview:**

The agent will create a professional Excel spreadsheet with formulas, formatting, and charts:

![Monthly Budget Result](monthly_budget.png)

### Creating Custom Skills

1. Create skill directory with `SKILL.md`:

```markdown
---
name: my_skill
description: My custom skill description
---

# My Skill

## Usage
Instructions for using this skill...

## Examples
...
```

2. Set environment variable:

```bash
# Linux/Mac
export SKILLS_DIRECTORIES=/path/to/custom/skills

# Windows
set SKILLS_DIRECTORIES=C:\path\to\custom\skills
```

## 🏗️ Project Structure

```
skill-fusion/
├── src/
│   ├── agent/                    # Agent implementations
│   │   └── react_agent.py       # ReAct agent
│   ├── tools/                    # Tool system
│   │   ├── registry.py          # Tool registration
│   │   ├── builtin.py           # Basic tools
│   │   ├── file_operations.py   # File operations
│   │   ├── skill_operations.py  # Skill tools
│   │   ├── shell_executor.py    # Cross-platform shell
│   │   └── error_formatter.py   # Error formatting
│   ├── skills/                   # Skill management
│   │   └── manager.py           # Skill manager
│   └── core/                     # Core functionality
│       ├── config.py            # Configuration
│       └── exceptions.py        # Exception types
├── skills/                       # Built-in skills
│   ├── pdf/                     # PDF manipulation
│   └── xlsx/                    # Excel operations
├── examples/                     # Usage examples
├── tests/                        # Unit tests
└── .env.example                 # Environment template
```

## 🔧 Advanced Configuration

### Custom OpenAI Endpoint

```python
agent = ReActAgent(
    api_key="your-api-key",
    base_url="https://custom-endpoint.com/v1",
    timeout=60.0,
    max_retries=5
)
```

### Custom Working Directory

```python
agent = ReActAgent(
    working_directory="/path/to/workspace"
)
```

### Custom Skills Directories

```python
agent = ReActAgent(
    system_skills_dir="./my_system_skills",
    user_skills_dirs=["/path/to/user/skills1", "/path/to/user/skills2"]
)
```

### Message Optimization

```python
agent = ReActAgent(
    max_context_tokens=50000  # Auto-optimize when exceeded
)
```

## 🛠️ Available Tools

### Built-in Tools
- `calculator`: Mathematical calculations
- `get_current_time`: Current date and time
- `execute_shell_command`: Cross-platform shell execution
- `get_system_environment`: System information

### File Operations
- `read_text_file`, `write_file`, `edit_file`
- `read_media_file`: Image/PDF reading with vision
- `list_directory`, `create_directory`
- `move_file`, `search_files`, `directory_tree`

### Skill Operations
- `list_skills`: List available skills
- `read_skill`: Load skill instructions
- `list_skill_files`, `read_skill_file`: Access skill files
- `get_skill_script_path`: Get script paths

## 🧪 Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=src --cov-report=term-missing
```

## 📚 Documentation

- [API Reference](docs/API.md) - Detailed API documentation
- [Skill Development Guide](docs/SKILLS.md) - Create custom skills
- [Tool Development Guide](docs/TOOLS.md) - Create custom tools
- [Examples](examples/) - Usage examples

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

[Add your license information here]

## 🔗 Links

- [GitHub Repository](https://github.com/yourusername/skill-fusion)
- [Issue Tracker](https://github.com/yourusername/skill-fusion/issues)
- [Changelog](CHANGELOG.md)
