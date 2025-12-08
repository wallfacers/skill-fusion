"""
ReAct Agent 单元测试（完整版）

测试内容：
1. ToolRegistry 基础功能
2. Pydantic 工具注册
3. 装饰器注册
4. 类型验证
5. ReActAgent 核心功能
6. 动态系统提示词
7. 环境变量配置
"""

import pytest
from unittest.mock import patch, MagicMock
from pydantic import BaseModel, Field, ValidationError

from src.agent.react_agent import ReActAgent
from src.tools.registry import ToolRegistry, tool, create_input_model
from src.core.exceptions import ToolError, ToolValidationError
from src.core.config import build_openai_client_kwargs, get_env_value, get_env_float


# ==================== 测试用 Pydantic 模型 ====================

class AddInput(BaseModel):
    """加法工具输入"""
    a: int = Field(description="第一个数字")
    b: int = Field(description="第二个数字")


class MultiplyInput(BaseModel):
    """乘法工具输入"""
    x: float = Field(description="第一个数字")
    y: float = Field(description="第二个数字")


def add(a: int, b: int) -> int:
    """加法函数"""
    return a + b


def multiply(x: float, y: float) -> float:
    """乘法函数"""
    return x * y


# ==================== ToolRegistry 测试 ====================

class TestToolRegistry:
    """测试工具注册器"""

    def test_register_tool_traditional(self):
        """测试传统方式注册工具"""
        registry = ToolRegistry(verbose=False)

        def mock_tool(x: int) -> int:
            return x * 2

        schema = {
            "type": "function",
            "function": {
                "name": "mock_tool",
                "description": "测试工具",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "x": {"type": "integer"}
                    },
                    "required": ["x"]
                }
            }
        }

        registry.register("mock_tool", mock_tool, schema)

        assert "mock_tool" in registry.tools
        assert len(registry.schemas) == 1

    def test_register_tool_pydantic(self):
        """测试使用 Pydantic 注册工具"""
        registry = ToolRegistry(verbose=False)

        registry.register_pydantic(
            name="add",
            func=add,
            input_model=AddInput,
            description="加法工具"
        )

        assert "add" in registry.tools
        assert len(registry.schemas) == 1

    def test_execute_tool_success(self):
        """测试成功执行工具"""
        registry = ToolRegistry(verbose=False)
        registry.register_pydantic("add", add, AddInput)

        result = registry.execute("add", {"a": 3, "b": 5})
        assert result == "8"

    def test_execute_nonexistent_tool(self):
        """测试执行不存在的工具"""
        registry = ToolRegistry(verbose=False)

        with pytest.raises(ToolError, match="工具 'nonexistent' 不存在"):
            registry.execute("nonexistent", {})

    def test_execute_with_validation_error(self):
        """测试 Pydantic 验证失败"""
        registry = ToolRegistry(verbose=False)
        registry.register_pydantic("add", add, AddInput)

        with pytest.raises(ToolValidationError):
            registry.execute("add", {"a": "not_a_number", "b": 5})

    def test_execute_with_missing_parameter(self):
        """测试缺少必需参数"""
        registry = ToolRegistry(verbose=False)
        registry.register_pydantic("add", add, AddInput)

        with pytest.raises(ToolValidationError):
            registry.execute("add", {"a": 3})

    def test_get_tool_names(self):
        """测试获取工具名称列表"""
        registry = ToolRegistry(verbose=False)
        registry.register_pydantic("add", add, AddInput)
        registry.register_pydantic("multiply", multiply, MultiplyInput)

        tool_names = registry.get_tool_names()
        assert "add" in tool_names
        assert "multiply" in tool_names
        assert len(tool_names) == 2

    def test_get_tool_info(self):
        """测试获取单个工具信息"""
        registry = ToolRegistry(verbose=False)
        registry.register_pydantic("add", add, AddInput, "加法工具")

        info = registry.get_tool_info("add")
        assert info is not None
        assert info["name"] == "add"
        assert "加法工具" in info["description"]

    def test_get_all_tools_info(self):
        """测试获取所有工具信息"""
        registry = ToolRegistry(verbose=False)
        registry.register_pydantic("add", add, AddInput)
        registry.register_pydantic("multiply", multiply, MultiplyInput)

        all_info = registry.get_all_tools_info()
        assert len(all_info) == 2
        assert all([info["name"] in ["add", "multiply"] for info in all_info])

    def test_clear_registry(self):
        """测试清空注册器"""
        registry = ToolRegistry(verbose=False)
        registry.register_pydantic("add", add, AddInput)

        assert len(registry.tools) == 1

        registry.clear()

        assert len(registry.tools) == 0
        assert len(registry.schemas) == 0
        assert len(registry.validators) == 0


