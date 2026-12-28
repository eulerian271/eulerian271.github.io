from dataclasses import dataclass, field
from pathlib import Path
import pathspec

ROOT = Path(__file__).parent
SRC = ROOT / "src"
DOCS = ROOT / "docs"

INDEX_FILES = ["index.html", "index.md"]
def has_index(
    path: Path,
) -> bool :
    return any(
        (path / index).exists()
        for index in INDEX_FILES
    )

GITIGNORE = ROOT / ".gitignore"
IGNORE = pathspec.GitIgnoreSpec.from_lines(
    GITIGNORE.read_text().splitlines() if GITIGNORE.exists() else []
)
def is_ignored(
    path: Path,
) -> bool :
    rel = path.relative_to(ROOT).as_posix()
    if path.is_dir():
        rel += "/"
    return IGNORE.match_file(rel)


@dataclass
class Node:
    path: Path
    is_dir: bool
    children: list["Node"] = field(default_factory=list)


def build_tree(
    folder: Path,
    root: Path = None,
) -> Node :
    root = root or folder
    node = Node(folder.relative_to(root), is_dir=True)
    for child in sorted(folder.iterdir()):
        if is_ignored(child):
            continue
        elif child.is_dir():
            child_tree = build_tree(child, root)
            if has_index(child):
                node.children.append(
                    child_tree
                )
            else:
                node.children.extend(
                    child_tree.children
                )
        else:
            node.children.append(
                Node(child.relative_to(root), is_dir=False)
            )
    return node


def show(node, depth=0):
    name = node.path.name or "."
    print("  " * depth + name + ("/" if node.is_dir else ""))
    for child in node.children:
        show(child, depth + 1)



if __name__ == "__main__":

    root_node = build_tree(SRC)
    show(root_node)