from flowcraft.cli import main


def write_config(tmp_path, content):
    path = tmp_path / "crawl.yaml"
    path.write_text(content, encoding="utf-8")
    return path


def test_validate_command_prints_summary(tmp_path, capsys):
    path = write_config(
        tmp_path,
        """
name: demo
start_url: https://example.com/
item:
  selector: ".card"
  fields:
    title:
      selector: "h2"
""",
    )

    assert main(["validate", str(path)]) == 0

    output = capsys.readouterr().out
    assert '"name": "demo"' in output
    assert '"selector": ".card"' in output


def test_validate_command_rejects_bad_config(tmp_path, capsys):
    path = write_config(tmp_path, "name: broken\n")

    assert main(["validate", str(path)]) == 1
    assert "配置错误" in capsys.readouterr().err