class TestToolDecorator:
    """测试装饰器注册"""

    def test_decorator_with_pydantic_model(self):
        """测试使用 Pydantic 模型的装饰器"""
        registry = ToolRegistry(verbose=False)

        @tool(registry, input_model=AddInput)
        def add_decorated(a: int, b: int) -> int:
            return a + b

        assert "add_decorated" in registry.tools
        result = registry.execute("add_decorated", {"a": 10, "b": 20})
        assert result == "30"

    def test_decorator_with_custom_name(self):
        """测试自定义工具名称"""
        registry = ToolRegistry(verbose=False)

        @tool(registry, name="custom_add", input_model=AddInput)
        def add_func(a: int, b: int) -> int:
            return a + b

        assert "custom_add" in registry.tools
        assert "add_func" not in registry.tools


class TestCreateInputModel:
    """测试动态创建输入模型"""

    def test_create_simple_model(self):
        """测试创建简单模型"""
        TestModel = create_input_model(
            'TestModel',
            name=(str, Field(description="名称")),
            age=(int, Field(description="年龄"))
        )

        instance = TestModel(name="Alice", age=30)
        assert instance.name == "Alice"
        assert instance.age == 30

    def test_create_model_with_validation_error(self):
        """测试模型验证错误"""
        TestModel = create_input_model(
            'TestModel',
            value=(int, Field(description="数值"))
        )

        with pytest.raises(ValidationError):
            TestModel(value="not_an_int")


# ==================== ReActAgent 测试 ====================

