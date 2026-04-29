import os
import sys
from datetime import datetime

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header(title):
    clear_screen()
    print("=" * 60)
    print(f"{title:^60}")
    print("=" * 60)
    print()

def print_menu(options, title="菜单"):
    print(f"\n{title}:")
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")
    print(f"  0. 返回上级菜单")

def get_user_choice(prompt="请选择: ", valid_choices=None):
    while True:
        try:
            choice = input(prompt).strip()
            if not choice:
                print("输入不能为空，请重新输入。")
                continue
            
            if valid_choices is not None:
                if choice not in valid_choices:
                    print(f"无效选择，请选择 {valid_choices} 中的一个。")
                    continue
            
            return choice
        except KeyboardInterrupt:
            print("\n操作已取消。")
            return None

def get_input(prompt, required=True, default=None):
    while True:
        if default:
            value = input(f"{prompt} [默认: {default}]: ").strip()
            if not value:
                return default
        else:
            value = input(f"{prompt}: ").strip()
        
        if required and not value:
            print("输入不能为空，请重新输入。")
            continue
        
        return value

def get_integer(prompt, min_value=None, max_value=None, default=None):
    while True:
        try:
            if default is not None:
                value_str = input(f"{prompt} [默认: {default}]: ").strip()
                if not value_str:
                    return default
            else:
                value_str = input(f"{prompt}: ").strip()
            
            value = int(value_str)
            
            if min_value is not None and value < min_value:
                print(f"输入值不能小于 {min_value}，请重新输入。")
                continue
            
            if max_value is not None and value > max_value:
                print(f"输入值不能大于 {max_value}，请重新输入。")
                continue
            
            return value
        except ValueError:
            print("请输入有效的整数。")
        except KeyboardInterrupt:
            print("\n操作已取消。")
            return None

def confirm_action(prompt="确定要执行此操作吗？"):
    while True:
        choice = input(f"{prompt} (y/n): ").strip().lower()
        if choice in ['y', 'yes']:
            return True
        elif choice in ['n', 'no']:
            return False
        else:
            print("请输入 y 或 n。")

def format_date(date_obj):
    if date_obj:
        return date_obj.strftime('%Y-%m-%d %H:%M:%S')
    return "无"

def print_table(headers, rows, title=None):
    if title:
        print(f"\n{title}")
    
    if not headers or not rows:
        print("无数据可显示。")
        return
    
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(col_widths):
                col_widths[i] = max(col_widths[i], len(str(cell)))
    
    separator = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"
    header_row = "|" + "|".join(f" {h:^{w}} " for h, w in zip(headers, col_widths)) + "|"
    
    print(separator)
    print(header_row)
    print(separator)
    
    for row in rows:
        data_row = "|" + "|".join(f" {str(cell):<{w}} " for cell, w in zip(row, col_widths)) + "|"
        print(data_row)
    
    print(separator)

def pause():
    input("\n按回车键继续...")

def print_success(message):
    print(f"\n[✓] {message}")

def print_error(message):
    print(f"\n[✗] {message}")

def print_info(message):
    print(f"\n[i] {message}")

def print_warning(message):
    print(f"\n[!] {message}")
