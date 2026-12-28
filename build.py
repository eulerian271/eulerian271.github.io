from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src"
DOCS = ROOT / "docs"


@dataclass
class Node:
    rel_path: Path
    is_dir: bool
    children: list["Node"] = field(default_factory=list)


def build_tree(folder, root=None):
    root = root or folder
    node = Node(folder.relative_to(root), is_dir=True)
    for child in sorted(folder.iterdir()):
        if child.is_dir():
            node.children.append(build_tree(child, root))
        else:
            node.children.append(Node(child.relative_to(root), is_dir=False))
    return node


def show(node, depth=0):
    name = node.path.name or "."
    print("  " * depth + name + ("/" if node.is_dir else ""))
    for child in node.children:
        show(child, depth + 1)