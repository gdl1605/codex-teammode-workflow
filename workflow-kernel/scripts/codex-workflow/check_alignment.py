#!/usr/bin/env python3
"""Check Grill-me answer records, plan alignment, and red/green acceptance checks.

Subcommands:
  answers  Native question calls and user answers in real Codex / Claude Code session logs.
           Without --plan: same semantics as the former check_grillme.py (latest turn).
           With --plan: every quoted source in the plan must appear verbatim in human-written text.
  plan     Structure of the plan's ```json alignment``` block (decisions, acceptance, terms).
  verify   Run each automated acceptance check on the baseline commit and the current worktree.
  review   Record starting edits, enumerate review targets, reconcile original evaluator replies.
"""

import argparse
import ast
import difflib
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path


QUESTION_TOOLS = {"request_user_input_async", "request_user_input", "AskUserQuestion"}
CODEX_INJECTED_PREFIXES = ("<user_instructions>", "<environment_context>", "# AGENTS.md instructions for ")
CODEX_CARD_REPLY = re.compile(r"<send_user_message_question_reply>\s*(.*?)\s*</send_user_message_question_reply>", re.S)
SYSTEM_TAG = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
BLOCK = re.compile(r"```json[ \t]+alignment[ \t]*\n(.*?)\n```", re.S)


def tool_name(name):
    return (name or "").split(".")[-1].split("__")[-1]


# ---------------------------------------------------------------- session logs


