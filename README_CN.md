# Skill Fusion

[English Documentation](README.md)

一个强大的基于 OpenAI API 的 ReAct (Reason + Act) Agent 框架，具有模块化架构、可扩展的技能系统和跨平台支持。

## ✨ 核心特性

### 功能特性
- 🔄 **ReAct 模式**：完整的思考 → 行动 → 观察循环
- 🛠️ **工具系统**：灵活的工具注册，支持 Pydantic 类型验证
- 📦 **技能系统**：渐进式信息披露，支持系统/用户技能
- 🌐 **跨平台支持**：统一的 Shell 执行器，支持 Windows/Linux/Mac
- 📁 **文件操作**：全面的文件和目录管理工具
- 🔧 **错误处理**：区分系统级和业务级错误
- 🎯 **环境感知**：自动检测系统环境信息

### 开发体验
- ✅ 使用 Pydantic 进行类型安全验证
- ✅ 使用 `@tool()` 装饰器零配置注册工具
- ✅ 自动从函数签名和文档字符串提取元数据
- ✅ 多种工具注册方式
- ✅ 支持自定义 OpenAI 端点
- ✅ 环境变量配置

## 🚀 快速开始

### 安装

```bash
# 克隆仓库
git clone <repository-url>
cd skill-fusion

# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate

# 安装依赖
pip install -e .
```

### 配置

在项目根目录创建 `.env` 文件：

```env
# 必需配置
OPENAI_API_KEY=your-api-key-here

# 可选配置
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

### 基础用法

```python
from src import ReActAgent, tool

# 创建 Agent
agent = ReActAgent(
    model="gpt-4o-mini",
    verbose=True
)

# 简单查询
result = agent.run("15 乘以 7 加 23 等于多少？")
print(result)
```

### 自定义工具

#### 方法 1：使用 @tool() 零配置（推荐）

```python
from src import ReActAgent, tool

@tool()
def calculate_discount(price: float, discount_percent: int) -> str:
    """
    计算折扣后的最终价格。

    Args:
        price: 原价
        discount_percent: 折扣百分比 (0-100)
    """
    final = price * (1 - discount_percent / 100)
    return f"原价: ${price}, 折扣: {discount_percent}%, 最终: ${final:.2f}"

# 注册工具
agent = ReActAgent()
agent.register_tool(calculate_discount)

# 使用工具
result = agent.run("计算100美元打8折后的价格")
```

#### 方法 2：使用 Pydantic 模型

```python
from src import ReActAgent, tool
from pydantic import BaseModel, Field

class WeatherInput(BaseModel):
    city: str = Field(description="城市名称")
    unit: str = Field(default="celsius", description="温度单位")

@tool(input_model=WeatherInput)
def get_weather(city: str, unit: str = "celsius") -> str:
    """获取城市天气信息。"""
    return f"{city}: 晴朗，25°{unit[0].upper()}"

agent = ReActAgent()
agent.register_tool(get_weather)
```

## 📦 技能系统

技能是组织化、可复用的能力包，用于扩展 Agent 的功能。

### 目录结构

```
skills/                      # 系统技能（内置）
├── pdf/
│   ├── SKILL.md            # 技能定义
│   └── scripts/            # 技能脚本
└── xlsx/
    ├── SKILL.md
    └── scripts/

/path/to/custom/skills/      # 用户技能（自定义）
└── my_skill/
    └── SKILL.md
```

### 使用技能

```python
from src import ReActAgent

# Agent 自动从以下位置加载技能：
# 1. 系统技能: ./skills
# 2. 用户技能: 从 SKILLS_DIRECTORIES 环境变量读取

agent = ReActAgent()

# 列出可用技能
result = agent.run("有哪些技能可用？")

