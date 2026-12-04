from flowcraft.config import FieldSpec, ItemSpec
from flowcraft.extract import extract_item, extract_value


class FakeElement:
    def __init__(self, text="", attrs=None, children=None):
        self.text = text
        self.attrs = attrs or {}
        self.children = children or {}

    def find_elements(self, by, value):
        return self.children.get(value, [])

    def get_attribute(self, name):
        return self.attrs.get(name)


def build_card():
    return FakeElement(
        children={
            "h2": [FakeElement(text="  Hello  ")],
            "a": [FakeElement(attrs={"href": "/detail/1"})],
            ".tag": [FakeElement(text="one"), FakeElement(text="two")],
        }
    )


def test_extract_text_and_attribute():
    element = build_card()
    spec = ItemSpec(
        selector=".card",
        fields={
            "title": FieldSpec(selector="h2"),
            "link": FieldSpec(selector="a", attr="href"),
            "tags": FieldSpec(selector=".tag", many=True),
        },
    )

    assert extract_item(element, spec) == {
        "title": "Hello",
        "link": "/detail/1",
        "tags": ["one", "two"],
    }


def test_missing_single_field_returns_none():
    element = FakeElement()
    spec = FieldSpec(selector=".missing")

    assert extract_value(element, spec) is None


def test_missing_many_field_returns_empty_list():
    element = FakeElement()
    spec = FieldSpec(selector=".missing", many=True)

    assert extract_value(element, spec) == []
