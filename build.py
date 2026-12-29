from dataclasses import dataclass, field

import shutil
from pathlib import Path
import pathspec

from markdown import markdown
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
HOME_FILENAME = "home"
PAGENAME_PLACEHOLDER = r"{{pagename}}"
NAV_PLACEHOLDER = r"{{nav}}"
MAIN_CLASS_PLACEHOLDER = r"{{main_class}}"
CONTENT_PLACEHOLDER = r"{{content}}"


def not_a_directory_err(
    path: Path,
) -> str :
    return f"Input must be directory (was {path})"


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
            not_a_directory_err(folder)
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
    home_title = filename_to_title(HOME_FILENAME)
    links = [f"<a href=\"/\">{home_title}</a>"] + [
        f"<a href=\"/{page}/\">{title}</a>"
        for page, title in pages.items()
    ]
    items = [
        f"<{NAV_ITEM_TAG}>{link}</{NAV_ITEM_TAG}>"
        for link in links
    ]
    return f"<{NAV_OUTER_TAG}>\n{"\n".join(items)}\n</{NAV_OUTER_TAG}>"
    
def make_index(
    rel_folder: Path,
    src: Path,
    nav: str,
) -> str :
    folder = src / rel_folder
    if not folder.is_dir():
        raise ValueError(
            not_a_directory_err(folder)
        )
    if not (index := get_index(folder)):
        raise FileNotFoundError(
            f"Requested folder has no index file ({folder})"
        )
    if rel_folder == Path("."):
        page = HOME_FILENAME
    else:
        page = folder.name
    pagename = filename_to_title(page)
    content = index.read_text(encoding=ENCODING)
    if index.suffix == ".md":
        content = markdown(content)
    return LAYOUT.replace(
        PAGENAME_PLACEHOLDER, pagename,
    ).replace(
        NAV_PLACEHOLDER, nav,
    ).replace(
        MAIN_CLASS_PLACEHOLDER, page,
    ).replace(
        CONTENT_PLACEHOLDER, content,
    )

def build_node(
    node: Node,
    src_root: Path,
    dest: Path,
    nav: str = "",
) -> None :
    if node.path == Path(".") or not nav:
        nav = make_nav(node)
    new_index = dest / INDEX_DEFAULT
    new_index.write_text(
        make_index(
            node.path,
            src_root,
            nav,
        ),
        encoding=ENCODING,
    )
    for child in node.children:
        if child.path.name not in INDEX_FILES:
            new_dest = dest / child.path
            if child.is_dir:
                new_dest.mkdir()
                build_node(
                    child,
                    src_root,
                    new_dest,
                    nav,
                )
            else:
                new_src = src_root / child.path
                shutil.copy2(
                    new_src,
                    new_dest,
                )

def clear(
    folder: Path,
) -> None :
    if not folder.is_dir():
        raise ValueError(
            not_a_directory_err(folder)
        )
    for item in folder.iterdir():
        if item.is_dir() and not item.is_symlink():
            shutil.rmtree(item)
        else:
            item.unlink()

def build(
    src: Path,
    dest: Path,
) -> None :
    if dest.is_dir():
        clear(dest)
    root_node = get_file_tree(src)
    build_node(
        root_node,
        src,
        dest,
    )



if __name__ == "__main__":

    assert DOCS == ROOT / "docs"

    build(
        SRC,
        DOCS,
    )