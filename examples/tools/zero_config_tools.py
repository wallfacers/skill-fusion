"""
Zero-Config Tool Registration Example

Demonstrates the ultimate simplicity of tool registration - just add @tool()
and the decorator automatically extracts everything from your function!
"""

from src import ReActAgent, tool


# Example 1: Minimal annotation - Everything auto-extracted!
@tool()
def reverse_text(text: str) -> str:
    """
    Reverse the input text string.

    Args:
        text: The text string to reverse

    Returns:
        The reversed text string
    """
    return text[::-1]


# Example 2: Function with default parameters
@tool()
def greet(name: str, language: str = "en") -> str:
    """
    Generate a greeting message in the specified language.

    Args:
        name: The name of the person to greet
        language: Language code ('en' for English, 'zh' for Chinese)

    Returns:
        Greeting message in the specified language
    """
    greetings = {
        "en": f"Hello, {name}! Nice to meet you!",
        "zh": f"你好，{name}！很高兴见到你！",
        "es": f"¡Hola, {name}! ¡Encantado de conocerte!",
        "fr": f"Bonjour, {name}! Enchanté de vous rencontrer!"
    }
    return greetings.get(language, greetings["en"])


# Example 3: Function with multiple parameters and types
@tool()
def calculate_discount(price: float, discount_percent: int, min_price: float = 10.0) -> str:
    """
    Calculate final price after applying discount.

    Args:
        price: Original price of the item
        discount_percent: Discount percentage (0-100)
        min_price: Minimum price threshold for applying discount

    Returns:
        Description of the discount calculation result
    """
    if price < min_price:
        return f"Price ${price:.2f} is below minimum ${min_price:.2f}. No discount applied."

    discount_amount = price * (discount_percent / 100)
    final_price = price - discount_amount

    return (f"Original price: ${price:.2f}, "
            f"Discount: {discount_percent}% (${discount_amount:.2f}), "
            f"Final price: ${final_price:.2f}")


# Example 4: Simple function without type hints (still works!)
@tool()
def uppercase(text):
    """
    Convert text to uppercase.

    Args:
        text: Text to convert
    """
    return str(text).upper()


def main():
    """Demonstrate zero-config tool registration"""

    print("=" * 80)
    print("Zero-Config Tool Registration Demo")
    print("=" * 80)

    # Create agent
    agent = ReActAgent(
        model="qwen3-max",
        verbose=True,
        register_default_tools=False
    )

    # Register all tools - just pass the functions!
    # Everything is automatically extracted:
    # - name: from function name
    # - description: from docstring first line/paragraph
    # - input_model: auto-generated from function signature and Args section
    print("\n✅ Registering tools with zero configuration...\n")

    agent.register_tool(reverse_text)
    agent.register_tool(greet)
    agent.register_tool(calculate_discount)
    agent.register_tool(uppercase)

    print(f"\n📋 Registered tools: {agent.get_registered_tools()}")
    print("\n" + "=" * 80)

    # Test 1: Reverse text
    print("\n🧪 Test 1: Reverse text")
    print("-" * 80)
    result1 = agent.run("请把 'Hello World' 反转")
    print(f"\n✅ Result: {result1}")

    # Test 2: Greeting
    print("\n" + "=" * 80)
    print("\n🧪 Test 2: Multilingual greeting")
    print("-" * 80)
    result2 = agent.run("用中文向 Alice 打招呼")
    print(f"\n✅ Result: {result2}")

    # Test 3: Discount calculation
    print("\n" + "=" * 80)
    print("\n🧪 Test 3: Discount calculation")
    print("-" * 80)
    result3 = agent.run("一个商品原价100美元，打8折后多少钱？")
    print(f"\n✅ Result: {result3}")

    # Test 4: Uppercase conversion
    print("\n" + "=" * 80)
    print("\n🧪 Test 4: Uppercase conversion")
    print("-" * 80)
    result4 = agent.run("把 'hello world' 转换成大写")
    print(f"\n✅ Result: {result4}")

    print("\n" + "=" * 80)
    print("✅ All zero-config tests completed!")
    print("=" * 80)


def show_auto_extraction_info():
    """Show what gets auto-extracted from each function"""

    print("\n" + "=" * 80)
    print("Auto-Extracted Metadata Inspection")
    print("=" * 80)

    functions = [reverse_text, greet, calculate_discount, uppercase]

    for func in functions:
        metadata = func._tool_metadata
        print(f"\n📝 Function: {func.__name__}")
        print(f"   Name: {metadata['name']}")
        print(f"   Description: {metadata['description'][:80]}...")
        print(f"   Input Model: {metadata['input_model'].__name__ if metadata['input_model'] else 'None'}")

        if metadata['input_model']:
            print(f"   Model Fields:")
            for field_name, field_info in metadata['input_model'].model_fields.items():
                print(f"      - {field_name}: {field_info.annotation.__name__ if hasattr(field_info.annotation, '__name__') else str(field_info.annotation)}")
                print(f"        Description: {field_info.description}")
                if field_info.default is not None:
                    print(f"        Default: {field_info.default}")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    # Show metadata extraction
    show_auto_extraction_info()

    # Run demos
    main()

    print("\n" + "=" * 80)
    print("🎉 Amazing! You just registered tools with ZERO configuration!")
    print("Just add @tool() and everything is auto-extracted from your code!")
    print("=" * 80)