class TestReActAgent:
    """测试 ReAct Agent"""

    def test_initialization_with_api_key(self):
        """测试使用 API key 初始化"""
        agent = ReActAgent(api_key="test-key", verbose=False)
        assert agent.api_key == "test-key"
        assert agent.model == "gpt-4o-mini"
        assert agent.max_iterations == 10

    def test_initialization_without_api_key(self):
        """测试没有 API key 时初始化失败"""
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(ValueError, match="必须提供 OpenAI API 密钥"):
                ReActAgent()

    @patch.dict('os.environ', {'OPENAI_API_KEY': 'test-env-key'})
    def test_initialization_with_env_variable(self):
        """测试从环境变量读取 API key"""
        agent = ReActAgent(verbose=False)
        assert agent.api_key == "test-env-key"

    @patch.dict('os.environ', {
        'OPENAI_API_KEY': 'test-key',
        'OPENAI_BASE_URL': 'https://test-url.com/v1'
    })
    def test_initialization_with_env_base_url(self):
        """测试从环境变量读取 base_url"""
        with patch('src.react_agent.OpenAI') as mock_openai:
            agent = ReActAgent(verbose=False)
            call_kwargs = mock_openai.call_args[1]
            assert call_kwargs['base_url'] == 'https://test-url.com/v1'

    def test_initialization_with_base_url(self):
        """测试自定义 base_url"""
        with patch('src.react_agent.OpenAI') as mock_openai:
            agent = ReActAgent(
                api_key="test-key",
                base_url="https://custom-endpoint.com/v1",
                verbose=False
            )
            call_kwargs = mock_openai.call_args[1]
            assert call_kwargs['base_url'] == "https://custom-endpoint.com/v1"

    def test_initialization_with_extra_params(self):
        """测试传入额外的 OpenAI 参数"""
        with patch('src.react_agent.OpenAI') as mock_openai:
            agent = ReActAgent(
                api_key="test-key",
                timeout=60.0,
                max_retries=5,
                organization="test-org",
                verbose=False
            )
            call_kwargs = mock_openai.call_args[1]
            assert call_kwargs['timeout'] == 60.0
            assert call_kwargs['max_retries'] == 5
            assert call_kwargs['organization'] == "test-org"

    def test_register_custom_tool_with_pydantic(self):
        """测试使用 Pydantic 注册自定义工具"""
        agent = ReActAgent(api_key="test-key", verbose=False)
        initial_count = len(agent.get_registered_tools())

        agent.register_tool("multiply", multiply, input_model=MultiplyInput)

        assert "multiply" in agent.get_registered_tools()
        assert len(agent.get_registered_tools()) == initial_count + 1

    def test_custom_system_prompt_template(self):
        """测试自定义系统提示词模板"""
        custom_template = "这是一个自定义的系统提示词模板。\n"

        agent = ReActAgent(
            api_key="test-key",
            verbose=False,
            system_prompt_template=custom_template
        )

        system_prompt = agent.get_system_prompt()
        assert "自定义的系统提示词模板" in system_prompt

    def test_system_prompt_with_no_tools(self):
        """测试没有工具时的系统提示词"""
        agent = ReActAgent(api_key="test-key", verbose=False, register_default_tools=False)

        system_prompt = agent.get_system_prompt()
        assert "没有可用的工具" in system_prompt

    def test_agent_without_default_tools(self):
        """测试不注册默认工具"""
        agent = ReActAgent(api_key="test-key", verbose=False, register_default_tools=False)

        tools = agent.get_registered_tools()
        assert len(tools) == 0
        assert "calculator" not in tools
        assert "search" not in tools

    def test_agent_with_default_tools(self):
        """测试注册默认工具（默认行为）"""
        agent = ReActAgent(api_key="test-key", verbose=False)

        tools = agent.get_registered_tools()
        assert len(tools) > 0
        assert "calculator" in tools
        assert "search" in tools
        assert "get_current_time" in tools

    @patch('src.react_agent.OpenAI')
    def test_run_without_tools_no_error(self, mock_openai_class):
        """测试没有工具时调用 API 不会出错"""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        mock_response = MagicMock()
        mock_message = MagicMock()
        mock_message.content = "这是一个回答"
        mock_message.tool_calls = None
        mock_response.choices = [MagicMock(message=mock_message)]

        mock_client.chat.completions.create.return_value = mock_response

        agent = ReActAgent(api_key="test-key", verbose=False, register_default_tools=False)
        result = agent.run("你好")

        assert result == "这是一个回答"

        # 验证 API 调用参数不包含 tools
        call_args = mock_client.chat.completions.create.call_args[1]
        assert "tools" not in call_args
        assert "tool_choice" not in call_args

    @patch('src.react_agent.OpenAI')
    def test_run_with_tools_includes_tools_param(self, mock_openai_class):
        """测试有工具时 API 调用包含 tools 参数"""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        mock_response = MagicMock()
        mock_message = MagicMock()
        mock_message.content = "这是一个回答"
        mock_message.tool_calls = None
        mock_response.choices = [MagicMock(message=mock_message)]

        mock_client.chat.completions.create.return_value = mock_response

        agent = ReActAgent(api_key="test-key", verbose=False, register_default_tools=True)
        result = agent.run("你好")

        # 验证 API 调用参数包含 tools
        call_args = mock_client.chat.completions.create.call_args[1]
        assert "tools" in call_args
        assert "tool_choice" in call_args
        assert len(call_args["tools"]) > 0

    @patch('src.react_agent.OpenAI')
    def test_run_without_tool_calls(self, mock_openai_class):
        """测试没有工具调用的简单对话"""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        mock_response = MagicMock()
        mock_message = MagicMock()
        mock_message.content = "这是一个简单的回答"
        mock_message.tool_calls = None
        mock_response.choices = [MagicMock(message=mock_message)]

        mock_client.chat.completions.create.return_value = mock_response

        agent = ReActAgent(api_key="test-key", verbose=False)
        result = agent.run("你好")

        assert result == "这是一个简单的回答"
        assert mock_client.chat.completions.create.called

    @patch('src.react_agent.OpenAI')
    def test_run_with_api_error(self, mock_openai_class):
        """测试 API 调用失败"""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        mock_client.chat.completions.create.side_effect = Exception("API Error")

        agent = ReActAgent(api_key="test-key", verbose=False)
        result = agent.run("测试")

        assert "错误" in result
        assert "API Error" in result