def load_records(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def log_format(records):
    if any(r.get("type") in {"event_msg", "response_item"} for r in records):
        return "codex"
    if any(r.get("type") in {"user", "assistant"} and isinstance(r.get("message"), dict) for r in records):
        return "claude-code"
    raise ValueError("无法识别会话日志格式（既不是 Codex 也不是 Claude Code JSONL）")


def codex_text(payload):
    return "\n".join(
        part.get("text", "") for part in payload.get("content", []) if isinstance(part, dict)
    )


def codex_events(records, plan_mode=False):
    """Normalize a Codex log into (line, kind, data) events and turn boundaries.

    Plan mode drops known injected contexts and extracts native-card answer values,
    associated with their question call. Other calls keep the former message semantics.
    """
    events, turns = [], []
    for line, record in enumerate(records, 1):
        payload = record.get("payload", {})
        if record.get("type") == "event_msg" and payload.get("type") == "task_started":
            turns.append((line, payload.get("turn_id")))
            continue
        if record.get("type") != "response_item":
            continue
        kind = payload.get("type")
        if kind in {"function_call", "custom_tool_call"}:
            name = tool_name(payload.get("name"))
            if name in QUESTION_TOOLS:
                events.append((line, "question", {"tool": name, "call_id": payload.get("call_id")}))
            elif name == "sleep":
                events.append((line, "wait", {}))
        elif kind == "message" and payload.get("role") == "user":
            text = codex_text(payload)
            if plan_mode and text.lstrip().startswith(CODEX_INJECTED_PREFIXES):
                continue
            reply = CODEX_CARD_REPLY.fullmatch(text.strip()) if plan_mode else None
            if reply:
                for response in json.loads(reply.group(1)):
                    _, call_id, _ = json.loads(response["questionItemId"])
                    events.append((line, "card_answer", {"call_id": call_id, "values": [response["answer"]]}))
            else:
                events.append((line, "human", {"text": text}))
        elif kind == "function_call_output":
            events.append((line, "tool_output", {"call_id": payload.get("call_id"), "text": payload.get("output", "")}))
    return events, turns


def claude_human_text(record):
    if record.get("type") != "user" or record.get("isMeta") or record.get("isCompactSummary") or record.get("isSidechain"):
        return None
    message = record.get("message") or {}
    if message.get("role") != "user":
        return None
    content = message.get("content")
    if isinstance(content, str):
        text = content
    elif isinstance(content, list) and content and all(
        isinstance(p, dict) and p.get("type") == "text" for p in content
    ):
        text = "\n".join(p.get("text", "") for p in content)
    else:
        return None
    text = SYSTEM_TAG.sub("", text).strip()
    if not text or text.startswith(("<command-", "<local-command", "<task-notification", "<agent-message")):
        return None
    return text


def claude_events(records):
    """Normalize a Claude Code log; a turn starts at each human-written message."""
    events, turns = [], []
    for line, record in enumerate(records, 1):
        message = record.get("message") or {}
        content = message.get("content")
        if record.get("type") == "assistant" and isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "tool_use" and tool_name(part.get("name")) in QUESTION_TOOLS:
                    events.append((line, "question", {"tool": "AskUserQuestion", "call_id": part.get("id")}))
        human = claude_human_text(record)
        if human is not None:
            turns.append((line, record.get("uuid")))
            events.append((line, "human", {"text": human}))
            continue
        result = record.get("toolUseResult")
        if record.get("type") == "user" and not record.get("isSidechain") and isinstance(result, dict) and isinstance(result.get("answers"), dict):
            call_id = next(
                (p.get("tool_use_id") for p in content or [] if isinstance(p, dict) and p.get("type") == "tool_result"),
                None,
            )
            values = [str(v) for v in result["answers"].values()]
            for note in (result.get("annotations") or {}).values():
                if isinstance(note, dict) and note.get("notes"):
                    values.append(str(note["notes"]))
            events.append((line, "card_answer", {"call_id": call_id, "values": values}))
    return events, turns


def normalize(records, plan_mode=False):
    fmt = log_format(records)
    events, turns = codex_events(records, plan_mode) if fmt == "codex" else claude_events(records)
    return fmt, events, turns


def answer_texts(events, call_id=None):
    """Human-written answer text: human messages and native card answer values only.

    With call_id, synchronous card answers count only for that call (as check_grillme did).
    """
    texts = []
    question_calls = {d["call_id"]: d["tool"] for _, k, d in events if k == "question"}
    for line, kind, data in events:
        if kind == "human":
            texts.append((line, data["text"]))
        elif kind == "card_answer" and call_id in (None, data["call_id"]):
            texts.extend((line, value) for value in data["values"])
        elif (kind == "tool_output" and question_calls.get(data["call_id"]) == "request_user_input"
              and call_id in (None, data["call_id"])):
            texts.append((line, data["text"]))
    return texts


def rounds(events, quotes):
    calls = [(line, data) for line, kind, data in events if kind == "question"]
    result = []
    for position, (line, call) in enumerate(calls):
        end = calls[position + 1][0] if position + 1 < len(calls) else float("inf")
        following = [(i, text) for i, text in answer_texts(events, call["call_id"]) if line < i < end]
        if quotes is None:
            matched = following
        else:
            matched = [(i, text) for i, text in following if any(q.strip() and q in text for q in quotes)]
        waits = [i for i, kind, _ in events if kind == "wait" and line < i < end]
        result.append({"question_line": line, "answer_lines": [i for i, _ in matched], "wait_lines": waits})
    return result


def check_answers(records, turn_id=None, explanation="", answers=()):
    """Former check_grillme semantics: latest (or given) turn, cited answers after each card."""
    fmt, events, turns = normalize(records)
    matches = [t for t in turns if turn_id is None or t[1] == turn_id]
    if not matches:
        raise ValueError("当前日志中缺少指定回合的起点记录")
    start, selected = matches[-1]
    end = next((line for line, _ in turns if line > start), float("inf"))
    scoped = [e for e in events if start <= e[0] < end]
    calls = [e for e in scoped if e[1] == "question"]
    result = {"log_format": fmt, "turn_id": selected, "native_question_calls": len(calls)}
    if not calls:
        if explanation.strip():
            return 0, dict(result, status="ready_by_explanation", explanation=explanation.strip())
        return 1, dict(result, status="explanation_required", next_action="说明本轮沿用的决定及出处，或执行原生 Grill-me")
    evidence = rounds(scoped, list(answers))
    for item in evidence:
        if not item["answer_lines"]:
            return 2, dict(result, status="waiting_for_answer_evidence", rounds=evidence, next_action="保持当前回合实际 wait；收到实际答案后引用原文运行校验")
    return 0, dict(result, status="ready_for_review", rounds=evidence)


def approval_fields(alignment):
    """v1 records one list answer plus manual approvals. v2 records one per check or manual."""
    per_ac = alignment.get("version") == 2
    if not per_ac:
        yield "acceptance_confirmed", "answer", alignment.get("acceptance_confirmed")
    methods = ("check", "manual") if per_ac else ("manual",)
    for ac in alignment.get("acceptance", []):
        for method in methods:
            spec = ac.get(method)
            if isinstance(spec, dict) and spec:
                yield ac.get("id"), f"{method}.approved", spec.get("approved")


def plan_quotes(alignment):
    quotes = []
    for group in ("terms", "decisions"):
        for item in alignment.get(group, []):
            source = item.get("source") or {}
            for key in ("answer", "delegation"):
                if source.get(key):
                    quotes.append((item.get("id"), key, source[key]))
    for owner, field, approved in approval_fields(alignment):
        if approved:
            quotes.append((owner, field, approved["answer"]))
    return quotes


def contract_sources(alignment):
    for group in ("terms", "decisions"):
        for item in alignment.get(group, []):
            contract = (item.get("source") or {}).get("contract")
            if contract:
                yield item.get("id"), contract


def check_plan_answers(logs, alignment, repo, explanation=""):
    """Plan mode: across all listed logs, every quoted source must be human-written text."""
    all_answers, all_rounds, formats, calls = [], [], [], 0
    problems = structure_problems(alignment, require_approvals=alignment.get("version") == 2)
    if problems:
        return 4, {"status": "plan_invalid", "problems": problems}
    for path in logs:
        fmt, events, _ = normalize(load_records(path), plan_mode=True)
        formats.append(fmt)
        calls += sum(1 for e in events if e[1] == "question")
        all_answers.extend(text for _, text in answer_texts(events))
        all_rounds.extend(dict(r, log=str(path)) for r in rounds(events, None))
    result = {"log_formats": formats, "native_question_calls": calls, "rounds": all_rounds}
    pending = [r for r in all_rounds if not r["answer_lines"]]
    if pending:
        return 2, dict(result, status="waiting_for_answer_evidence", next_action="保持当前回合实际 wait；收到实际答案后再运行")
    missing = [
        {"id": item_id, "field": field, "quote": quote}
        for item_id, field, quote in plan_quotes(alignment)
        if not any(quote in text for text in all_answers)
    ]
    for item_id, contract in contract_sources(alignment):
        path, _, anchor = contract.partition("#")
        target = repo / path
        if not target.is_file() or (anchor and anchor not in target.read_text(encoding="utf-8")):
            missing.append({"id": item_id, "field": "contract", "quote": contract})
    if missing:
        return 3, dict(result, status="quote_not_found", missing=missing, next_action="出处须逐字取自用户本人写的消息或卡片回答值；问题文本、agent 文字和工具输出都不算")
    if not calls:
        if explanation.strip():
            return 0, dict(result, status="ready_by_explanation", explanation=explanation.strip())
        return 1, dict(result, status="explanation_required", next_action="说明本轮沿用的决定及出处，或执行原生 Grill-me")
    return 0, dict(result, status="ready_for_review")


# ---------------------------------------------------------------- plan structure


def load_alignment(plan_path):
    blocks = BLOCK.findall(Path(plan_path).read_text(encoding="utf-8"))
    if len(blocks) != 1:
        raise ValueError(f"计划中须有且仅有一个 ```json alignment``` 代码块，实际 {len(blocks)} 个")
    data = json.loads(blocks[0])
    alignment = data.get("alignment", data)
    if not isinstance(alignment, dict):
        raise ValueError("alignment 块须是 JSON 对象")
    return alignment


def git(repo, *args, check=True):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=check)


