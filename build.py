from dataclasses import dataclass, field

import shutil
from pathlib import Path
import pathspec

from markdown import markdown
from titlecase import titlecase
from slugify import slugify

ROOT = Path(__file__).parent
SRC = ROOT / "src"
DOCS = ROOT / "docs"
CNAME = SRC / "CNAME"
def is_cname(
    path: Path,
) -> bool :
    return path == CNAME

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

def not_a_directory_err(
    path: Path,
) -> str :
    return f"Not a directory: {path}"

VALID_SUFFIXES = [".html", ".md"]
def has_valid_suffix(
    file: Path,
) -> bool :
    return file.suffix in VALID_SUFFIXES
INDEX_FILES = [f"index{suffix}" for suffix in VALID_SUFFIXES]
INDEX_DEFAULT = INDEX_FILES[0]
def is_index(
    file: Path,
) -> bool :
    return file.name in INDEX_FILES
def find_index(
    folder: Path,
) -> Path | None :
    if not folder.is_dir():
        raise FileNotFoundError(
            not_a_directory_err(folder)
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


@dataclass
class Node:
    path: Path
    is_dir: bool
    make_subdir: bool = False
    children: list["Node"] = field(default_factory=list)

def get_file_tree(
    folder: Path,
    root: Path = None,
) -> Node :
    if not folder.is_dir():
        raise FileNotFoundError(
            not_a_directory_err(folder)
        )
    root = root or folder
    node = Node(
        folder.relative_to(root),
        is_dir=True,
    )
    for child in sorted(folder.iterdir()):
        if is_ignored(child):
            continue
        elif child.is_dir():
            child_tree = get_file_tree(child, root)
            if find_index(child):
                node.children.append(
                    child_tree
                )
            else:
                node.children.extend(
                    child_tree.children
                )
        else:
            if not is_index(child):
                node.children.append(
                    Node(
                        child.relative_to(root),
                        is_dir=False,
                        make_subdir=has_valid_suffix(child),
                    )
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

def filename_to_page(
    filename: str,
    lowercase: bool = True,
) -> str :
    path = Path(filename)
    suffix = path.suffix
    return slugify(
        path.stem,
        separator="_",
        lowercase=lowercase,
    ) + suffix

# TODO: order nav pages
def make_nav(
    root_node: Node,
) -> str :
    pages = {
        filename_to_page(fname:=node.path.stem): filename_to_title(fname)
        for node in root_node.children
        if node.is_dir or node.make_subdir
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

def make_new_index(
    content: str,
    nav: str,
    page: str,
    layout: str,
) -> str :
    return layout.replace(
        PAGENAME_PLACEHOLDER, filename_to_title(page),
    ).replace(
        NAV_PLACEHOLDER, nav,
    ).replace(
        MAIN_CLASS_PLACEHOLDER, filename_to_page(page),
    ).replace(
        CONTENT_PLACEHOLDER, content,
    )

def make_index_from_file(
    rel_file_path: Path,
    src: Path,
    nav: str,
    layout: str,
) -> str :
    file = src / rel_file_path
    if not file.is_file():
        raise FileNotFoundError(
            f"Not a file: {file}"
        )
    if is_index(file):
        parent = rel_file_path.parent
        if parent == Path("."):
            page = HOME_FILENAME
        else:
            page = parent.name
    else:
        page = file.name
    content = file.read_text(encoding=ENCODING)
    if file.suffix == ".md":
        content = markdown(content)
    return make_new_index(
        content,
        nav,
        page,
        layout,
    )

def make_index_from_node(
    node: Node,
    src_root: Path,
    nav: str,
    layout: str,
) -> str :
    path = src_root / node.path
    if node.make_subdir:
        src_index = path
    else:
        src_index = find_index(path)
    return make_index_from_file(
        src_index.relative_to(src_root),
        src_root,
        nav,
        layout,
    )
    

def build_node(
    node: Node,
    src_root: Path,
    dest: Path,
    nav: str = "",
    layout: str = LAYOUT,
) -> None :
    if node.path == Path(".") or not nav:
        nav = make_nav(node)
    if not node.is_dir and not node.make_subdir:
        shutil.copy2(
            src_root / node.path,
            dest,
        )
    else:
        if node.make_subdir:
            dest = dest.with_suffix("")
            if dest.is_dir():
                raise FileExistsError(
                    f"Tried to create page `{dest.relative_to(DOCS)}`, "
                    "which already exists. Check page names to ensure "
                    "they do not conflict."
                )
            dest.mkdir()
        new_index = dest / INDEX_DEFAULT
        new_index.write_text(
            make_index_from_node(
                node,
                src_root,
                nav,
                layout,
            ),
            encoding=ENCODING,
        )
        if node.is_dir:
            for child_node in node.children:
                child_path = child_node.path
                new_dest = dest / filename_to_page(
                    child_path.name,
                    lowercase = not is_cname(src_root/child_path),
                )
                if child_node.is_dir:
                    new_dest.mkdir()
                build_node(
                    child_node,
                    src_root,
                    new_dest,
                    nav,
                )

def clear(
    folder: Path,
) -> None :
    if not folder.is_dir():
        raise FileNotFoundError(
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
    layout: str = LAYOUT,
) -> None :
    if dest.is_dir():
        clear(dest)
    root_node = get_file_tree(src)
    build_node(
        root_node,
        src,
        dest,
        layout=layout,
    )



if __name__ == "__main__":

    assert DOCS == ROOT / "docs"

    build(
        SRC,
        DOCS,
    )