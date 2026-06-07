#!/usr/bin/env python3
"""
md-table · Markdown 表格格式化与提取工具

零依赖，单文件，直接跑。

用法:
  python3 md_table.py format README.md          # 格式化所有表格
  python3 md_table.py csv README.md             # 提取表格为 CSV
  python3 md_table.py json README.md            # 提取表格为 JSON
  python3 md_table.py check README.md           # 检查表格结构
  python3 md_table.py format README.md --inplace # 原地改写
"""

import argparse
import csv
import json
import re
import sys
import os


def find_tables(text):
    """从 Markdown 文本中找出所有 pipe table 区域。
    返回 [(start, end, lines), ...] 其中 lines 是表行列表。
    """
    tables = []
    lines = text.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        # 检测表头行：包含 | 且不是代码块
        if '|' in line and _is_table_row(line):
            start = i
            rows = []
            while i < len(lines) and '|' in lines[i] and _is_table_row(lines[i]):
                rows.append(lines[i])
                i += 1
            end = i
            if len(rows) >= 2:  # 至少表头 + 分隔行
                tables.append((start, end, rows))
        else:
            i += 1
    return tables


def _is_table_row(line):
    """判断一行是否为 pipe table 行（排除代码块内容）。"""
    stripped = line.strip()
    if not stripped.startswith('|'):
        return False
    # 简单的启发式：pipe table 行通常以 | 开头和结尾
    # 排除明显的非表格内容
    if '|' not in stripped[1:]:
        return False
    return True


def _parse_row(line):
    """把 pipe table 行解析为单元格列表。"""
    cells = []
    # 去掉首尾空白后按 | 分割
    stripped = line.strip()
    # 去掉首尾的 |
    if stripped.startswith('|'):
        stripped = stripped[1:]
    if stripped.endswith('|'):
        stripped = stripped[:-1]
    # 分割
    for cell in stripped.split('|'):
        cells.append(cell.strip())
    return cells


def _is_separator_row(cells):
    """判断一行是否为分隔行（|---|）。"""
    return all(re.match(r'^:?-{3,}:?$', c.strip()) for c in cells if c.strip())


def _get_col_alignments(sep_cells):
    """从分隔行推断各列对齐方式。返回列表，每项为 '<'、'>' 或 None。"""
    aligns = []
    for cell in sep_cells:
        c = cell.strip()
        if c.startswith(':') and c.endswith(':'):
            aligns.append('center')
        elif c.startswith(':'):
            aligns.append('left')
        elif c.endswith(':'):
            aligns.append('right')
        else:
            aligns.append(None)
    return aligns


def _format_cell(content, width, align=None):
    """按宽度和对齐方式格式化单元格。"""
    if align == 'right':
        return content.rjust(width)
    elif align == 'center':
        return content.center(width)
    else:
        return content.ljust(width)


def format_tables(text):
    """格式化文本中所有 pipe table，返回格式化后的完整文本。"""
    tables = find_tables(text)
    if not tables:
        return text

    lines = text.split('\n')
    result_lines = list(lines)

    # 从后往前替换，避免位置偏移
    for start, end, rows in reversed(tables):
        formatted = _format_single_table(rows)
        result_lines[start:end] = formatted

    return '\n'.join(result_lines)


def _format_single_table(rows):
    """格式化单个表格的 rows。"""
    parsed = [_parse_row(r) for r in rows]
    if not parsed:
        return rows

    # 找出分隔行
    sep_idx = None
    for i, cells in enumerate(parsed):
        if _is_separator_row(cells):
            sep_idx = i
            break

    if sep_idx is None:
        return rows  # 没有分隔行，不是有效表格

    # 确定列数
    ncols = max(len(cells) for cells in parsed)
    # 补齐列数
    for cells in parsed:
        while len(cells) < ncols:
            cells.append('')

    # 计算每列最大宽度
    col_widths = [0] * ncols
    for cells in parsed:
        for i, cell in enumerate(cells):
            col_widths[i] = max(col_widths[i], len(cell))

    # 获取对齐方式
    aligns = _get_col_alignments(parsed[sep_idx])
    while len(aligns) < ncols:
        aligns.append(None)

    # 重新生成分隔行
    sep_parts = []
    for i in range(ncols):
        w = max(col_widths[i], 3)
        a = aligns[i] if i < len(aligns) else None
        if a == 'center':
            sep_parts.append(':' + '-' * (w - 2) + ':')
        elif a == 'right':
            sep_parts.append('-' * (w - 1) + ':')
        elif a == 'left':
            sep_parts.append(':' + '-' * (w - 1))
        else:
            sep_parts.append('-' * w)
    parsed[sep_idx] = sep_parts

    # 格式化所有行
    result = []
    for cells in parsed:
        parts = []
        for i, cell in enumerate(cells):
            w = max(col_widths[i], 3)
            a = aligns[i] if i < len(aligns) else None
            parts.append(_format_cell(cell, w, a))
        result.append('| ' + ' | '.join(parts) + ' |')

    return result