SOURCE_KINDS = ("answer", "contract", "delegation")


def source_problem(owner, source):
    if not isinstance(source, dict):
        return f"{owner} 的 source 须是对象，且恰好含 answer / contract / delegation 之一"
    kinds = [k for k in SOURCE_KINDS if k in source]
    if len(kinds) != 1 or set(source) - set(SOURCE_KINDS):
        return f"{owner} 的 source 须恰好含 answer / contract / delegation 之一，实际字段 {sorted(source)}"
    value = source[kinds[0]]
    if not isinstance(value, str) or not value.strip():
        return f"{owner} 的 source.{kinds[0]} 须是非空字符串"
    return None


def inside_repo(rel):
    path = Path(rel)
    return isinstance(rel, str) and rel and not path.is_absolute() and ".." not in path.parts


def structure_problems(alignment, *, require_approvals=True):
    """Type and source checks shared by answers --plan, plan and verify."""
    problems = []
    for group in ("terms", "decisions", "acceptance"):
        items = alignment.get(group, [])
        if not isinstance(items, list) or not all(isinstance(x, dict) for x in items):
            problems.append(f"{group} 须是对象数组")
    if problems:
        return problems
    for term in alignment.get("terms", []):
        scenarios = term.get("scenarios", [])
        if not isinstance(scenarios, list) or not all(isinstance(x, dict) for x in scenarios):
            problems.append(f"{term.get('id')} 的 scenarios 须是对象数组")
    for item in alignment.get("terms", []) + alignment.get("decisions", []):
        problem = source_problem(item.get("id"), item.get("source"))
        if problem:
            problems.append(problem)
    for owner, field, approved in approval_fields(alignment):
        if approved is None and not require_approvals:
            continue
        if not (isinstance(approved, dict) and isinstance(approved.get("answer"), str) and approved["answer"].strip()):
            path = field if field == "answer" else f"{field}.answer"
            problems.append(f"{owner} 的 {path} 须是非空字符串")
    for ac in alignment.get("acceptance", []):
        ac_id = ac.get("id")
        covers = ac.get("covers", [])
        if not isinstance(covers, list) or not all(isinstance(x, str) for x in covers):
            problems.append(f"{ac_id} 的 covers 须是字符串数组")
        for key in ("check", "manual"):
            if key in ac and not isinstance(ac[key], dict):
                problems.append(f"{ac_id} 的 {key} 须是对象")
        check = ac.get("check") if isinstance(ac.get("check"), dict) else {}
        if "run" in check and not (isinstance(check["run"], str) and check["run"].strip()):
            problems.append(f"{ac_id} 的 check.run 须是非空字符串")
        overlay = check.get("overlay", [])
        if not isinstance(overlay, list) or not all(inside_repo(x) for x in overlay):
            problems.append(f"{ac_id} 的 check.overlay 须是仓库内相对路径的数组")
        expect = check.get("base_expect", {})
        if not isinstance(expect, dict) or ("output_contains" in expect and not (isinstance(expect["output_contains"], str) and expect["output_contains"])):
            problems.append(f"{ac_id} 的 check.base_expect.output_contains 须是非空字符串")
    return problems


