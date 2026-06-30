import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lastcmd.clipboard import command_from_config
from lastcmd.cli import build_parser, main
from lastcmd.formatting import format_records
from lastcmd.store import CommandRecord, RecordStore, read_lines_reverse
from lastcmd.xonsh_integration import (
    alias_main,
    enable_xonsh_output_capture,
    record_postcommand,
    xonsh_alias,
)


class FakePostCommand:
    def __init__(self):
        self.handlers = []

    def __call__(self, handler):
        self.handlers.append(handler)

    def discard(self, handler):
        if handler in self.handlers:
            self.handlers.remove(handler)


class FakeEvents:
    def __init__(self):
        self.on_postcommand = FakePostCommand()


class FakeXsh:
    def __init__(self):
        self.env = {"XONSH_CAPTURE_ALWAYS": False}
        self.aliases = {}


class LastcmdTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = RecordStore(Path(self.tmp.name))

    def test_store_reads_last_records_in_order(self):
        self.store.append(CommandRecord(command="echo one", output="one\n", rtn=0, cwd="/tmp"))
        self.store.append(CommandRecord(command="echo two", output="two\n", rtn=0, cwd="/tmp"))

        records = self.store.last(1)

        self.assertEqual([record.command for record in records], ["echo two"])
        self.assertEqual(records[0].output, "two\n")

    def test_reverse_reader_handles_chunk_boundaries(self):
        path = Path(self.tmp.name) / "lines.txt"
        path.write_text("alpha\nbravo\ncharlie\n", encoding="utf-8")

        self.assertEqual(
            list(read_lines_reverse(path, chunk_size=3)),
            ["charlie", "bravo", "alpha"],
        )

    def test_store_skips_lastcmd_commands(self):
        self.store.append(CommandRecord(command="lastcmd -n1", output="", rtn=0, cwd="/tmp"))

        self.assertEqual(self.store.last(1), [])

    def test_store_skips_lnc_commands(self):
        self.store.append(CommandRecord(command="lnc -n1", output="", rtn=0, cwd="/tmp"))

        self.assertEqual(self.store.last(1), [])

    def test_store_skips_xontrib_load_lastcmd(self):
        self.store.append(
            CommandRecord(command="xontrib load lastcmd\n", output="", rtn=0, cwd="/tmp")
        )

        self.assertEqual(self.store.last(1), [])

    def test_format_records_includes_exit_code_for_failures(self):
        rendered = format_records(
            [CommandRecord(command="false", output="", rtn=1, cwd="/tmp")]
        )

        self.assertEqual(rendered, "$ false\n[exit 1]\n")

    def test_cli_prints_latest_records(self):
        self.store.append(CommandRecord(command="echo hi", output="hi\n", rtn=0, cwd="/tmp"))
        stdout = io.StringIO()

        code = main(["-n1", "--print"], stdout=stdout, store=self.store)

        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue(), "$ echo hi\nhi\n")

    def test_cli_parser_uses_requested_program_name(self):
        self.assertEqual(build_parser("lnc").prog, "lnc")

    def test_xonsh_postcommand_records_command(self):
        record_postcommand(
            cmd="id",
            rtn=0,
            out="uid=501\n",
            ts=[1.0, 2.0],
            cwd="/Users/me",
            store=self.store,
        )

        records = self.store.last(1)
        self.assertEqual(records[0].command, "id")
        self.assertEqual(records[0].output, "uid=501\n")
        self.assertEqual(records[0].ts, [1.0, 2.0])

    def test_xonsh_alias_delegates_to_cli(self):
        self.store.append(CommandRecord(command="pwd", output="/tmp\n", rtn=0, cwd="/tmp"))
        stdout = io.StringIO()

        code = alias_main(["-n1", "--print"], stdout=stdout, store=self.store)

        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue(), "$ pwd\n/tmp\n")

    def test_xontrib_enables_output_capture_by_default(self):
        env = {"XONSH_CAPTURE_ALWAYS": False}

        with patch.dict(os.environ, {}, clear=True):
            changed, previous = enable_xonsh_output_capture(env)

        self.assertTrue(changed)
        self.assertFalse(previous)
        self.assertTrue(env["XONSH_CAPTURE_ALWAYS"])

    def test_xontrib_output_capture_can_be_disabled(self):
        env = {"XONSH_CAPTURE_ALWAYS": False}

        with patch.dict(os.environ, {"LASTCMD_CAPTURE_OUTPUT": "0"}):
            changed, previous = enable_xonsh_output_capture(env)

        self.assertFalse(changed)
        self.assertFalse(previous)
        self.assertFalse(env["XONSH_CAPTURE_ALWAYS"])

    def test_records_are_json_lines(self):
        self.store.append(CommandRecord(command="echo ok", output="ok\n", rtn=0, cwd="/tmp"))

        raw = self.store.path.read_text()
        decoded = json.loads(raw)

        self.assertEqual(decoded["command"], "echo ok")
        self.assertEqual(decoded["output"], "ok\n")

    def test_clipboard_command_uses_shell_splitting(self):
        with patch.dict(
            os.environ,
            {"LASTCMD_CLIPBOARD": '"/tmp/my copy tool" --clipboard'},
        ):
            self.assertEqual(
                command_from_config(),
                ["/tmp/my copy tool", "--clipboard"],
            )

    def test_pyproject_declares_xonsh_entrypoint(self):
        pyproject = Path("pyproject.toml").read_text()

        self.assertIn('lnc = "lastcmd.cli:console_main"', pyproject)
        self.assertIn('lastcmd = "lastcmd.xontrib"', pyproject)

    def test_xontrib_entrypoint_installs_and_uninstalls(self):
        from lastcmd import xontrib

        xsh = FakeXsh()
        events = FakeEvents()

        self.assertEqual(xontrib.install(xsh, events), {})
        self.assertIs(xsh.aliases["lastcmd"], xonsh_alias)
        self.assertIs(xsh.aliases["lnc"], xonsh_alias)
        self.assertIn(record_postcommand, events.on_postcommand.handlers)
        self.assertTrue(xsh.env["XONSH_CAPTURE_ALWAYS"])

        self.assertTrue(xontrib.uninstall(xsh, events))
        self.assertNotIn("lastcmd", xsh.aliases)
        self.assertNotIn("lnc", xsh.aliases)
        self.assertNotIn(record_postcommand, events.on_postcommand.handlers)
        self.assertFalse(xsh.env["XONSH_CAPTURE_ALWAYS"])

    def test_xontrib_install_is_idempotent(self):
        from lastcmd import xontrib

        xsh = FakeXsh()
        events = FakeEvents()

        xontrib.install(xsh, events)
        xontrib.install(xsh, events)

        self.assertEqual(events.on_postcommand.handlers, [record_postcommand])
        self.assertTrue(xontrib.uninstall(xsh, events))
        self.assertNotIn("lastcmd", xsh.aliases)
        self.assertNotIn("lnc", xsh.aliases)

    def test_top_level_package_forwards_xontrib_load_fallback(self):
        import lastcmd

        xsh = FakeXsh()
        events = FakeEvents()

        self.assertEqual(lastcmd._load_xontrib_(xsh=xsh, events=events), {})
        self.assertIs(xsh.aliases["lastcmd"], xonsh_alias)
        self.assertIs(xsh.aliases["lnc"], xonsh_alias)
        self.assertTrue(lastcmd._unload_xontrib_(xsh=xsh, events=events))
        self.assertNotIn("lastcmd", xsh.aliases)
        self.assertNotIn("lnc", xsh.aliases)


if __name__ == "__main__":
    unittest.main()
