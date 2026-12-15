import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path


PATH = Path(__file__).resolve().parents[1] / "workflow-kernel/scripts/codex-workflow/check_alignment.py"
SPEC = importlib.util.spec_from_file_location("check_alignment", PATH)
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


# ---------------------------------------------------------------- Codex fixtures


def item(kind, **payload):
    return {"type": kind, "payload": payload}


START = item("event_msg", type="task_started", turn_id="current")
QUESTION = item("response_item", type="function_call", name="functions.request_user_input_async", call_id="q")


def codex_user(text):
    return item("response_item", type="message", role="user", content=[{"text": text}])


def codex_card_reply(answer, question="卡片题目专属文字", call_id="q"):
    return codex_card_batch([(question, answer)], call_id)


def codex_card_batch(items, call_id="q"):
    reply = [{"questionItemId": json.dumps(["request_user_input_async", call_id, index]),
              "question": question, "answer": answer}
             for index, (question, answer) in enumerate(items)]
    return codex_user("<send_user_message_question_reply>\n" + json.dumps(reply, ensure_ascii=False)
                      + "\n</send_user_message_question_reply>\n")


class CodexAnswersTests(unittest.TestCase):
    """Former check_grillme cases: answers without --plan keeps the same semantics."""

    def test_claiming_a_card_in_text_still_requires_explanation(self):
        records = [START, item("response_item", type="message", role="assistant", content=[{"text": "Grill-me 卡片已发出 request_user_input_async"}])]
        code, result = CHECKER.check_answers(records)
        self.assertEqual(code, 1)
        self.assertEqual(result["native_question_calls"], 0)

    def test_missing_card_accepts_an_explicit_explanation_for_review(self):
        code, result = CHECKER.check_answers([START], explanation="用户本轮已明确要求完整正文进 AGENTS，直接沿用该决定。")
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "ready_by_explanation")

    def test_pending_question_keeps_waiting_even_with_an_explanation(self):
        code, result = CHECKER.check_answers([START, QUESTION], explanation="已发送。")
        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "waiting_for_answer_evidence")

    def test_status_request_is_not_automatically_an_answer(self):
        code, _ = CHECKER.check_answers([START, QUESTION, codex_user("第二轮卡片呢")])
        self.assertEqual(code, 2)

    def test_cited_real_answer_is_ready_for_semantic_review(self):
        records = [START, QUESTION, item("response_item", type="function_call", name="clock.sleep"), codex_user("验收到生成成功")]
        code, result = CHECKER.check_answers(records, answers=["验收到生成成功"])
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "ready_for_review")
        self.assertEqual(result["rounds"][0]["wait_lines"], [3])

    def test_next_round_requires_its_own_answer_evidence(self):
        records = [START, QUESTION, codex_user("验收到生成成功"), QUESTION]
        code, result = CHECKER.check_answers(records, answers=["验收到生成成功"])
        self.assertEqual(code, 2)
        self.assertEqual(len(result["rounds"]), 2)

    def test_sync_card_output_counts_only_for_its_own_call(self):
        sync = item("response_item", type="function_call", name="request_user_input", call_id="a")
        other = item("response_item", type="function_call_output", call_id="b", output="验收到生成成功")
        code, _ = CHECKER.check_answers([START, sync, other], answers=["验收到生成成功"])
        self.assertEqual(code, 2)

    def test_without_plan_keeps_former_user_message_semantics(self):
        records = [START, QUESTION, codex_user("<user_instructions>验收到生成成功</user_instructions>")]
        code, _ = CHECKER.check_answers(records, answers=["验收到生成成功"])
        self.assertEqual(code, 0)

    def test_plan_mode_drops_known_injected_prefixes(self):
        records = [START, codex_user("<environment_context>cwd</environment_context>"), codex_user("真实回答")]
        texts = [t for _, t in CHECKER.answer_texts(CHECKER.normalize(records, plan_mode=True)[1])]
        self.assertEqual(texts, ["真实回答"])


# ---------------------------------------------------------------- Claude Code fixtures


def human(text, uuid="h"):
    return {"type": "user", "uuid": uuid, "message": {"role": "user", "content": text}}


def ask(call_id="toolu_1", question="【范围】是否包含长期记忆？"):
    return {
        "type": "assistant",
        "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": call_id, "name": "AskUserQuestion", "input": {"questions": [{"question": question}]}},
        ]},
    }


