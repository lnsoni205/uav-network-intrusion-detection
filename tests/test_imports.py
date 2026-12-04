def test_cli_module_imports():
    from src.cli import audit_csv
    assert callable(audit_csv)