user_input = """创建一个包含以下内容的月度预算 Excel 表格：
收入：
薪资：$5,000
自由职业：$1,200
投资：$300

支出：
房租：$1,500
水电费：$200
杂货：$600
交通：$300
娱乐：$400
储蓄：$1,000

请包含：
1.计算总收入和总支出的公式
2.净储蓄公式（收入 - 支出）
3.正确的货币格式
4.一个展示收入与支出对比的简单柱状图
5.使用专业的标题格式
"""
# 使用技能
result = agent.run(user_input)
```

**结果预览：**

Agent 将创建一个包含公式、格式和图表的专业 Excel 表格：

![月度预算结果](monthly_budget.png)

### 创建自定义技能

1. 创建包含 `SKILL.md` 的技能目录：

```markdown
---
name: my_skill
description: 我的自定义技能描述
---

# 我的技能

## 用法
使用此技能的说明...

## 示例
...
```

2. 设置环境变量：

```bash
# Linux/Mac
export SKILLS_DIRECTORIES=/path/to/custom/skills

# Windows
set SKILLS_DIRECTORIES=C:\path\to\custom\skills
```

## 🏗️ 项目结构

```
skill-fusion/
├── src/
│   ├── agent/                    # Agent 实现
│   │   └── react_agent.py       # ReAct agent
│   ├── tools/                    # 工具系统
│   │   ├── registry.py          # 工具注册
│   │   ├── builtin.py           # 基础工具
│   │   ├── file_operations.py   # 文件操作
│   │   ├── skill_operations.py  # 技能工具
│   │   ├── shell_executor.py    # 跨平台 Shell
│   │   └── error_formatter.py   # 错误格式化
│   ├── skills/                   # 技能管理
│   │   └── manager.py           # 技能管理器
│   └── core/                     # 核心功能
│       ├── config.py            # 配置管理
│       └── exceptions.py        # 异常类型
├── skills/                       # 内置技能
│   ├── pdf/                     # PDF 操作
│   └── xlsx/                    # Excel 操作
├── examples/                     # 使用示例
├── tests/                        # 单元测试
└── .env.example                 # 环境变量模板
```

## 🔧 高级配置

### 自定义 OpenAI 端点

```python
agent = ReActAgent(
    api_key="your-api-key",
    base_url="https://custom-endpoint.com/v1",
    timeout=60.0,
    max_retries=5
)
```

### 自定义工作目录

```python
agent = ReActAgent(
    working_directory="/path/to/workspace"
)
```

### 自定义技能目录

```python
agent = ReActAgent(
    system_skills_dir="./my_system_skills",
    user_skills_dirs=["/path/to/user/skills1", "/path/to/user/skills2"]
)
```

### 消息优化

```python
agent = ReActAgent(
    max_context_tokens=50000  # 超出时自动优化
)
```

## 🛠️ 可用工具

### 内置工具
- `calculator`: 数学计算
- `get_current_time`: 获取当前日期和时间
- `execute_shell_command`: 跨平台 Shell 命令执行
- `get_system_environment`: 系统信息

### 文件操作
- `read_text_file`, `write_file`, `edit_file`
- `read_media_file`: 图像/PDF 读取（支持视觉）
- `list_directory`, `create_directory`
- `move_file`, `search_files`, `directory_tree`

### 技能操作
- `list_skills`: 列出可用技能
- `read_skill`: 加载技能说明
- `list_skill_files`, `read_skill_file`: 访问技能文件
- `get_skill_script_path`: 获取脚本路径

## 🧪 测试

```bash
# 运行测试
pytest

# 运行测试并显示覆盖率
pytest --cov=src --cov-report=term-missing
```

## 📚 文档

- [API 参考](docs/API.md) - 详细的 API 文档
- [技能开发指南](docs/SKILLS.md) - 创建自定义技能
- [工具开发指南](docs/TOOLS.md) - 创建自定义工具
- [示例](examples/) - 使用示例

## 🤝 贡献

欢迎贡献！请随时提交 Pull Request。

## 📄 许可证

[在此添加许可证信息]

## 🔗 链接

- [GitHub 仓库](https://github.com/yourusername/skill-fusion)
- [问题追踪](https://github.com/yourusername/skill-fusion/issues)
- [更新日志](CHANGELOG.md)