def plan_problems(alignment, repo):
    problems = structure_problems(alignment)
    if problems:
        return problems
    terms = alignment.get("terms", [])
    decisions = alignment.get("decisions", [])
    acceptance = alignment.get("acceptance", [])
    ids = [x.get("id") for x in terms + decisions + acceptance]
    duplicated = sorted({i for i in ids if ids.count(i) > 1 or not i}, key=str)
    if duplicated:
        problems.append(f"ID 缺失或重复：{duplicated}")
    if not decisions:
        problems.append("缺少 decisions")
    if not acceptance:
        problems.append("缺少 acceptance")
    baseline = alignment.get("baseline")
    if not baseline or git(repo, "cat-file", "-e", f"{baseline}^{{commit}}", check=False).returncode:
        problems.append(f"baseline 不是仓库中存在的 commit：{baseline!r}")
    for term in terms:
        verdicts = {s.get("verdict") for s in term.get("scenarios", [])}
        if not {"算", "不算"} <= verdicts:
            problems.append(f"{term.get('id')} 须至少一个「算」和一个「不算」的场景")
    decision_ids = {d.get("id") for d in decisions}
    covered = set()
    for ac in acceptance:
        ac_id = ac.get("id")
        covers = ac.get("covers") or []
        if not covers:
            problems.append(f"{ac_id} 缺少 covers")
        for target in covers:
            if target not in decision_ids:
                problems.append(f"{ac_id} 覆盖了不存在的决策 {target}")
        covered.update(covers)
        if ac.get("kind") not in {"change", "preserve"}:
            problems.append(f"{ac_id} 的 kind 须为 change 或 preserve")
        check, manual = ac.get("check"), ac.get("manual")
        if bool(check) == bool(manual):
            problems.append(f"{ac_id} 须有 check 或 manual，二者只能选一")
        if check:
            if not check.get("run"):
                problems.append(f"{ac_id} 的 check 缺少 run 命令")
            if ac.get("kind") == "change" and not (check.get("base_expect") or {}).get("output_contains"):
                problems.append(f"{ac_id} 是 change 类，须声明 base_expect.output_contains（基线上预期的失败特征）")
        if manual:
            for key in ("reason", "method"):
                if not manual.get(key):
                    problems.append(f"{ac_id} 的 manual 缺少 {key}")
    for decision_id in sorted(decision_ids - covered, key=str):
        problems.append(f"{decision_id} 没有被任何验收条件覆盖")
    return problems


def check_plan(alignment, repo):
    problems = plan_problems(alignment, repo)
    summary = {
        "terms": len(alignment.get("terms", [])),
        "decisions": len(alignment.get("decisions", [])),
        "acceptance": len(alignment.get("acceptance", [])),
        "manual": [ac.get("id") for ac in alignment.get("acceptance", []) if ac.get("manual")],
    }
    if problems:
        return 4, dict(summary, status="plan_invalid", problems=problems)
    return 0, dict(summary, status="plan_ready")


# ---------------------------------------------------------------- red / green


def worktree_state(repo):
    """Tracked diff, full porcelain status, and untracked file contents (ignored files excluded)."""
    digest = hashlib.sha256()
    digest.update(git(repo, "diff", "HEAD", "--binary").stdout.encode())
    status = git(repo, "status", "--porcelain", "--untracked-files=all").stdout
    digest.update(status.encode())
    for rel in sorted(git(repo, "ls-files", "--others", "--exclude-standard", "-z").stdout.split("\0")):
        if rel:
            digest.update(rel.encode())
            try:
                digest.update((repo / rel).read_bytes())
            except OSError:
                digest.update(b"<unreadable>")
    return {"status": status.splitlines(), "fingerprint": digest.hexdigest()}


