# md-table · Markdown 表格格式化与提取工具

> **Format, export, and validate pipe tables in your Markdown files — zero dependencies, one command.**

<p align="center"><a href="#readme--md-table">中文版</a> · <a href="#english-version">English Version</a></p>

<a id="readme--md-table"></a>
用 Python 把 Markdown 文件里的 pipe table 对齐、导出、检查，一行命令的事。

## 为什么需要它


你写了一个 Markdown 表格，手动加 `|` 对齐，编辑几次后列就歪了。用电子表格导出又太重。
`md-table` 可以直接读你的 Markdown 文件，把表格对齐、导出为 CSV 或 JSON、或者检查结构有没有问题。

## 快速开始

```bash
# 格式化表格（输出到终端）
python3 md_table.py format README.md

# 原地改写文件
python3 md_table.py format README.md --inplace

# 导出为 CSV
python3 md_table.py csv README.md > tables.csv

# 导出为 JSON
python3 md_table.py json README.md

# 检查结构
python3 md_table.py check README.md
```

零依赖，只需要 Python 3.6+（标准库 argparse、csv、json、re）。

## 功能

| 命令 | 作用 | 输出 |
| --- | --- | --- |
| `format` | 对齐所有表格的列宽 | 终端或原地改写 |
| `csv` | 提取所有表格为 CSV | 标准输出 |
| `json` | 提取所有表格为 JSON（数字自动识别） | 标准输出 |
| `check` | 检查表格结构（列数不一、空表头等） | 检查报告 |

## 工作原理

`md-table` 从 Markdown 文本中找出所有以 `|` 开头和结尾的 pipe table，
解析每列的单元格内容，计算最大宽度后重新对齐。支持三种分隔符对齐：
- `|---|` — 默认左对齐
- `|:--|` — 显式左对齐
- `|--:|` — 右对齐
- `|:--:|` — 居中对齐

## 许可证

MIT


---

<a id="english-version"></a>

# md-table · Markdown Pipe Table Formatter & Extractor

**Format, export, and validate pipe tables in your Markdown files — zero dependencies, one command.**

Format columns, export as CSV or JSON, and check table structure. See the [Chinese version](#readme--md-table) above for full documentation.
