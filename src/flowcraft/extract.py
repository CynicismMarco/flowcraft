"""Field extraction from Selenium elements."""

from typing import Any

from flowcraft.config import FieldSpec, ItemSpec
from flowcraft.selectors import resolve_by


def extract_value(element: Any, spec: FieldSpec) -> Any:
    nodes = element.find_elements(resolve_by(spec.by), spec.selector)
    if not nodes:
        return [] if spec.many else None

    values = []
    for node in nodes:
        value = node.text if spec.attr == "text" else node.get_attribute(spec.attr)
        values.append(value.strip() if isinstance(value, str) else value)

    return values if spec.many else values[0]


def extract_item(element: Any, spec: ItemSpec) -> dict[str, Any]:
    return {name: extract_value(element, field) for name, field in spec.fields.items()}