def run_shell(command, cwd):
    done = subprocess.run(command, shell=True, cwd=str(cwd), capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def excerpt(output):
    return output if len(output) <= 1500 else "…" + output[-1500:]


def verify(alignment, repo):
    problems = plan_problems(alignment, repo)
    if problems:
        return 4, {"status": "plan_invalid", "problems": problems}
    automated = [ac for ac in alignment["acceptance"] if ac.get("check")]
    state_before = worktree_state(repo)
    results = []
    workdir = Path(tempfile.mkdtemp(prefix="alignment-baseline-"))
    baseline_dir = workdir / "tree"
    try:
        git(repo, "worktree", "add", "--detach", str(baseline_dir), alignment["baseline"])
        setup = alignment.get("baseline_setup")
        setup_result = None
        if setup:
            code, output = run_shell(setup, baseline_dir)
            setup_result = {"command": setup, "exit": code, "output": excerpt(output)}
        for ac in automated:
            for rel in ac["check"].get("overlay", []):
                source, target = repo / rel, baseline_dir / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
        for ac in automated:
            check = ac["check"]
            base_code, base_out = run_shell(check["run"], baseline_dir)
            head_code, head_out = run_shell(check["run"], repo)
            if ac["kind"] == "change":
                expected = check["base_expect"]["output_contains"]
                base_ok = base_code != 0 and expected in base_out
            else:
                base_ok = base_code == 0
            head_ok = head_code == 0
            results.append({
                "id": ac["id"], "kind": ac["kind"], "covers": ac.get("covers"), "command": check["run"],
                "baseline": {"exit": base_code, "as_expected": base_ok, "output": excerpt(base_out)},
                "worktree": {"exit": head_code, "as_expected": head_ok, "output": excerpt(head_out)},
                "passed": base_ok and head_ok,
            })
    finally:
        git(repo, "worktree", "remove", "--force", str(baseline_dir), check=False)
        shutil.rmtree(workdir, ignore_errors=True)
    state_after = worktree_state(repo)
    report = {
        "baseline": alignment["baseline"],
        "baseline_setup": setup_result,
        "results": results,
        "manual_not_machine_verified": [
            {"id": ac["id"], "covers": ac.get("covers"), "method": ac["manual"].get("method")}
            for ac in alignment["acceptance"] if ac.get("manual")
        ],
        "worktree_changed_by_checks": state_before["fingerprint"] != state_after["fingerprint"],
        "worktree_before": state_before,
        "worktree_after": state_after,
    }
    failed = [r["id"] for r in results if not r["passed"]]
    if failed:
        return 5, dict(report, status="verify_failed", failed=failed)
    return 0, dict(report, status="verified")


# ---------------------------------------------------------------- review inputs


def changed_paths(repo, base):
    names = git(repo, "diff", "--no-renames", "--name-only", "-z", base, "--").stdout
    names += git(repo, "ls-files", "--others", "--exclude-standard", "-z").stdout
    return {p for p in names.split("\0") if p and not p.endswith("/")}


def review_source(repo, path, base=None):
    """None denotes absence. Retain evidence of non-text changes without decoding it."""
    if base:
        obj = subprocess.run(["git", "-C", str(repo), "cat-file", "blob", f"{base}:{path}"],
                             capture_output=True)
        if obj.returncode:
            if not git(repo, "ls-tree", "-z", base, "--", path).stdout:
                return None
            return {"limit": "Git object unavailable"}
        raw = obj.stdout
    else:
        target = repo / path
        try:
            if target.is_symlink():
                return {"limit": "symlink", "target": os.readlink(target)}
            if not target.exists():
                return None
            if not target.is_file():
                return {"limit": "non-regular file"}
            raw = target.read_bytes()
        except OSError as exc:
            return {"limit": str(exc)}
    try:
        if b"\0" not in raw:
            return raw.decode("utf-8")
    except UnicodeDecodeError:
        pass
    return {"limit": "binary or non-UTF8", "bytes": len(raw),
            "object": hashlib.sha256(raw).hexdigest()}


def review_start(repo, plan, baseline):
    """Capture pre-existing edits in a private file outside the checkout."""
    return {"baseline": baseline, "plan_text": plan.read_text(encoding="utf-8"),
            "files": {p: review_source(repo, p) for p in sorted(changed_paths(repo, baseline))}}


def split_conditions(source):
    """Find individual operands, even in nested predicates and boolean returns."""
    tree = ast.parse(source)
    found = {}
    lines = source.split("\n")

    def segment(first, last):
        # Python AST columns are UTF-8 byte offsets.
        chunk = "\n".join(lines[first.lineno - 1:last.end_lineno]).encode()
        end = len(chunk) - len(lines[last.end_lineno - 1].encode()) + last.end_col_offset
        return chunk[first.col_offset:end].decode()

    def add(first, last, parent):
        key = (first.lineno, first.col_offset, last.end_lineno, last.end_col_offset)
        found.setdefault(key, dict(line=first.lineno, column=first.col_offset, end=last.end_lineno,
                                   text=segment(first, last), context=segment(parent, parent),
                                   span=[parent.lineno, parent.end_lineno]))

    def visit(node, parent):
        if isinstance(node, ast.BoolOp):
            for child in node.values:
                visit(child, parent)
        elif isinstance(node, ast.Compare):
            for left, right in zip([node.left] + node.comparators, node.comparators):
                add(left, right, parent)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not) and isinstance(
                node.operand, (ast.Compare, ast.BoolOp)):
            visit(node.operand, parent)
        else:
            add(node, node, parent)

    for node in ast.walk(tree):
        if isinstance(node, (ast.If, ast.While, ast.IfExp, ast.Assert)):
            visit(node.test, node.test)
        elif isinstance(node, ast.comprehension):
            for test in node.ifs:
                visit(test, test)
        elif getattr(node, "guard", None) is not None:
            visit(node.guard, node.guard)
        elif isinstance(node, (ast.BoolOp, ast.Compare)) or (
                isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not)):
            visit(node, node)
    return [found[k] for k in sorted(found)]


def diff_items(path, old, new, counters, *, python=False):
    """Emit both sides of replacements. An expression's parent can cross a hunk."""
    texts = [v.splitlines(keepends=True) if isinstance(v, str) else [] for v in (old, new)]
    changes = difflib.SequenceMatcher(None, *texts, autojunk=False).get_opcodes()
    for i, (side, content) in enumerate((("old", old), ("new", new))):
        if content is None:
            continue
        predicates, limit = [], {}
        if isinstance(content, dict):
            limit = content
        elif python:
            try:
                predicates = split_conditions(content)
            except (SyntaxError, ValueError, RecursionError) as exc:
                limit = {"limit": f"{type(exc).__name__}: {exc}"}
        ranges = [op[1 + i * 2:3 + i * 2] for op in changes if op[0] != "equal"]
        ranges = [(a, b) for a, b in ranges if a < b]
        if not ranges and (limit or content == ""):
            ranges = [(0, len(texts[i]))]
        emitted = set()
        for lo, hi in ranges:
            hunk = "H" + str(next(counters["H"]))
            yield dict(id=hunk, path=path, side=side, kind="fragment", line=lo + 1,
                       end=max(hi, lo + 1), text="".join(texts[i][lo:hi]), **limit)
            for j, condition in enumerate(predicates):
                start, end = condition["span"]
                if j not in emitted and start <= hi and end > lo:
                    emitted.add(j)
                    yield dict(id="C" + str(next(counters["C"])), path=path, side=side,
                               kind="condition", parent=hunk, **condition)


