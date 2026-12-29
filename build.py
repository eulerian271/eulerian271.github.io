from dataclasses import dataclass, field
from pathlib import Path
import pathspec
from titlecase import titlecase

ROOT = Path(__file__).parent
SRC = ROOT / "src"
DOCS = ROOT / "docs"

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

INDEX_FILES = ["index.html", "index.md"]
INDEX_DEFAULT = INDEX_FILES[0]
def get_index(
    folder: Path,
) -> Path | None :
    if not folder.is_dir():
        raise ValueError(
            "`folder` must be directory"
        )
    return next(
        (
            folder / ind
            for ind in INDEX_FILES
            if (folder/ind).exists()
        ),
        None,
    )

ENCODING = "utf-8"
LAYOUT = (ROOT / "layout.html").read_text(encoding=ENCODING)
NAV_OUTER_TAG = "ul"
NAV_ITEM_TAG = "li"
HOME_TITLE = "Home"
PAGENAME_PLACEHOLDER = r"{{pagename}}"
NAV_PLACEHOLDER = r"{{nav}}"
CONTENT_PLACEHOLDER = r"{{content}}"


@dataclass
class Node:
    path: Path
    is_dir: bool
    children: list["Node"] = field(default_factory=list)

def get_file_tree(
    folder: Path,
    root: Path = None,
) -> Node :
    if not folder.is_dir():
        raise ValueError(
            "`folder` must be directory"
        )
    root = root or folder
    node = Node(folder.relative_to(root), is_dir=True)
    for child in sorted(folder.iterdir()):
        if is_ignored(child):
            continue
        elif child.is_dir():
            child_tree = get_file_tree(child, root)
            if get_index(child):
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

def show(
    node: Node,
    depth: int = 0,
):
    name = node.path.name or "."
    print("  " * depth + name + ("/" if node.is_dir else ""))
    for child in node.children:
        show(child, depth + 1)


def filename_to_title(
    filename: str,
) -> str :
    return titlecase(filename.replace("_", " "))

def make_nav(
    root_node: Node,
) -> str :
    pages = {
        child.path.name: filename_to_title(child.path.name)
        for child in root_node.children
        if child.is_dir
    }
    links = [f"<a href=\"/\">{HOME_TITLE}</a>"] + [
        f"<a href=\"/{page}/\">{title}</a>"
        for page, title in pages.items()
    ]
    items = [
        f"<{NAV_ITEM_TAG}>{link}</{NAV_ITEM_TAG}>"
        for link in links
    ]
    return f"<{NAV_OUTER_TAG}>\n{"\n".join(items)}\n</{NAV_OUTER_TAG}>"
    
def make_index(
    folder: Path,
    nav: str,
) -> str :
    if not folder.is_dir():
        raise ValueError(
            "`folder` must be directory"
        )
    if not (index := get_index(folder)):
        raise FileNotFoundError(
            "Requested folder has no index file"
        )
    pagename = filename_to_title(folder.name)
    content = index.read_text(encoding=ENCODING)
    return LAYOUT.replace(
        PAGENAME_PLACEHOLDER, pagename,
    ).replace(
        NAV_PLACEHOLDER, nav,
    ).replace(
        CONTENT_PLACEHOLDER, content,
    )

def build(
    src_node: Node,
    dest: Path,
    nav: str = None,
) -> None :
    if not nav:
        nav = make_nav(src_node)
    new_index = dest / INDEX_DEFAULT
    new_index.write_text(
        make_index(
            SRC / src_node.path,
            nav
        ),
        encoding=ENCODING,
    )
    for child in src_node.children:
        if child.is_dir:
            new_dest = dest / child.path
            new_dest.mkdir()
            build(child, new_dest)
        else:
            # TODO: copy file but ignore index files
            ...



if __name__ == "__main__":

    root_node = get_file_tree(SRC)
    show(root_node)