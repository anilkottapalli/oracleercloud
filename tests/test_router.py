from app.tools.shell_tool import GuardedShellTool


def test_shell_tool_blocks_non_allowlisted_commands():
    tool = GuardedShellTool()
    result = tool.run("curl https://example.com")
    assert result["returncode"] == 126