def plan_fragments(text):
    """A paragraph, list item, table row or complete fenced example is a source unit."""
    lines = text.splitlines(keepends=True)
    offset = 0
    for match in BLOCK.finditer(text):
        before = text[:match.start()].count("\n")
        after = before + match[0].count("\n") + 1
        lines[before:after] = ["\n"] * (after - before)
    while offset < len(lines):
        start = offset
        line = lines[start].strip()
        offset += 1
        if not line:
            continue
        if line.startswith(("```", "~~~")):
            while offset < len(lines):
                offset += 1
                if lines[offset - 1].strip().startswith(line[:3]):
                    break
        elif not re.match(r"^(?:#|\||[-*+] |\d+[.)] )", line):
            while (offset < len(lines) and lines[offset].strip()
                   and not re.match(r"^\s*(?:#|\||[-*+] |\d+[.)] |```|~~~)", lines[offset])):
                offset += 1
        yield dict(id=f"P{start+1}", kind="prose", side="new", line=start+1, end=offset,
                   text="".join(lines[start:offset]).strip())


def review_inventory(repo, plan, phase, kind="initial", start=None, issues=(), role="both"):
    data = load_alignment(plan)
    text = plan.read_text(encoding="utf-8")
    if kind == "recheck" and not (start and issues):
        raise ValueError("复审请提供修复前的 --start 和对应 --issue")
    if kind not in ("initial", "recheck") or phase not in ("plan", "implementation"):
        raise ValueError("请核对审查阶段和类型")
    if kind == "initial" and role != "both":
        raise ValueError("首次审查由两个角色各自回报")
    snapshot = json.loads(start.read_text(encoding="utf-8")) if start else {}
    if start and snapshot["baseline"] != data["baseline"]:
        raise ValueError("起始记录和待审计划的基线不同，请核对实际审查范围")
    locations = {}
    block = BLOCK.search(text)
    for obj in data["decisions"] + data["acceptance"]:
        ident = obj["id"]
        pos = re.search(r'"id"\s*:\s*' + re.escape(json.dumps(ident, ensure_ascii=False)), block[1])
        locations[ident] = {"line": text.count("\n", 0, block.start(1) + (pos.start() if pos else 0)) + 1,
                            "record": obj}
    counters = {letter: itertools.count(1) for letter in "HC"}
    items = []
    general = list(locations) if kind == "initial" else list(issues)
    if phase == "plan":
        if kind == "initial":
            items = list(plan_fragments(text))
        else:
            items = list(diff_items(str(plan), snapshot["plan_text"], text, counters))
    else:
        prior = snapshot.get("files", {})
        for path in sorted(changed_paths(repo, data["baseline"]) | set(prior)):
            if not inside_repo(path) or not (repo / path).parent.resolve().is_relative_to(repo):
                raise ValueError(f"审查路径超出仓库: {path}")
            old = prior[path] if path in prior else review_source(repo, path, data["baseline"])
            new = review_source(repo, path)
            if old != new:
                items.extend(diff_items(path, old, new, counters, python=path.endswith(".py")))
    # Keep cited decisions and checks in full. Identical descriptions can hide changed
    # commands, sources or approval text. Preserve the rest of the plan as context.
    context = {k: v for k, v in data.items() if k not in ("decisions", "acceptance")}
    if phase == "implementation":
        context["prose"] = BLOCK.sub("", text)
    return dict(review_id=uuid.uuid4().hex, phase=phase, kind=kind, role=role, baseline=data["baseline"],
                context=context,
                plan=str(plan.resolve()), start=str(start.resolve()) if start else None,
                issues=list(issues), general=general, locations=locations, items=items)


# ---------------------------------------------------------------- review evidence

REVIEW_BLOCK = re.compile(r"```json[ \t]+review[ \t]*\n(.*?)\n```", re.S)


CODEX_REVIEW_MODELS = {"general": "gpt-6.1-sol", "specialist": "gpt-6.2-sol"}


def codex_model_report(role, started, records):
    """Report policy, explicit spawn argument and host observation independently."""
    expected = CODEX_REVIEW_MODELS[role]
    requested = None
    actual = started.get("model")
    call_id = started.get("id")
    for record in records:
        p = record.get("payload", {})
        if (call_id and record.get("type") == "response_item" and p.get("type") == "function_call"
                and p.get("call_id") == call_id and tool_name(p.get("name")) == "spawn_agent"):
            try:
                args = json.loads(p.get("arguments", ""))
            except (TypeError, ValueError):
                break
            if isinstance(args, dict):
                requested = args.get("model")
            break
    if any(value and value != expected for value in (requested, actual)):
        status = "mismatch"
    elif requested and actual:
        status = "match"
    else:
        status = "unknown"
    return dict(role=role, expected=expected, requested=requested, actual=actual, status=status)