def card_answer(answer, call_id="toolu_1", question="【范围】是否包含长期记忆？"):
    return {
        "type": "user",
        "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call_id, "content": f'Your questions have been answered: "{question}"="{answer}".'},
        ]},
        "toolUseResult": {"questions": [{"question": question}], "answers": {question: answer}, "annotations": {}},
    }


def compact_summary(text):
    return {"type": "user", "isCompactSummary": True, "message": {"role": "user", "content": text}}


class ClaudeCodeAnswersTests(unittest.TestCase):
    def test_card_answer_value_is_ready_for_review(self):
        records = [human("规划一下"), ask(), card_answer("只做对齐管线（推荐）")]
        code, result = CHECKER.check_answers(records, answers=["只做对齐管线"])
        self.assertEqual(code, 0, result)
        self.assertEqual(result["log_format"], "claude-code")

    def test_unanswered_card_waits(self):
        code, result = CHECKER.check_answers([human("规划一下"), ask()])
        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "waiting_for_answer_evidence")

    def test_turn_starts_at_latest_human_message(self):
        records = [human("规划一下", "a"), ask(), card_answer("只做对齐管线（推荐）"), human("开始实施", "b")]
        code, result = CHECKER.check_answers(records)
        self.assertEqual(code, 1)
        self.assertEqual(result["turn_id"], "b")

    def test_question_text_is_not_an_answer(self):
        texts = [t for _, t in CHECKER.answer_texts(CHECKER.normalize([ask(), card_answer("A")])[1])]
        self.assertEqual(texts, ["A"])

    def test_meta_compact_summary_and_sidechain_are_not_human_text(self):
        sidechain = dict(human("子 agent 的提示词"), isSidechain=True)
        records = [{"type": "user", "isMeta": True, "message": {"role": "user", "content": "子 agent 报告"}}, compact_summary("用户选择了 B"), sidechain]
        self.assertEqual(CHECKER.answer_texts(CHECKER.normalize(records)[1]), [])


# ---------------------------------------------------------------- plan fixtures


def run(cmd, cwd):
    subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, shell=isinstance(cmd, str))