def extract_csv(text):
    """提取所有表格为 CSV。返回字符串。"""
    tables = find_tables(text)
    if not tables:
        return ''

    output = []
    for idx, (start, end, rows) in enumerate(tables):
        if idx > 0:
            output.append('')  # 表格间空行
        parsed = [_parse_row(r) for r in rows if not _is_separator_row(_parse_row(r))]
        for cells in parsed:
            output.append(','.join(f'"{c.replace(chr(34), chr(34)*2)}"' for c in cells))

    return '\n'.join(output)


def extract_json(text):
    """提取所有表格为 JSON。返回字符串。"""
    tables = find_tables(text)
    result = []

    for start, end, rows in tables:
        parsed = [_parse_row(r) for r in rows]
        # 找分隔行确定表头和数据
        sep_idx = None
        for i, cells in enumerate(parsed):
            if _is_separator_row(cells):
                sep_idx = i
                break

        if sep_idx is None or sep_idx == 0:
            continue

        headers = parsed[0]
        data_rows = parsed[sep_idx + 1:]

        table_data = []
        for cells in data_rows:
            if len(cells) != len(headers):
                continue
            row_dict = {}
            for i, h in enumerate(headers):
                val = cells[i] if i < len(cells) else ''
                # 尝试转数字
                try:
                    if '.' in val:
                        row_dict[h] = float(val)
                    else:
                        row_dict[h] = int(val)
                except (ValueError, TypeError):
                    row_dict[h] = val
            table_data.append(row_dict)

        result.append({
            'table_index': len(result),
            'headers': headers,
            'rows': table_data
        })

    return json.dumps(result, indent=2, ensure_ascii=False)


def check_tables(text):
    """检查表格结构问题。返回 [(severity, msg, line_num), ...]。"""
    issues = []
    lines = text.split('\n')
    tables = find_tables(text)

    for start, end, rows in tables:
        parsed = [_parse_row(r) for r in rows]

        # 找分隔行
        sep_idx = None
        for i, cells in enumerate(parsed):
            if _is_separator_row(cells):
                sep_idx = i
                break

        if sep_idx is None:
            issues.append(('warning', f'第 {start+1} 行：表格缺少分隔行 (|---|)', start + 1))
            continue

        # 检查列数一致性
        col_counts = [len(cells) for cells in parsed]
        if len(set(col_counts)) > 1:
            max_cols = max(col_counts)
            for i, cnt in enumerate(col_counts):
                if cnt != max_cols:
                    issues.append(('error', f'第 {start+1+i} 行：列数 {cnt}，期望 {max_cols}', start + 1 + i))

        # 检查表头是否为空
        if sep_idx > 0:
            header = parsed[0]
            for i, cell in enumerate(header):
                if not cell.strip():
                    issues.append(('warning', f'第 {start+1} 行：表头第 {i+1} 列为空', start + 1))

        # 检查表头行数
        if sep_idx > 1:
            issues.append(('info', f'第 {start+1} 行：表头区域包含 {sep_idx} 行（通常为 1 行）', start + 1))

    return issues


def main():
    parser = argparse.ArgumentParser(
        description='md-table · Markdown 表格格式化与提取工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python3 md_table.py format README.md          # 格式化表格输出到终端
  python3 md_table.py format README.md --inplace # 原地改写文件
  python3 md_table.py csv README.md > tables.csv
  python3 md_table.py json README.md
  python3 md_table.py check README.md
''')
    parser.add_argument('action', choices=['format', 'csv', 'json', 'check'],
                        help='操作：format 格式化 | csv 导出 CSV | json 导出 JSON | check 检查')
    parser.add_argument('file', help='Markdown 文件路径')
    parser.add_argument('--inplace', '-i', action='store_true',
                        help='format 时原地改写文件（默认输出到终端）')

    args = parser.parse_args()

    if not os.path.isfile(args.file):
        print(f'错误：文件不存在 {args.file}', file=sys.stderr)
        sys.exit(1)

    with open(args.file, 'r', encoding='utf-8') as f:
        text = f.read()

    if args.action == 'format':
        result = format_tables(text)
        if args.inplace:
            with open(args.file, 'w', encoding='utf-8') as f:
                f.write(result)
            tables = find_tables(text)
            print(f'已格式化 {len(tables)} 个表格 → {args.file}')
        else:
            print(result, end='')

    elif args.action == 'csv':
        result = extract_csv(text)
        print(result, end='')

    elif args.action == 'json':
        result = extract_json(text)
        print(result)

    elif args.action == 'check':
        issues = check_tables(text)
        if not issues:
            print('✓ 未发现表格结构问题')
        else:
            for severity, msg, line in issues:
                icon = {'error': '✗', 'warning': '⚠', 'info': 'ℹ'}.get(severity, '?')
                print(f'{icon} [{severity}] 第 {line} 行：{msg}')
            error_count = sum(1 for s, _, _ in issues if s == 'error')
            warning_count = sum(1 for s, _, _ in issues if s == 'warning')
            if error_count:
                print(f'\n✗ {error_count} 个错误，{warning_count} 个警告')
            elif warning_count:
                print(f'\n⚠ {warning_count} 个警告')


if __name__ == '__main__':
    main()
