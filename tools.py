"""
tools.py - Session 1: the tool registry.

A tool is a normal Python function that the agent may ask us to run. The LLM cannot run
code; it can only write a request such as

    {"tool": "calculator", "args": {"expression": "50 * 3"}}

The registry (TOOLS) lists every tool with a description and its arguments, so we can
  1. tell the LLM which tools exist   -> describe_tools()
  2. check each request before running it -> validate_call()
  3. run it                           -> run_tool()

Tools here: search_docs (Session 3 as a tool), calculator and get_deadline. The shared
conversation loop lives in agent.py and calls the registry helpers defined here.
"""
import ast
import csv
import operator
from datetime import date, datetime

import answer
import config
import rag


# ---------------------------------------------------------------- tool 1: document search
def search_docs(query):
    """Search the documents (the index from Session 3) and return the best chunks, labelled."""
    hits = [hit for hit in rag.search(rag.get_store(), query) if hit["score"] >= config.MIN_SCORE]
    if not hits:
        return "No matching documents."
    return answer.format_sources(hits)


# ---------------------------------------------------------------- tool 2: calculator
OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def calculator(expression):
    """Work out an arithmetic expression such as '12 * (3 + 4)'.
    We never use eval(): it would let the LLM run any Python code it likes."""

    def evaluate(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("exponent too large")
            return OPERATORS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.operand))
        raise ValueError(f"'{ast.unparse(node)}' is not allowed; use numbers and + - * / ** ( )")

    result = evaluate(ast.parse(expression, mode="eval").body)
    return round(result, 6) if isinstance(result, float) else result


# ---------------------------------------------------------------- tool 3: deadline lookup
def load_deadlines():
    """Read data/deadlines.csv (config.DEADLINES_FILE): {name: row}, each row with 'date' and 'note'."""
    with open(config.DEADLINES_FILE, encoding="utf-8") as f:
        return {row["name"]: row for row in csv.DictReader(f)}


def find_deadline(name, deadlines):
    """The deadline called `name`, ignoring upper/lower case ("final exams begin" finds
    "Final exams begin"), or None if there is none."""
    for known in deadlines:
        if known.lower() == name.strip().lower():
            return known
    return None


def parse_date(text):
    """Read a date written as YYYY-MM-DD, e.g. 2026-11-26."""
    return datetime.strptime(text, "%Y-%m-%d").date()


def get_deadline(name):
    """Find a deadline by name and say how many days are left."""
    deadlines = load_deadlines()
    found = find_deadline(name, deadlines)
    if found is None:
        return f"No deadline called '{name}'."
    row = deadlines[found]
    try:
        day = parse_date(row["date"])
    except ValueError:
        return f"The date of '{found}' in deadlines.csv is not a valid YYYY-MM-DD date."
    days_left = (day - date.today()).days
    note = f" {row['note']}." if row.get("note") else ""
    return f"{row['name']}: {day:%A %d %B %Y} ({days_left} days from today).{note}"


# ---------------------------------------------------------------- tool 4: check available balance
def check_available_balance(ledger_balance, pending_amount=0.0, holds_amount=0.0, currency='SAR'):
    """Calculate available balance given ledger balance, pending transactions, and holds."""
    available = float(ledger_balance) - float(pending_amount) - float(holds_amount)
    return f"Available balance: {available:.2f} {currency} (Ledger: {ledger_balance}, Pending: {pending_amount}, Holds: {holds_amount})"


