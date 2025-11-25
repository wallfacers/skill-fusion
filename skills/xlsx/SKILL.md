---
name: xlsx
description: Process Excel files using Python openpyxl library - create, read, write, modify xlsx files with formatting and styles
version: 1.0.0
dependencies: python>=3.8, openpyxl>=3.1.5, pillow>=10.0.0
---

# Excel Operations Xlsx Skill

This Skill provides comprehensive guidance for working with Excel files using the Python openpyxl library. Use this Skill when tasks involve creating, reading, writing, or modifying .xlsx files.

## When to Use This Xlsx Skill

You should load this Skill when:
- Creating new Excel workbooks from scratch
- Reading data from existing .xlsx files
- Writing or modifying Excel cell data
- Applying formatting, styles, or formulas to Excel files
- Working with multiple worksheets
- Processing large Excel files efficiently
- Adding images or charts to Excel workbooks

## Core Capabilities

### 1. **Create Excel Files**
- Generate new workbooks with single or multiple sheets
- Write headers and data rows
- Apply cell formatting (fonts, colors, alignment)
- Merge cells and auto-adjust column widths
- Save workbooks to disk

### 2. **Read Excel Files**
- Load existing workbooks (standard and read-only modes)
- Iterate through rows and columns
- Access specific cells or ranges
- Handle large files with memory efficiency
- Extract values and formulas

### 3. **Modify Excel Files**
- Update cell values and formulas
- Add or delete rows and columns
- Change cell styles and formatting
- Insert images and charts
- Save modifications to existing files

## Quick Start Examples

### Example 1: Create Basic Excel File
```python
from openpyxl import Workbook

wb = Workbook()
ws = wb.active
ws.title = "My Sheet"

# Write data
ws["A1"] = "Hello"
ws["B1"] = 123

wb.save("output.xlsx")
```

### Example 2: Read Excel File
```python
from openpyxl import load_workbook

wb = load_workbook("output.xlsx")
ws = wb.active

for row in ws.iter_rows(values_only=True):
    print(row)
```

### Example 3: Apply Formatting
```python
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment

wb = Workbook()
ws = wb.active

ws["A1"] = "Formatted Title"
ws["A1"].font = Font(bold=True, size=14)
ws["A1"].alignment = Alignment(horizontal="center")

wb.save("formatted.xlsx")
```

## Key Functions Reference

| Function | Purpose | Example |
|----------|---------|---------|
| `Workbook()` | Create new workbook | `wb = Workbook()` |
| `load_workbook()` | Open existing file | `wb = load_workbook("file.xlsx")` |
| `ws.append()` | Add row of data | `ws.append([1, 2, 3])` |
| `ws.cell()` | Access specific cell | `ws.cell(row=1, column=1, value="Hi")` |
| `ws.iter_rows()` | Iterate through rows | `for row in ws.iter_rows(): ...` |
| `wb.save()` | Save workbook | `wb.save("output.xlsx")` |

## Performance Tips

1. **For Large Files**: Use `read_only=True` when loading
2. **Batch Operations**: Use `ws.append()` instead of individual cell writes
3. **Memory Efficiency**: Process data in chunks for files with millions of rows
4. **Avoid Empty Cells**: Don't access cells that don't exist unnecessarily

## Common Patterns

See the REFERENCE.md file for detailed examples including:
- Complete workflow demos
- Multi-sheet workbook creation
- Large file processing techniques
- Advanced formatting and styling
- Error handling best practices

## Important Notes

- openpyxl only handles `.xlsx` format (not `.xls`)
- `data_only=True` gets calculated formula values (doesn't recalculate)
- `read_only=True` mode cannot write changes
- Always close or save workbooks to release file handles
- Column letters (A, B, C) can be converted using `get_column_letter()`

## Installation

```bash
pip install openpyxl>=3.1.5
pip install pillow>=10.0.0  # For image support
```

## Related Resources

For comprehensive examples and advanced use cases, refer to:
- REFERENCE.md (detailed code examples)