def original_replies(parent, records, child):
    """Read final responses from the child, never excerpts in the main conversation."""
    logs = load_records(child)
    if log_format(records) == "codex":
        root = next(r["payload"] for r in records if r.get("type") == "session_meta")
        meta = next(r["payload"] for r in logs if r.get("type") == "session_meta")
        spawn = meta["source"]["subagent"]["thread_spawn"]
        agent = meta["id"]
        if spawn["parent_thread_id"] != root["id"] or agent == root["id"]:
            raise ValueError("子线程归属与本次主会话有差异")
        events = {}
        for record in records:
            p = record.get("payload", {})
            event = p.get("item") or {}
            if (record.get("type") == "event_msg" and p.get("type") == "item_completed"
                    and p.get("thread_id") == root["id"] and event.get("type") == "SubAgentActivity"
                    and event.get("agent_thread_id") == agent and event.get("agent_path") == spawn["agent_path"]):
                events[event.get("kind")] = event
        if not {"started", "completed"} <= events.keys():
            raise ValueError("主会话缺少对应派发或完成记录")
        replies = [codex_text(p) for r in logs if r.get("type") == "response_item"
                   for p in [r["payload"]] if p.get("type") == "message" and p.get("role") == "assistant"
                   and p.get("phase") == "final_answer" and p.get("status", "completed") == "completed"]
        return agent, replies, events["started"]

    # Claude Code stores a child transcript under <session>/subagents/agent-<id>.jsonl.
    agent = child.stem.removeprefix("agent-")
    expected = parent.with_suffix("") / "subagents" / f"agent-{agent}.jsonl"
    if child.resolve() != expected.resolve() or not any(r.get("sessionId") == parent.stem for r in records):
        raise ValueError("请提供同一 Claude Code 会话下的子代理原始记录")
    replies = []
    for r in logs:
        if (r.get("agentId") != agent or r.get("sessionId") != parent.stem or not r.get("isSidechain")
                or r.get("type") != "assistant"):
            continue
        message = r.get("message") or {}
        for part in message.get("content", []):
            if part.get("type") == "tool_use" and part.get("name") == "SubagentHandback":
                replies.append(part["input"]["message"])
            elif part.get("type") == "text" and message.get("stop_reason") == "end_turn":
                replies.append(part["text"])
    return agent, replies, None


def review_coverage(repo, plan, inventory, parent, general, specialist):
    """Report evidence gaps separately from business findings and open factual questions."""
    listed = json.loads(inventory.read_text(encoding="utf-8"))
    current = review_inventory(repo, plan, listed["phase"], listed["kind"],
                               Path(listed["start"]) if listed["start"] else None, listed["issues"], listed["role"])
    before = {p["id"]: p for p in listed["items"]}
    # Ordinals can shift when a different file changes. Compare original locations,
    # keeping IDs from the dispatched list for follow-up and newly added paths apart.
    def positions(items):
        return {json.dumps({k: v for k, v in p.items() if k not in ("id", "parent")},
                           sort_keys=True): p for p in items}

    old, new = positions(listed["items"]), positions(current["items"])
    changed = [p["id"] for key, p in old.items() if key not in new]
    changed.extend(dict(path=p.get("path", listed["plan"]), line=p["line"], side=p["side"])
                   for key, p in new.items() if key not in old)
    for key in ("baseline", "plan", "general", "context"):
        if current[key] != listed[key]:
            changed.append(key)
    for key in sorted(current["locations"].keys() | listed["locations"].keys()):
        if current["locations"].get(key) != listed["locations"].get(key):
            changed.append(key)
    targets = {"general": set(listed["general"]), "specialist": set(before)}
    if listed["kind"] == "recheck":
        targets["specialist"].update(listed["issues"])
        if listed["role"] != "both":
            targets = {listed["role"]: targets[listed["role"]]}
        if listed["role"] == "general":
            targets["general"].update(before)
    receipts, problems, entries = {}, [], {}
    starts = {}
    try:
        records = load_records(parent)
    except (OSError, ValueError) as exc:
        records = []
        problems.append(str(exc))
    for role, children in (("general", general), ("specialist", specialist)):
        if role not in targets:
            continue
        for child in children:
            try:
                agent, replies, started = original_replies(parent, records, child)
                if agent in receipts and receipts[agent] != role:
                    raise ValueError("两种角色需各自的原始回报")
                reports = []
                for reply in replies:
                    for block in REVIEW_BLOCK.findall(reply):
                        try:
                            reports.append(json.loads(block))
                        except json.JSONDecodeError:
                            continue  # A later final message may correct this reply.
                matches = [r for r in reports if isinstance(r, dict) and r.get("role") == role and all(
                    r.get(k) == listed[k] for k in ("review_id", "phase", "kind"))]
                if not matches:
                    raise ValueError("请核对派发、角色、阶段和待审版本")
                receipts[agent] = role
                if started is not None:
                    starts[agent] = started
                for report in matches:
                    for row in report.get("rows") or []:
                        if not isinstance(row, dict):
                            continue
                        ids = row.get("ids")
                        if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
                            problems.append(f"{role}: 缺少清单位置")
                            continue
                        state = row.get("state", "covered")
                        fields = ["basis", "effect"]
                        if state == "limited":
                            fields.append("next")
                        elif state == "covered" and role == "specialist":
                            fields.extend(("condition", "contrast"))
                            if row.get("level") not in ("observed", "static"):
                                continue
                            if sum(before.get(i, {}).get("kind") == "condition" for i in ids) > 1:
                                continue
                        elif state not in ("covered", "excluded"):
                            continue
                        if not all(isinstance(row.get(k), str) and row[k].strip() for k in fields):
                            continue
                        for key in ids:
                            if key in targets[role]:
                                entries[role, key] = state
                            else:
                                problems.append(f"{role}: 清单外编号 {key}，请关联实际改动位置")
            except (ValueError, OSError, KeyError, TypeError, AttributeError, StopIteration) as exc:
                problems.append(f"{role} {child.name}: {exc or '缺少派发来源'}")
        if role not in receipts.values():
            problems.append(f"{role}: 待补原始回报")
    missing = {role: sorted(k for k in keys if (role, k) not in entries) for role, keys in targets.items()}
    needs_review = problems or any(missing.values()) or changed
    result = dict(status="review_incomplete" if needs_review else "review_covered",
                  review_id=listed["review_id"], sources=receipts, issues=problems, changed=changed, missing=missing,
                  covered=[k for (_, k), v in entries.items() if v == "covered"],
                  limited=[k for (_, k), v in entries.items() if v == "limited"],
                  excluded=[k for (_, k), v in entries.items() if v == "excluded"])
    if starts:
        result["models"] = {agent: codex_model_report(receipts[agent], event, records)
                            for agent, event in starts.items()}
    return result