class Repo:
    """Temp git repo: baseline keeps duplicates, the worktree dedups them."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)
        run(["git", "init", "-q"], self.path)
        run(["git", "config", "user.email", "t@example.com"], self.path)
        run(["git", "config", "user.name", "t"], self.path)
        (self.path / "lib.py").write_text("def dedup(xs):\n    return list(xs)\n")
        (self.path / ".gitignore").write_text("__pycache__/\n")
        run(["git", "add", "."], self.path)
        run(["git", "commit", "-qm", "base"], self.path)
        self.baseline = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.path, capture_output=True, text=True).stdout.strip()
        (self.path / "lib.py").write_text("def dedup(xs):\n    return list(dict.fromkeys(xs))\n")
        (self.path / "check_ac.py").write_text(
            "import sys\nfrom lib import dedup\n"
            "mode = sys.argv[1]\n"
            "if mode == 'retry':\n    got = len(dedup([1, 1, 1]))\n    assert got == 1, f'DUP {got}'\n"
            "else:\n    assert dedup([1, 2]) == [1, 2]\n"
        )

    def close(self):
        self.tmp.cleanup()


def alignment(baseline, **overrides):
    data = {
        "version": 1,
        "baseline": baseline,
        "terms": [{"id": "T1", "term": "重复导入", "definition": "同一任务重试的第二次写入",
                   "scenarios": [{"case": "重试 3 次", "verdict": "算"}, {"case": "同文件新任务", "verdict": "不算"}],
                   "source": {"answer": "只算重试"}}],
        "decisions": [{"id": "D1", "text": "重试只保留一份", "source": {"answer": "只算重试"}}],
        "acceptance_confirmed": {"answer": "清单没问题"},
        "acceptance": [
            {"id": "AC1", "covers": ["D1"], "kind": "change", "behavior": "重试 3 次只写一份",
             "check": {"run": "python3 check_ac.py retry", "overlay": ["check_ac.py"], "base_expect": {"output_contains": "DUP 3"}}},
            {"id": "AC2", "covers": ["D1"], "kind": "preserve", "behavior": "新任务仍能写入",
             "check": {"run": "python3 check_ac.py new", "overlay": ["check_ac.py"]}},
        ],
    }
    data.update(overrides)
    return data


def plan_file(directory, data):
    path = Path(directory) / "plan.md"
    path.write_text("# 计划\n\n```json alignment\n" + json.dumps({"alignment": data}, ensure_ascii=False) + "\n```\n", encoding="utf-8")
    return path


class PlanStructureTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()

    def tearDown(self):
        self.repo.close()

    def problems(self, **overrides):
        data = alignment(self.repo.baseline)
        data.update(overrides)
        return CHECKER.plan_problems(data, self.repo.path)

    def test_complete_plan_is_ready(self):
        self.assertEqual(self.problems(), [])

    def test_uncovered_decision_is_rejected(self):
        decisions = [{"id": "D1", "source": {"answer": "x"}}, {"id": "D2", "source": {"answer": "y"}}]
        self.assertTrue(any("D2 没有被任何验收条件覆盖" in p for p in self.problems(decisions=decisions)))

    def test_missing_acceptance_confirmation_is_rejected(self):
        self.assertTrue(any("acceptance_confirmed" in p for p in self.problems(acceptance_confirmed={})))

    def test_per_ac_needs_each_approval_even_with_a_legacy_list_quote(self):
        data = alignment(self.repo.baseline, version=2)
        data["acceptance"][0]["check"]["approved"] = {"answer": "AC1 按推荐"}
        for missing in (None, {"answer": " "}):
            with self.subTest(missing=missing):
                data["acceptance"][1]["check"]["approved"] = missing
                problems = CHECKER.plan_problems(data, self.repo.path)
                self.assertTrue(any("AC2" in p and "check.approved.answer" in p for p in problems), problems)

    def test_term_needs_both_verdicts(self):
        terms = [{"id": "T1", "scenarios": [{"case": "重试", "verdict": "算"}], "source": {"answer": "x"}}]
        self.assertTrue(any("T1" in p for p in self.problems(terms=terms)))

    def test_change_check_needs_failure_signature(self):
        acceptance = [{"id": "AC1", "covers": ["D1"], "kind": "change", "check": {"run": "true"}}]
        self.assertTrue(any("output_contains" in p for p in self.problems(acceptance=acceptance)))

    def test_manual_needs_user_approval(self):
        acceptance = [{"id": "AC1", "covers": ["D1"], "kind": "change", "manual": {"reason": "UI", "method": "看截图"}}]
        self.assertTrue(any("approved.answer" in p for p in self.problems(acceptance=acceptance)))

    def test_empty_or_unknown_source_is_rejected(self):
        for source in ({"answer": ""}, {"note": "agent 自己决定"}, {"answer": "x", "contract": "y"}, "只算重试"):
            decisions = [{"id": "D1", "source": source}]
            self.assertTrue(any("D1 的 source" in p for p in self.problems(decisions=decisions)), source)

    def test_wrong_types_report_problems_instead_of_crashing(self):
        acceptance = [{"id": "AC1", "covers": "D1", "kind": "change", "check": "pytest"}]
        problems = self.problems(acceptance=acceptance)
        self.assertTrue(any("covers" in p for p in problems))
        self.assertTrue(any("check 须是对象" in p for p in problems))

    def test_overlay_must_stay_inside_repo(self):
        data = alignment(self.repo.baseline)
        data["acceptance"][0]["check"]["overlay"] = ["../outside.py"]
        self.assertTrue(any("overlay" in p for p in CHECKER.plan_problems(data, self.repo.path)))

    def test_unknown_baseline_is_rejected(self):
        self.assertTrue(any("baseline" in p for p in self.problems(baseline="0" * 40)))

    def test_plan_requires_exactly_one_block(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "plan.md"
            path.write_text("没有 alignment 块", encoding="utf-8")
            with self.assertRaises(ValueError):
                CHECKER.load_alignment(path)


class PlanAnswersTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.log = self.repo.path / "session.jsonl"

    def tearDown(self):
        self.repo.close()

    def write_log(self, records):
        self.log.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records), encoding="utf-8")

    def check(self, data):
        return CHECKER.check_plan_answers([self.log], data, self.repo.path)

    def test_quotes_from_human_text_and_card_answers_pass(self):
        self.write_log([human("只算重试，别的不算"), ask(), card_answer("清单没问题")])
        code, result = self.check(alignment(self.repo.baseline))
        self.assertEqual(code, 0, result)
        self.assertEqual(result["status"], "ready_for_review")

    def test_quote_taken_from_question_text_fails(self):
        self.write_log([human("只算重试"), ask(question="清单没问题吗？"), card_answer("好")])
        code, result = self.check(alignment(self.repo.baseline))
        self.assertEqual(code, 3)
        self.assertEqual(result["missing"][0]["id"], "acceptance_confirmed")

    def test_quote_taken_from_compact_summary_fails(self):
        self.write_log([compact_summary("用户说清单没问题"), human("只算重试"), ask(), card_answer("好")])
        code, result = self.check(alignment(self.repo.baseline))
        self.assertEqual(code, 3)

    def test_empty_source_cannot_pass_answers(self):
        self.write_log([human("只算重试"), ask(), card_answer("清单没问题")])
        data = alignment(self.repo.baseline, decisions=[{"id": "D1", "source": {"answer": ""}}])
        code, result = self.check(data)
        self.assertEqual(code, 4)
        self.assertEqual(result["status"], "plan_invalid")

    def test_contract_source_needs_existing_anchor(self):
        self.write_log([human("只算重试"), ask(), card_answer("清单没问题")])
        data = alignment(self.repo.baseline, decisions=[{"id": "D1", "source": {"contract": "lib.py#def nothing"}}])
        code, result = self.check(data)
        self.assertEqual(code, 3)
        self.assertEqual(result["missing"][0]["field"], "contract")

    def test_pending_card_waits(self):
        self.write_log([human("只算重试"), ask()])
        code, _ = self.check(alignment(self.repo.baseline))
        self.assertEqual(code, 2)


class CodexPlanProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.log = self.repo.path / "session.jsonl"

    def tearDown(self):
        self.repo.close()

    def check(self, records, data):
        self.log.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records), encoding="utf-8")
        return CHECKER.check_plan_answers([self.log], data, self.repo.path)

    def test_per_ac_batch_keeps_a_typed_override_and_manual_approval(self):
        data = alignment(self.repo.baseline, version=2)
        del data["acceptance_confirmed"]
        first, second = data["acceptance"]
        first["check"]["approved"] = {"answer": "AC1 按推荐"}
        second["check"]["approved"] = {"answer": "同一文件另建任务仍允许写入"}
        data["acceptance"].append({
            "id": "AC3", "covers": ["D1"], "kind": "preserve", "behavior": "显示原来的导入提示",
            "manual": {"reason": "提示可读性", "method": "人工阅读", "approved": {"answer": "AC3 按推荐"}},
        })
        records = [START, codex_user("只算重试"), QUESTION, codex_card_batch([
            ("D1 → AC1 · 重试去重", "AC1 按推荐"),
            ("D1 → AC2 · 新任务", "同一文件另建任务仍允许写入"),
            ("D1 → AC3 · 导入提示", "AC3 按推荐"),
        ])]
        code, result = CHECKER.check_plan(data, self.repo.path)
        self.assertEqual(code, 0, f"PER_AC_CONFIRMATIONS_REJECTED {result}")
        self.assertEqual(self.check(records, data)[1]["status"], "ready_for_review")
        second["check"]["approved"]["answer"] = "AC2 按推荐"
        code, result = self.check(records, data)
        self.assertEqual(code, 3)
        self.assertEqual([m["id"] for m in result["missing"]], ["AC2"])

    def test_per_ac_can_cite_one_actual_default_for_remaining_cards(self):
        data = alignment(self.repo.baseline, version=2)
        del data["acceptance_confirmed"]
        for ac in data["acceptance"]:
            ac["check"]["approved"] = {"answer": "这组按推荐", "via": "default"}
        self.assertEqual(CHECKER.plan_problems(data, self.repo.path), [])
        pending = [START, codex_user("只算重试"), QUESTION]
        self.assertEqual(self.check(pending, data)[1]["status"], "waiting_for_answer_evidence")
        self.assertEqual(self.check(pending + [codex_user("这组按推荐")], data)[1]["status"], "ready_for_review")

    def test_codex_plan_rejects_card_question(self):
        records = [START, codex_user("只算重试"), QUESTION, codex_card_reply("清单没问题")]
        data = alignment(self.repo.baseline, decisions=[
            {"id": "D1", "text": "诊断题目引用", "source": {"answer": "卡片题目专属文字"}},
        ])
        code, result = self.check(records, data)
        self.assertEqual(code, 3, "CODEX_CARD_QUESTION_SOURCE_ACCEPTED")
        self.assertEqual(result["status"], "quote_not_found")
        self.assertEqual([m["id"] for m in result["missing"]], ["D1"])

    def test_codex_plan_rejects_agents_context(self):
        records = [START, codex_user("# AGENTS.md instructions for /tmp/project\n\n项目规则专属文字"),
                   codex_user("只算重试"), QUESTION, codex_card_reply("清单没问题")]
        data = alignment(self.repo.baseline, decisions=[
            {"id": "D1", "text": "诊断注入引用", "source": {"answer": "项目规则专属文字"}},
        ])
        code, result = self.check(records, data)
        self.assertEqual(code, 3, "CODEX_AGENTS_SOURCE_ACCEPTED")
        self.assertEqual(result["status"], "quote_not_found")
        self.assertEqual([m["id"] for m in result["missing"]], ["D1"])

    def test_codex_plan_accepts_selected_and_typed_answers(self):
        for answer in ("清单没问题", "清单没问题，补充：保留普通回答。\n继续执行。"):
            with self.subTest(answer=answer):
                records = [START, codex_user("只算重试"), QUESTION, codex_card_reply(answer)]
                code, result = self.check(records, alignment(self.repo.baseline))
                self.assertEqual(code, 0, result)
                self.assertEqual(result["rounds"][0]["answer_lines"], [4])

    def test_codex_plan_matches_reply_to_its_question(self):
        records = [START, codex_user("只算重试"), QUESTION,
                   codex_card_reply("清单没问题", call_id="other")]
        code, result = self.check(records, alignment(self.repo.baseline))
        self.assertEqual(code, 2, "CODEX_REPLY_MATCHED_ANOTHER_QUESTION")
        self.assertEqual(result["status"], "waiting_for_answer_evidence")


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()

    def tearDown(self):
        self.repo.close()

    def test_change_is_red_on_baseline_and_preserve_stays_green(self):
        code, result = CHECKER.verify(alignment(self.repo.baseline), self.repo.path)
        self.assertEqual(code, 0, json.dumps(result, ensure_ascii=False, indent=2))
        self.assertEqual([r["id"] for r in result["results"] if r["passed"]], ["AC1", "AC2"])
        self.assertFalse(result["worktree_changed_by_checks"])
        listed = subprocess.run(["git", "worktree", "list"], cwd=self.repo.path, capture_output=True, text=True).stdout
        self.assertEqual(len(listed.strip().splitlines()), 1)

    def test_check_that_edits_an_already_modified_file_is_reported(self):
        data = alignment(self.repo.baseline)
        data["acceptance"][1]["check"]["run"] = "python3 check_ac.py new && echo '# touched' >> lib.py"
        code, result = CHECKER.verify(data, self.repo.path)
        self.assertEqual(code, 0)
        self.assertTrue(result["worktree_changed_by_checks"])

    def test_red_with_unexpected_failure_content_is_not_accepted(self):
        data = alignment(self.repo.baseline)
        data["acceptance"][0]["check"]["base_expect"]["output_contains"] = "ModuleNotFoundError"
        code, result = CHECKER.verify(data, self.repo.path)
        self.assertEqual(code, 5)
        self.assertEqual(result["failed"], ["AC1"])

    def test_change_that_already_passes_on_baseline_fails(self):
        data = alignment(self.repo.baseline)
        data["acceptance"][0]["check"]["run"] = "python3 check_ac.py new"
        code, result = CHECKER.verify(data, self.repo.path)
        self.assertEqual(code, 5)

    def test_manual_items_are_listed_not_counted(self):
        data = alignment(self.repo.baseline)
        data["acceptance"].append({"id": "AC3", "covers": ["D1"], "kind": "change", "behavior": "文案",
                                   "manual": {"reason": "措辞", "method": "人工阅读", "approved": {"answer": "清单没问题"}}})
        code, result = CHECKER.verify(data, self.repo.path)
        self.assertEqual(code, 0)
        self.assertEqual(result["manual_not_machine_verified"][0]["id"], "AC3")


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.close)
        self.root = self.repo.path
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.artifacts = Path(tmp.name)
        self.plan = plan_file(self.artifacts, alignment(self.repo.baseline))
        self.parent = self.artifacts / "parent.jsonl"
        self.inventory = self.artifacts / "list.json"

    def review(self, action, *args, expected=0):
        stream, error = io.StringIO(), io.StringIO()
        try:
            with redirect_stdout(stream), redirect_stderr(error):
                status = CHECKER.main(["review", action, "--repo", str(self.root), "--plan", str(self.plan),
                                       *map(str, args)])
        except SystemExit:
            if "invalid choice: 'review'" not in error.getvalue():
                raise
            feature = "COVERAGE" if action == "coverage" else "INVENTORY"
            self.fail(f"REVIEW_{feature}_MISSING: {error.getvalue()}")
        self.assertEqual(status, expected, stream.getvalue()[:800])
        return json.loads(stream.getvalue())

    def test_review_inventory(self):
        self.plan.write_text("## Contract\nChoose visible previews only.\n\n" + self.plan.read_text())
        plan = self.review("inventory", "--phase", "plan")
        self.assertEqual(plan["general"], ["D1", "AC1", "AC2"])
        self.assertTrue(any("visible previews" in p["text"] for p in plan["items"]))
        self.assertEqual(set(plan["locations"]), set(plan["general"]))
        start = self.artifacts / "start.json"
        start.write_text(json.dumps(self.review("start")))
        lib = self.root / "lib.py"
        before = lib.read_text()
        lib.write_text(before + "def pick(label, w, h):\n    return label in HINTS and 0 < w == h\n")
        run(["git", "add", "lib.py"], self.root)
        lib.write_text(lib.read_text() + "def visible(xs):\n    return [x for x in xs if not x.hidden]\n")
        (self.root / "show.ts").write_text("if (visible) paint()")
        (self.root / "partial.py").write_text("if flag")
        (self.root / "asset").write_bytes(b"a\0b")
        inv = self.review("inventory", "--phase", "implementation", "--start", start)
        items = inv["items"]
        self.assertEqual({p["path"] for p in items}, {"lib.py", "show.ts", "partial.py", "asset"})
        self.assertFalse(any(p["side"] == "old" for p in items))
        self.assertTrue(any("SyntaxError" in p.get("limit", "") for p in items))
        checks = [p for p in items if p["kind"] == "condition"]
        self.assertEqual({p["text"] for p in checks}, {"label in HINTS", "0 < w", "w == h", "not x.hidden"})
        self.assertEqual(len({p["column"] for p in checks if p["line"] == 4}), 3)
        next_start = self.artifacts / "fix.json"
        next_start.write_text(json.dumps(self.review("start")))
        lib.write_text(lib.read_text().replace("label in HINTS and ", ""))
        fix = self.review("inventory", "--phase", "implementation", "--kind", "recheck",
                          "--start", next_start, "--issue", "reviewed filter")
        self.assertEqual({p["path"] for p in fix["items"]}, {"lib.py"})
        self.assertIn(("old", "label in HINTS"), [(p["side"], p["text"]) for p in fix["items"]])

    def test_review_inventory_deleted_and_renamed(self):
        (self.root / "lib.py").rename(self.root / "new.py")
        run(["git", "add", "-A"], self.root)
        run(["git", "commit", "-qm", "move"], self.root)
        data = self.review("inventory", "--phase", "implementation")
        self.assertIn(("lib.py", "old"), [(p["path"], p["side"]) for p in data["items"]])
        self.assertIn(("new.py", "new"), [(p["path"], p["side"]) for p in data["items"]])

    def test_review_inventory_nested_return_and_multiline_context(self):
        (self.root / "lib.py").write_text(
            "def eligible(x):\n    return (x.name == '节点' or\n            any(i.live for i in x.children))\n")
        items = self.review("inventory", "--phase", "implementation")["items"]
        tests = [r for r in items if r["path"] == "lib.py" and r["kind"] == "condition"]
        self.assertEqual([r["text"] for r in tests], ["x.name == '节点'", "any(i.live for i in x.children)"])
        self.assertIn(" or\n", tests[0]["context"])

    @staticmethod
    def write_records(path, records):
        path.write_text("".join(json.dumps(r) + "\n" for r in records))

    def reports(self, inv):
        tasks = []
        for role in ("general", "specialist"):
            for kind in ("started", "completed"):
                tasks.append(item("event_msg", type="item_completed", thread_id="root",
                                  item=dict(type="SubAgentActivity", agent_thread_id=role, kind=kind,
                                            agent_path="/root/" + role)))
        self.write_records(self.parent, [item("session_meta", id="root"), *tasks])
        self.inventory.write_text(json.dumps(inv))
        self.inv = inv

    def reply(self, role, rows, **overrides):
        path = self.artifacts / (role + ".jsonl")
        report = {k: self.inv[k] for k in ("review_id", "phase", "kind")}
        report.update(role=role, rows=rows)
        report.update(overrides)
        content = "```json review\n" + json.dumps(report) + "\n```"
        metadata = item("session_meta", id=role, source={"subagent": {"thread_spawn":
                        {"parent_thread_id": "root", "agent_path": "/root/" + role}}})
        self.write_records(path, [metadata, item("response_item", type="message", role="assistant",
                          phase="final_answer", content=[{"type": "output_text", "text": content}])])
        return path

    def coverage(self, general, specialist, *extra, expected=0):
        return self.review("coverage", "--session", self.parent, "--inventory", self.inventory,
                           "--general", general, "--specialist", specialist, *extra, expected=expected)

    def test_review_coverage(self):
        # Missing host records must surface as a source gap, independently of the inventory.
        pending = self.review("coverage", "--inventory", self.inventory, "--session", self.parent, expected=1)
        self.assertIn("evidence_issue", pending)
        start = self.artifacts / "start.json"
        start.write_text(json.dumps(self.review("start")))
        (self.root / "lib.py").write_text("def eligible(x):\n    return x.ready and x.name == 'sample'\n")
        inv = self.review("inventory", "--phase", "implementation", "--start", start)
        self.reports(inv)
        general = self.reply("general", [dict(ids=inv["general"], basis="user card", effect="ready item saved")])
        cases = [x for x in inv["items"] if x["kind"] == "condition"]
        ordinary = [x["id"] for x in inv["items"] if x["kind"] != "condition"]
        notes = [dict(ids=ordinary, state="excluded", basis="diff context", effect="see subconditions")]
        for x in cases:
            notes.append(dict(ids=[x["id"]], condition=x["text"], level="static", basis="contract only says ready",
                              effect="eligible item skipped", contrast="change name only"))
        special = self.reply("specialist", notes)
        self.assertEqual(self.coverage(general, special)["status"], "review_covered")
        self.assertEqual(len(cases), 2)
        self.reply("specialist", notes[:-1])
        gap = self.coverage(general, special, expected=1)
        self.assertEqual(gap["missing"]["specialist"], [cases[-1]["id"]])
        previous = special.read_text()
        self.reply("specialist", notes[-1:])
        special.write_text(previous + special.read_text().splitlines(keepends=True)[1])
        self.assertEqual(self.coverage(general, special)["status"], "review_covered")
        self.reply("specialist", notes)
        self.assertTrue(self.coverage(general, general, expected=1)["issues"])
        for rows in ([], [dict(ids=ordinary)], [dict(ids=ordinary, effect="ok")]):
            self.reply("specialist", rows)
            self.assertTrue(self.coverage(general, special, expected=1)["missing"]["specialist"])
        self.reply("specialist", notes, review_id="another")
        self.assertTrue(self.coverage(general, special, expected=1)["issues"])
        self.reply("specialist", notes, phase="plan")
        self.assertTrue(self.coverage(general, special, expected=1)["issues"])
        limited = dict(ids=notes[-1]["ids"], state="limited", basis="trace missing",
                       effect="runtime effect pending", next="inspect archive")
        self.reply("specialist", notes[:-1] + [limited])
        self.assertIn(cases[-1]["id"], self.coverage(general, special)["limited"])
        self.reply("specialist", notes)
        original = self.plan.read_text()
        self.plan.write_text(original.replace("check_ac.py new", "check_ac.py retry"))
        self.assertEqual(self.coverage(general, special, expected=1)["changed"], ["AC2"])
        self.plan.write_text(original.replace("只算重试", "限定其他任务"))
        self.assertIn("D1", self.coverage(general, special, expected=1)["changed"])
        self.plan.write_text(original)
        (self.root / "lib.py").write_text("def eligible(x):\n    return x.ready\n")
        self.assertTrue(self.coverage(general, special, expected=1)["changed"])

    def test_review_models_codex(self):
        inv = self.review("inventory", "--phase", "plan")
        self.reports(inv)
        general = self.reply("general", [dict(ids=inv["general"], basis="request", effect="matches")])
        specialist = self.reply("specialist", [dict(ids=[p["id"] for p in inv["items"]],
                                condition="same task", basis="user", effect="dedup", contrast="new task", level="static")])
        records = CHECKER.load_records(self.parent)
        models = {"general": "gpt-6.1-sol", "specialist": "gpt-6.2-sol"}
        starts, calls = {}, {}
        for record in list(records[1:]):
            event = record["payload"]["item"]
            if event["kind"] == "started":
                role = event["agent_thread_id"]
                starts[role] = event
                event.update(id="call-" + role, model=models[role])
                calls[role] = item("response_item", type="function_call", name="spawn_agent",
                                   call_id=event["id"], arguments=json.dumps({"model": models[role]}))
                records.insert(1, calls[role])

        def receipt():
            self.write_records(self.parent, records)
            result = self.coverage(general, specialist)
            self.assertEqual(result["status"], "review_covered")
            self.assertEqual(result["issues"], [])
            self.assertIn("models", result, "REVIEW_MODELS_MISSING")
            return result["models"]

        result = receipt()
        for role, model in models.items():
            self.assertEqual(result[role], dict(role=role, expected=model, requested=model,
                                                actual=model, status="match"))
        starts["specialist"]["model"] = models["general"]
        self.assertEqual(receipt()["specialist"]["status"], "mismatch")
        del starts["specialist"]["model"]
        self.assertEqual(receipt()["specialist"]["status"], "unknown")
        calls["general"]["payload"]["arguments"] = json.dumps({"model": models["specialist"]})
        self.assertEqual(receipt()["general"]["status"], "mismatch")
        calls["general"]["payload"]["arguments"] = "{}"
        row = receipt()["general"]
        self.assertEqual(row["actual"], models["general"])
        self.assertIsNone(row["requested"])
        self.assertEqual(row["status"], "unknown")
        self.reply("specialist", [])
        gap = self.coverage(general, specialist, expected=1)
        self.assertEqual(gap["status"], "review_incomplete")
        self.assertTrue(gap["missing"]["specialist"])

    def claude_reports(self):
        inv = self.review("inventory", "--phase", "plan")
        self.inventory.write_text(json.dumps(inv))
        children = self.parent.with_suffix("") / "subagents"
        children.mkdir(parents=True)
        self.write_records(self.parent, [dict(human("plan"), sessionId="parent")])
        paths = []
        for role in ("general", "specialist"):
            targets = inv["general"] if role == "general" else [p["id"] for p in inv["items"]]
            row = dict(ids=targets, basis="request", effect="saved", condition="task id",
                       level="static", contrast="same file, different task")
            report = dict(review_id=inv["review_id"], phase="plan", kind="initial", role=role, rows=[row])
            content = "```json review\n" + json.dumps(report) + "\n```"
            paths.append(children / f"agent-{role}.jsonl")
            self.write_records(paths[-1], [dict(type="assistant", agentId=role, sessionId="parent",
                                  isSidechain=True, message=dict(role="assistant", stop_reason="end_turn",
                                  content=[dict(type="text", text=content)]))])
        return paths

    def test_review_models_claude(self):
        result = self.coverage(*self.claude_reports())
        self.assertEqual(result["status"], "review_covered")
        self.assertNotIn("models", result)

    def test_review_coverage_claude_transcript(self):
        paths = self.claude_reports()
        self.assertEqual(self.coverage(*paths)["status"], "review_covered")
        original = self.plan.read_text()
        self.plan.write_text(original.replace("check_ac.py new", "check_ac.py retry"))
        self.assertEqual(self.coverage(*paths, expected=1)["changed"], ["AC2"])
        self.plan.write_text(original)
        paths[0].rename(self.artifacts / "wrong.jsonl")
        self.assertTrue(self.coverage(self.artifacts / "wrong.jsonl", paths[1], expected=1)["issues"])


class CliTests(unittest.TestCase):
    def test_plan_subcommand_reports_json(self):
        repo = Repo()
        try:
            path = plan_file(repo.path, alignment(repo.baseline))
            out = io.StringIO()
            with redirect_stdout(out):
                code = CHECKER.main(["plan", "--plan", str(path), "--repo", str(repo.path)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out.getvalue())["status"], "plan_ready")
        finally:
            repo.close()

    def test_answers_without_session_keeps_explanation_path(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = CHECKER.main(["answers", "--explanation", "工具受限，决定出自用户原话"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "ready_by_explanation")


if __name__ == "__main__":
    unittest.main()
