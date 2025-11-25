# openpyxl Complete Reference Guide

This document provides comprehensive examples and detailed explanations for all common Excel operations using openpyxl.

## Table of Contents
1. [Complete Creation Workflow](#complete-creation-workflow)
2. [Reading and Parsing Data](#reading-and-parsing-data)
3. [Modifying Existing Files](#modifying-existing-files)
4. [Large File Processing](#large-file-processing)
5. [Multi-Sheet Operations](#multi-sheet-operations)
6. [Advanced Formatting](#advanced-formatting)
7. [Common Pitfalls](#common-pitfalls)

---

## Complete Creation Workflow

### Demo 1: Create Excel with Headers, Data, and Styling

This example demonstrates a complete workflow from creation to saving:

```python
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter


def create_employee_report():
    """Create a formatted employee report Excel file"""
    
    # 1. Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Employee Data"

    # 2. Define and write headers
    headers = ["Employee ID", "Name", "Department", "Salary", "Join Date"]
    ws.append(headers)

    # 3. Style header row
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # 4. Add sample data
    employees = [
        [1001, "Zhang San", "Engineering", 85000, "2020-03-15"],
        [1002, "Li Si", "Marketing", 72000, "2021-06-01"],
        [1003, "Wang Wu", "Sales", 68000, "2019-11-20"],
        [1004, "Zhao Liu", "Engineering", 92000, "2018-05-10"],
    ]

    for employee in employees:
        ws.append(employee)

    # 5. Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        
        for cell in column:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))
        
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    # 6. Add summary row
    summary_row = ws.max_row + 2
    ws[f"A{summary_row}"] = "Total Employees:"
    ws[f"B{summary_row}"] = len(employees)
    ws[f"A{summary_row}"].font = Font(bold=True)

    # 7. Save workbook
    wb.save("employee_report.xlsx")
    print("✓ Employee report created: employee_report.xlsx")


if __name__ == "__main__":
    create_employee_report()
```

**Key Techniques Demonstrated:**
- Creating and naming worksheets
- Writing headers and data rows
- Applying multiple style attributes (font, fill, alignment)
- Auto-adjusting column widths
- Adding calculated or summary rows

---

## Reading and Parsing Data

### Demo 2: Read Excel File with Multiple Methods

```python
from openpyxl import load_workbook


def read_excel_various_methods():
    """Demonstrate different ways to read Excel data"""
    
    wb = load_workbook("employee_report.xlsx")
    ws = wb.active

    print("=== Method 1: Iterate Rows (with values only) ===")
    for row in ws.iter_rows(min_row=2, values_only=True):
        emp_id, name, dept, salary, join_date = row
        print(f"Employee: {name}, Department: {dept}, Salary: ${salary}")

    print("\n=== Method 2: Access Specific Cells ===")
    name_cell = ws["B2"]
    print(f"Name in B2: {name_cell.value}")

    print("\n=== Method 3: Iterate by Columns ===")
    for col in ws.iter_cols(min_row=2, max_col=2, values_only=True):
        print(f"Names column: {col}")

    print("\n=== Method 4: Access Range ===")
    for row in ws["A2:C5"]:
        values = [cell.value for cell in row]
        print(values)

    # Get all sheet names
    print(f"\n=== Available Sheets: {wb.sheetnames} ===")


if __name__ == "__main__":
    read_excel_various_methods()
```

**Reading Modes:**
- `values_only=True`: Returns cell values directly (faster)
- `values_only=False`: Returns Cell objects with formatting info
- Cell ranges: `ws["A1:C5"]` returns 2D array of cells
- Single cells: `ws["A1"]` or `ws.cell(row=1, column=1)`

---

## Modifying Existing Files

### Demo 3: Update Cell Values and Add New Data

```python
from openpyxl import load_workbook


def update_salaries():
    """Give all employees a 10% raise"""
    
    wb = load_workbook("employee_report.xlsx")
    ws = wb.active

    # Update salary column (column 4)
    for row in range(2, ws.max_row + 1):
        current_salary = ws.cell(row=row, column=4).value
        
        if isinstance(current_salary, (int, float)):
            new_salary = current_salary * 1.10
            ws.cell(row=row, column=4).value = round(new_salary, 2)
            
            # Add visual indicator
            ws.cell(row=row, column=6).value = "✓ Updated"

    # Add new column header
    ws.cell(row=1, column=6).value = "Status"
    ws.cell(row=1, column=6).font = Font(bold=True)

    wb.save("employee_report_updated.xlsx")
    print("✓ Salaries updated: employee_report_updated.xlsx")


if __name__ == "__main__":
    update_salaries()
```

**Modification Best Practices:**
- Always load the file first with `load_workbook()`
- Use `ws.max_row` and `ws.max_column` to find data boundaries
- Save to a new filename to preserve original data
- Check data types before performing calculations

---

## Large File Processing

### Demo 4: Efficient Reading of Large Files

```python
from openpyxl import load_workbook


def process_large_file_efficiently():
    """Read large Excel files without loading entire file into memory"""
    
    # Enable read-only mode
    wb = load_workbook("large_dataset.xlsx", read_only=True, data_only=True)
    ws = wb.active

    print("Processing large file in read-only mode...")
    
    row_count = 0
    total_sum = 0
    
    # Process in batches
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is not None:  # Skip empty rows
            row_count += 1
            
            # Example: sum values in column 3
            if len(row) > 2 and isinstance(row[2], (int, float)):
                total_sum += row[2]
        
        # Progress indicator for very large files
        if row_count % 10000 == 0:
            print(f"Processed {row_count} rows...")

    print(f"\n✓ Total rows: {row_count}")
    print(f"✓ Sum of column 3: {total_sum}")
    
    wb.close()  # Important: close file handle


if __name__ == "__main__":
    process_large_file_efficiently()
```

**Large File Strategies:**
- Use `read_only=True` for files with 100K+ rows
- `data_only=True` loads formula results, not formulas
- Process data in batches/chunks
- Always close the workbook with `wb.close()`
- Use `values_only=True` to avoid creating cell objects

---

## Multi-Sheet Operations

### Demo 5: Create Workbook with Multiple Sheets

```python
from openpyxl import Workbook
from openpyxl.styles import Font


def create_multi_sheet_workbook():
    """Create a workbook with multiple related sheets"""
    
    wb = Workbook()
    
    # Remove default sheet and create custom ones
    wb.remove(wb.active)
    
    # Sheet 1: Summary
    ws_summary = wb.create_sheet("Summary", 0)
    ws_summary["A1"] = "Company Performance Summary"
    ws_summary["A1"].font = Font(size=16, bold=True)
    ws_summary["A3"] = "Total Revenue:"
    ws_summary["B3"] = 1500000
    
    # Sheet 2: Q1 Data
    ws_q1 = wb.create_sheet("Q1 Data", 1)
    ws_q1.append(["Month", "Revenue", "Expenses"])
    ws_q1.append(["January", 450000, 320000])
    ws_q1.append(["February", 480000, 330000])
    ws_q1.append(["March", 520000, 350000])
    
    # Sheet 3: Q2 Data
    ws_q2 = wb.create_sheet("Q2 Data", 2)
    ws_q2.append(["Month", "Revenue", "Expenses"])
    ws_q2.append(["April", 510000, 340000])
    ws_q2.append(["May", 530000, 360000])
    ws_q2.append(["June", 550000, 370000])
    
    # Access sheets by name
    print(f"Available sheets: {wb.sheetnames}")
    
    wb.save("quarterly_report.xlsx")
    print("✓ Multi-sheet workbook created: quarterly_report.xlsx")


if __name__ == "__main__":
    create_multi_sheet_workbook()
```

**Sheet Management:**
- `wb.create_sheet("Name", index)`: Create new sheet at position
- `wb.remove(sheet)`: Delete a sheet
- `wb.sheetnames`: List all sheet names
- `wb["SheetName"]`: Access sheet by name
- `wb.active`: Get currently active sheet

---

## Advanced Formatting

### Demo 6: Rich Formatting Options

```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter


def create_formatted_report():
    """Create an Excel file with advanced formatting"""
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Formatted Report"

    # Define reusable styles
    title_font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    title_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    
    data_font = Font(name="Calibri", size=11)
    
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin")
    )

    # Create header row
    headers = ["Product", "Q1 Sales", "Q2 Sales", "Total", "Growth %"]
    ws.append(headers)
    
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = title_font
        cell.fill = title_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    # Add data with alternating row colors
    data = [
        ["Product A", 12000, 15000, 27000, 25.0],
        ["Product B", 18000, 19000, 37000, 5.6],
        ["Product C", 9000, 11000, 20000, 22.2],
    ]

    light_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    
    for idx, row_data in enumerate(data, start=2):
        ws.append(row_data)
        
        for col in range(1, len(headers) + 1):
            cell = ws.cell(row=idx, column=col)
            cell.font = data_font
            cell.border = thin_border
            
            # Alternate row colors
            if idx % 2 == 0:
                cell.fill = light_fill
            
            # Format numbers
            if col in [2, 3, 4]:  # Sales columns
                cell.number_format = "$#,##0"
            elif col == 5:  # Percentage column
                cell.number_format = "0.0%"

    # Auto-fit columns
    for col in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = 15

    # Merge cells for title
    ws.insert_rows(1)
    ws.merge_cells("A1:E1")
    ws["A1"] = "Sales Performance Report 2024"
    ws["A1"].font = Font(size=16, bold=True)
    ws["A1"].alignment = Alignment(horizontal="center")

    wb.save("formatted_sales_report.xlsx")
    print("✓ Formatted report created: formatted_sales_report.xlsx")


if __name__ == "__main__":
    create_formatted_report()
```

**Styling Options:**
- **Font**: `Font(name, size, bold, italic, color)`
- **Fill**: `PatternFill(start_color, end_color, fill_type)`
- **Border**: `Border(left, right, top, bottom)` with `Side(style)`
- **Alignment**: `Alignment(horizontal, vertical, wrap_text)`
- **Number Format**: `cell.number_format = "format_string"`

---

## Common Pitfalls

### Issue 1: Formula Calculation
```python
# ❌ Wrong: Formulas won't recalculate automatically
wb = load_workbook("file.xlsx", data_only=True)
# This loads formula RESULTS, not formulas

# ✓ Correct: Load formulas
wb = load_workbook("file.xlsx", data_only=False)
# Or open file in Excel first to calculate, then load with data_only=True
```

### Issue 2: Read-Only Mode Limitations
```python
# ❌ Wrong: Can't modify in read-only mode
wb = load_workbook("file.xlsx", read_only=True)
ws = wb.active
ws["A1"] = "New Value"  # This will fail!

# ✓ Correct: Load in normal mode for modifications
wb = load_workbook("file.xlsx")
```

### Issue 3: Memory Issues with Large Files
```python
# ❌ Wrong: Loading entire file into memory
wb = load_workbook("huge_file.xlsx")
for row in ws.rows:  # Creates objects for ALL cells
    process(row)

# ✓ Correct: Use read-only mode
wb = load_workbook("huge_file.xlsx", read_only=True)
for row in ws.iter_rows(values_only=True):  # Streams data
    process(row)
```

### Issue 4: Column Letter Conversion
```python
# ❌ Wrong: Hardcoding column letters
for i in range(1, 100):
    col_letter = ???  # How to convert 27 to "AA"?

# ✓ Correct: Use utility function
from openpyxl.utils import get_column_letter
for i in range(1, 100):
    col_letter = get_column_letter(i)
```

---

## Quick Reference Table

| Operation | Code | Notes |
|-----------|------|-------|
| Create workbook | `wb = Workbook()` | Returns new workbook |
| Open file | `wb = load_workbook("file.xlsx")` | Use `read_only=True` for large files |
| Get active sheet | `ws = wb.active` | Returns default sheet |
| Create new sheet | `ws = wb.create_sheet("Name")` | Optional index parameter |
| Write single cell | `ws["A1"] = "Value"` | Direct cell access |
| Write row | `ws.append([1, 2, 3])` | Adds row at end |
| Read cell | `value = ws["A1"].value` | Returns cell value |
| Iterate rows | `for row in ws.iter_rows()` | Use `values_only=True` for values |
| Get max row | `max_row = ws.max_row` | Returns last row number |
| Merge cells | `ws.merge_cells("A1:B2")` | Combines cell range |
| Save workbook | `wb.save("output.xlsx")` | Writes to disk |

---

## Additional Resources

- Official Documentation: https://openpyxl.readthedocs.io
- Performance Guide: Use read-only mode for files >50MB
- Style Gallery: See `openpyxl.styles` module for all formatting options