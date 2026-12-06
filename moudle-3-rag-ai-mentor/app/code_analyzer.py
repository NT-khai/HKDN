"""Safe, static source-code analysis and execution-trace formatting."""

import ast
import json
from typing import Any


class CodeAnalyzer:
	@staticmethod
	def analyze_source_code(source_code: str) -> dict[str, Any]:
		"""Inspect Python syntax and risky operations without executing code."""
		try:
			tree = ast.parse(source_code)
		except SyntaxError as exc:
			return {
				"valid_syntax": False,
				"syntax_error_line": exc.lineno or 0,
				"syntax_error_msg": exc.msg,
				"functions_found": [],
				"variables_found": [],
				"risky_operations": [],
			}

		functions: list[str] = []
		names: set[str] = set()
		risky: list[dict[str, Any]] = []
		for node in ast.walk(tree):
			if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
				functions.append(node.name)
			elif isinstance(node, ast.Name):
				names.add(node.id)
			elif isinstance(node, ast.BinOp) and isinstance(
				node.op, (ast.Div, ast.FloorDiv, ast.Mod)
			):
				risky.append({
					"line": node.lineno,
					"kind": "division",
					"code": ast.get_source_segment(source_code, node) or "",
				})
			elif isinstance(node, ast.Subscript):
				risky.append({
					"line": node.lineno,
					"kind": "indexing",
					"code": ast.get_source_segment(source_code, node) or "",
				})

		return {
			"valid_syntax": True,
			"functions_found": functions,
			"variables_found": sorted(names),
			"risky_operations": risky,
		}

	@staticmethod
	def parse_execution_trace(trace_data: dict[str, Any]) -> str:
		if not trace_data:
			return "Không có dữ liệu Execution Trace."
		return "\n".join(
			f"- {step}: {json.dumps(state, ensure_ascii=False, sort_keys=True, default=str)}"
			for step, state in trace_data.items()
		)
