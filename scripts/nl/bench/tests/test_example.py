from bench import example, record


def test_the_example_of_the_readme_runs(tmp_path):
    verdict = example.main(tmp_path)
    assert verdict["tier"] == "C"  # no edge was planted, and 9 is missing
    assert 9 in verdict["missing"]
    written = (tmp_path / "local-example" / "example" / "summary.json").exists()
    assert written is not record.layer_missing()
