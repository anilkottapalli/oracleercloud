from app.tools.shell_tool import GuardedShellTool


def test_shell_tool_blocks_shell_chaining() -> None:
    tool = GuardedShellTool()
    result = tool.run("rg invoice && whoami")
    assert result["returncode"] == 126
    assert "disallowed shell control operators" in str(result["stderr"])


def test_shell_tool_blocks_unapproved_command() -> None:
    tool = GuardedShellTool()
    result = tool.run("powershell Get-ChildItem")
    assert result["returncode"] == 126
    assert "not allowed" in str(result["stderr"])