# ==================== 集成测试 ====================

class TestIntegration:
    """集成测试"""

    def test_full_workflow_with_pydantic(self):
        """测试完整的 Pydantic 工作流"""
        registry = ToolRegistry(verbose=False)

        registry.register_pydantic("add", add, AddInput)
        registry.register_pydantic("multiply", multiply, MultiplyInput)

        result1 = registry.execute("add", {"a": 5, "b": 3})
        assert result1 == "8"

        result2 = registry.execute("multiply", {"x": 2.5, "y": 4.0})
        assert result2 == "10.0"

    def test_decorator_workflow(self):
        """测试装饰器工作流"""
        registry = ToolRegistry(verbose=False)

        @tool(registry, input_model=AddInput)
        def add_tool(a: int, b: int) -> int:
            return a + b

        @tool(registry, input_model=MultiplyInput)
        def multiply_tool(x: float, y: float) -> float:
            return x * y

        assert "add_tool" in registry.get_tool_names()
        assert "multiply_tool" in registry.get_tool_names()

        result1 = registry.execute("add_tool", {"a": 10, "b": 20})
        assert result1 == "30"

    @patch.dict('os.environ', {
        'OPENAI_API_KEY': 'test-key',
        'OPENAI_BASE_URL': 'https://test.com/v1',
        'OPENAI_TIMEOUT': '45.0'
    })
    def test_env_config_integration(self):
        """测试环境变量配置集成"""
        with patch('src.react_agent.OpenAI') as mock_openai:
            agent = ReActAgent(verbose=False)

            call_kwargs = mock_openai.call_args[1]
            assert call_kwargs['base_url'] == 'https://test.com/v1'
            assert call_kwargs['timeout'] == 45.0

    def test_agent_with_custom_tools_and_prompt(self):
        """测试自定义工具和提示词的完整流程"""
        custom_template = "自定义 Agent\n"

        agent = ReActAgent(
            api_key="test-key",
            verbose=False,
            system_prompt_template=custom_template
        )

        agent.register_tool("add", add, input_model=AddInput)

        tools = agent.get_registered_tools()
        assert "add" in tools

        prompt = agent.get_system_prompt()
        assert "自定义 Agent" in prompt
        assert "add" in prompt


# ==================== 配置模块测试 ====================

class TestConfig:
    """测试配置模块"""

    @patch.dict('os.environ', {'TEST_KEY': 'test_value'})
    def test_get_env_value(self):
        """测试获取环境变量"""
        assert get_env_value('TEST_KEY') == 'test_value'
        assert get_env_value('NOT_EXIST', 'default') == 'default'

    @patch.dict('os.environ', {'FLOAT_KEY': '3.14'})
    def test_get_env_float(self):
        """测试获取浮点数环境变量"""
        assert get_env_float('FLOAT_KEY') == 3.14
        assert get_env_float('NOT_EXIST', 1.0) == 1.0

    @patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key'})
    def test_build_openai_client_kwargs(self):
        """测试构建 OpenAI 客户端参数"""
        kwargs = build_openai_client_kwargs()
        assert kwargs['api_key'] == 'test-key'
        assert 'max_retries' in kwargs

    @patch.dict('os.environ', {
        'OPENAI_API_KEY': 'env-key',
        'OPENAI_BASE_URL': 'https://env-url.com/v1'
    })
    def test_build_openai_client_kwargs_with_params(self):
        """测试参数优先级"""
        kwargs = build_openai_client_kwargs(
            base_url='https://param-url.com/v1'  # 参数应该覆盖环境变量
        )
        assert kwargs['base_url'] == 'https://param-url.com/v1'


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=src", "--cov-report=term-missing"])