# ---------------------------------------------------------------- tool 5: banking checklist
def banking_checklist(scenario):
    """Provide a step-by-step checklist for common banking procedures."""
    scenarios = {
        "lost_card": "1. Freeze/block your card immediately via mobile app or call. 2. Report the lost card to customer service. 3. Request a replacement card.",
        "international_transfer": "1. Verify beneficiary IBAN and SWIFT/BIC code. 2. Check transfer fees and exchange rates. 3. Ensure sufficient available balance including fees. 4. Submit authorization code/OTP.",
        "dispute_transaction": "1. Identify the transaction details (date, amount, merchant). 2. Contact merchant if applicable. 3. File a dispute claim via the banking app or support.",
    }
    key = scenario.strip().lower().replace(" ", "_")
    for s_key in scenarios:
        if s_key in key or key in s_key:
            return scenarios[s_key]
    return f"No specific checklist found for '{scenario}'. Available scenarios: {', '.join(scenarios.keys())}"


# ---------------------------------------------------------------- the registry
TOOLS = {
    "search_docs": {
        "function": search_docs,
        "description": "Search the documents. Returns the most relevant passages, each labelled with its source.",
        "args": {"query": str},
    },
    "calculator": {
        "function": calculator,
        "description": "Work out an arithmetic expression, e.g. '12 * (3 + 4)'.",
        "args": {"expression": str},
    },
    "get_deadline": {
        "function": get_deadline,
        "description": "Look up the date of a named deadline or event, and how many days are left.",
        "args": {"name": str},
    },
    "check_available_balance": {
        "function": check_available_balance,
        "description": "Calculate available balance given ledger balance, pending transactions, and holds.",
        "args": {"ledger_balance": (int, float), "pending_amount": (int, float), "holds_amount": (int, float), "currency": str},
    },
    "banking_checklist": {
        "function": banking_checklist,
        "description": "Provide a step-by-step checklist for common banking procedures.",
        "args": {"scenario": str},
    },
}


def describe_registry(registry):
    """Describe any registry with the standard tool metadata shape."""
    lines = []
    for name, tool in registry.items():
        args = ", ".join(f"{arg}: {kind.__name__ if not isinstance(kind, tuple) else ' or '.join(k.__name__ for k in kind)}" for arg, kind in tool["args"].items())
        lines.append(f"- {name}({args}): {tool['description']}")
    return "\n".join(lines)


def describe_tools():
    """Describe the Q&A agent's tools for its system prompt."""
    return describe_registry(TOOLS)


def validate_call(call):
    """Check a tool call from the LLM before we run it.
    Returns None when it is fine, or an error message the LLM can read and fix."""
    if not isinstance(call, dict):
        return "Tool call must be a dictionary."
    if "tool" not in call:
        return "Tool call missing 'tool' key."
    tool_name = call["tool"]
    if tool_name not in TOOLS:
        return f"Unknown tool '{tool_name}'. Available tools: {list(TOOLS.keys())}"
    if "args" not in call:
        return f"Tool call missing 'args' key for tool '{tool_name}'."
    args = call["args"]
    if not isinstance(args, dict):
        return f"'args' for tool '{tool_name}' must be a dictionary."
    tool_spec = TOOLS[tool_name]
    expected_args = tool_spec["args"]
    for arg_name, expected_type in expected_args.items():
        if arg_name not in args:
            # Check if it has a default value in the function signature
            import inspect
            sig = inspect.signature(tool_spec["function"])
            param = sig.parameters.get(arg_name)
            if param is not None and param.default is inspect.Parameter.empty:
                return f"Missing required argument '{arg_name}' for tool '{tool_name}'."
            elif param is None:
                return f"Missing required argument '{arg_name}' for tool '{tool_name}'."
        else:
            val = args[arg_name]
            if not isinstance(val, expected_type):
                type_names = expected_type.__name__ if not isinstance(expected_type, tuple) else ", ".join(t.__name__ for t in expected_type)
                return f"Argument '{arg_name}' for tool '{tool_name}' must be of type {type_names}, got {type(val).__name__}."
    return None


def run_tool(call):
    """Run one (already validated) tool call. Errors inside the tool come back as text,
    so the agent can read them instead of crashing."""
    tool = TOOLS[call["tool"]]
    try:
        return str(tool["function"](**call["args"]))
    except Exception as e:
        return f"Error from {call['tool']}: {e}"
