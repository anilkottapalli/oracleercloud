from pathlib import Path


def test_mcp_wrapper_files_exist():
    assert Path('app/mcp_server.py').exists()
    assert Path('azure.yaml').exists()
    assert Path('infra/containerapp.yaml').exists()
