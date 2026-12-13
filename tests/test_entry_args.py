import pytest

import client


@pytest.mark.parametrize("args", [["web", "abc"], ["web", "5000", "1"], ["cli", "5000"], ["nope"], ["--lang", "xx"]])
def test_bad_client_args_print_usage(args, capsys, monkeypatch):
    monkeypatch.setattr(client, "import_module", lambda _: pytest.fail("should not start"))
    client.main(args)
    assert capsys.readouterr().out.startswith("usage:")