def review_cli(sub):
    review = sub.add_parser("review", help="核对独立审查的原件、回报来源与覆盖范围")
    choices = review.add_subparsers(dest="action", required=True)
    for action in ("start", "inventory", "coverage"):
        parser = choices.add_parser(action)
        parser.add_argument("--repo", type=Path, default=Path.cwd())
        parser.add_argument("--plan", type=Path, required=True)
        if action == "inventory":
            parser.add_argument("--phase", choices=("plan", "implementation"), required=True)
            parser.add_argument("--kind", choices=("initial", "recheck"), default="initial")
            parser.add_argument("--role", choices=("general", "specialist", "both"), default="both")
            parser.add_argument("--issue", action="append", default=[])
            parser.add_argument("--start", type=Path)
        if action == "coverage":
            parser.add_argument("--inventory", type=Path, required=True)
            parser.add_argument("--session", type=Path, required=True)
            for role in ("general", "specialist"):
                parser.add_argument("--" + role, type=Path, action="append", default=[])


def run_review(args):
    repo = repo_root(args.repo)
    if args.action == "start":
        return 0, review_start(repo, args.plan, load_alignment(args.plan)["baseline"])
    if args.action == "inventory":
        return 0, review_inventory(repo, args.plan, args.phase, args.kind, args.start, args.issue, args.role)
    report = review_coverage(repo, args.plan, args.inventory, args.session, args.general, args.specialist)
    return (0 if report["status"] == "review_covered" else 1), report


# ---------------------------------------------------------------- CLI


def repo_root(path):
    found = git(path, "rev-parse", "--show-toplevel", check=False)
    if found.returncode:
        raise ValueError(f"{path} 不在 git 仓库中")
    return Path(found.stdout.strip())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    review_cli(sub)
    answers = sub.add_parser("answers", help="校验原生提问调用与真实回答记录")
    answers.add_argument("--session", type=Path, action="append", default=[], help="本聊天真实 Codex / Claude Code JSONL 日志，可重复")
    answers.add_argument("--turn-id", help="不带 --plan 时指定回合；默认最新回合")
    answers.add_argument("--answer", action="append", default=[], help="不带 --plan 时引用的实际用户回答原文片段，可重复")
    answers.add_argument("--explanation", default="", help="卡片记录缺项时向用户交代的具体理由及决定出处")
    answers.add_argument("--plan", type=Path, help="普通工作流：校验计划中所有出处引用")
    answers.add_argument("--repo", type=Path, default=Path.cwd())
    for name, text in (("plan", "校验计划 alignment 块的结构"), ("verify", "在基线与当前工作树上执行验收检查")):
        command = sub.add_parser(name, help=text)
        command.add_argument("--plan", type=Path, required=True)
        command.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        if args.command == "review":
            code, result = run_review(args)
        elif args.command == "answers":
            if args.plan is None:
                if len(args.session) != 1:
                    raise ValueError("本次调用需要一份真实会话日志来源，或具体解释")
                code, result = check_answers(load_records(args.session[0]), args.turn_id, args.explanation, args.answer)
            else:
                repo = repo_root(args.repo)
                alignment = load_alignment(args.plan)
                logs = list(args.session) or [Path(s["log"]) for s in alignment.get("sessions", []) if s.get("log")]
                if not logs:
                    raise ValueError("计划 sessions 与 --session 均未提供会话日志")
                code, result = check_plan_answers(logs, alignment, repo, args.explanation)
        elif args.command == "plan":
            code, result = check_plan(load_alignment(args.plan), repo_root(args.repo))
        else:
            code, result = verify(load_alignment(args.plan), repo_root(args.repo))
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError, AttributeError, TypeError, KeyError) as error:
        detail = error.stderr.strip() if isinstance(error, subprocess.CalledProcessError) else str(error)
        result = {"status": "explanation_required" if args.command == "answers" else "error", "evidence_issue": detail}
        code = 1
        if args.command == "answers" and args.plan is None and args.explanation.strip():
            code = 0
            result.update(status="ready_by_explanation", explanation=args.explanation.strip())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
