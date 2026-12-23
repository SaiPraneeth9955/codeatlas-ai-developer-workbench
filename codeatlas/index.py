"""Bounded source snapshots and syntax-aware indexing."""

import ast
import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import tree_sitter_typescript
from tree_sitter import Language, Parser

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
REPOSITORIES = ("parcel-ledger", "relay-console")
LANGUAGES = {".py": "Python", ".ts": "TypeScript", ".tsx": "TSX", ".md": "Markdown", ".sql": "SQL"}
IGNORED = {"node_modules", "dist", "build", "venv", "__pycache__", "credentials", "secrets"}
SENSITIVE = re.compile(
    r"(^|[._-])(secret|credentials?|tokens?|private[._-]?key)s?([._-]|$)", re.IGNORECASE
)
FILE_LIMIT = 96 * 1024
TOTAL_LIMIT = 3 * 1024 * 1024
ENTRY_LIMIT = 1500
CHUNK_LINES = 30


@dataclass(frozen=True)
class Symbol:
    name: str
    kind: str
    start: int
    end: int
    doc: str = ""
    exported: bool = False


@dataclass(frozen=True)
class Edge:
    source: str
    line: int
    kind: str
    label: str
    target: str | None = None


@dataclass(frozen=True)
class Source:
    path: str
    language: str
    digest: str
    text: str
    parser: str
    symbols: tuple[Symbol, ...]


@dataclass(frozen=True)
class Chunk:
    id: str
    path: str
    start: int
    end: int
    symbol: str | None
    text: str


@dataclass(frozen=True)
class Snapshot:
    repo: str
    revision: str
    files: tuple[Source, ...]
    edges: tuple[Edge, ...]
    chunks: tuple[Chunk, ...]


def python_structure(text: str) -> tuple[list[Symbol], list[tuple[int, str, str]]]:
    tree = ast.parse(text)
    symbols = []
    edges = []
    scope = [(tree, "")]
    while scope:
        node, prefix = scope.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = f"{prefix}.{node.name}" if prefix else node.name
            kind = "class" if isinstance(node, ast.ClassDef) else "method" if prefix else "function"
            start = min([node.lineno, *(item.lineno for item in node.decorator_list)])
            symbols.append(
                Symbol(
                    name, kind, start, node.end_lineno or node.lineno, ast.get_docstring(node) or ""
                )
            )
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute):
                    verb = decorator.func.attr
                    if verb in {"get", "post", "put", "delete", "patch"} and decorator.args:
                        route = decorator.args[0]
                        if isinstance(route, ast.Constant) and isinstance(route.value, str):
                            edges.append(
                                (
                                    decorator.lineno,
                                    "route_decorator",
                                    f"{verb.upper()} {route.value}",
                                )
                            )
            prefix = name
        if isinstance(node, ast.Import):
            edges.extend((node.lineno, "import", alias.name) for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            edges.extend(
                (
                    node.lineno,
                    "import",
                    f"{module}.{alias.name}" if node.module else module + alias.name,
                )
                for alias in node.names
            )
        scope.extend((child, prefix) for child in reversed(list(ast.iter_child_nodes(node))))
    return symbols, edges


def typescript_structure(text: str, suffix: str) -> tuple[list[Symbol], list[tuple[int, str, str]]]:
    grammar = (
        tree_sitter_typescript.language_tsx()
        if suffix == ".tsx"
        else tree_sitter_typescript.language_typescript()
    )
    data = text.encode()
    tree = Parser(Language(grammar)).parse(data)
    if tree.root_node.has_error:
        raise SyntaxError("TypeScript syntax error")
    symbols = []
    edges = []
    stack = [(tree.root_node, "", False)]
    while stack:
        node, prefix, exported = stack.pop()
        exported = exported or node.type == "export_statement"
        line = node.start_point.row + 1
        if node.type in {
            "function_declaration",
            "class_declaration",
            "method_definition",
            "interface_declaration",
            "type_alias_declaration",
        }:
            name_node = node.child_by_field_name("name")
            if name_node:
                name = data[name_node.start_byte : name_node.end_byte].decode()
                prefix = f"{prefix}.{name}" if prefix else name
                symbols.append(
                    Symbol(prefix, node.type, line, node.end_point.row + 1, exported=exported)
                )
        if node.type in {"import_statement", "export_statement"}:
            source = node.child_by_field_name("source")
            if source:
                label = data[source.start_byte + 1 : source.end_byte - 1].decode()
                edges.append(
                    (line, "import" if node.type == "import_statement" else "reexport", label)
                )
        stack.extend((child, prefix, exported) for child in reversed(node.named_children))
    return symbols, edges


def parse_source(path: str, text: str) -> tuple[Source, list[tuple[int, str, str]]]:
    suffix = PurePosixPath(path).suffix
    parser = "lines"
    symbols: list[Symbol] = []
    edges: list[tuple[int, str, str]] = []
    try:
        if suffix == ".py":
            symbols, edges = python_structure(text)
            parser = "python-ast"
        elif suffix in {".ts", ".tsx"}:
            symbols, edges = typescript_structure(text, suffix)
            parser = "tree-sitter"
    except SyntaxError:
        parser = "lines-after-syntax-error"
    return Source(
        path,
        LANGUAGES[suffix],
        hashlib.sha256(text.encode()).hexdigest(),
        text,
        parser,
        tuple(symbols),
    ), edges


def source_chunks(source: Source) -> list[Chunk]:
    lines = source.text.splitlines()
    intervals = [(symbol.start, symbol.end, symbol.name) for symbol in source.symbols]
    claimed = {line for start, end, _ in intervals for line in range(start, end + 1)}
    gaps = []
    cursor = 1
    while cursor <= len(lines):
        start = cursor
        while cursor <= len(lines) and cursor not in claimed:
            cursor += 1
        if cursor > start:
            gaps.append((start, cursor - 1, None))
        cursor += 1
    chunks = []
    for start, end, symbol in sorted([*intervals, *gaps], key=lambda item: (item[0], item[1])):
        for low in range(start, end + 1, CHUNK_LINES):
            high = min(low + CHUNK_LINES - 1, end)
            content = "\n".join(lines[low - 1 : high])
            if content.strip():
                chunks.append(
                    Chunk(
                        f"{source.path}:{low}:{high}:{symbol or ''}",
                        source.path,
                        low,
                        high,
                        symbol,
                        content,
                    )
                )
    return chunks


def resolve_import(path: str, label: str, paths: set[str]) -> str | None:
    parent = str(PurePosixPath(path).parent)
    if path.endswith(".py"):
        if label.startswith("."):
            count = len(label) - len(label.lstrip("."))
            parents = list(PurePosixPath(parent).parts)
            if count > len(parents):
                return None
            stem = "/".join(parents[: len(parents) - count + 1] + label[count:].split("."))
        else:
            stem = label.replace(".", "/")
        while stem:
            for candidate in (f"{stem}.py", f"{stem}/__init__.py"):
                if candidate in paths:
                    return candidate
            stem = stem.rpartition("/")[0]
    elif label.startswith("."):
        import posixpath

        stem = posixpath.normpath(f"{parent}/{label}")
        for candidate in (stem, f"{stem}.ts", f"{stem}.tsx", f"{stem}/index.ts"):
            if candidate in paths:
                return candidate
    return None


def snapshot(repo: str, fixtures: Path = FIXTURES) -> Snapshot:
    if repo not in REPOSITORIES:
        raise ValueError("Unknown repository")
    root = fixtures / repo
    if root.is_symlink() or root.is_junction() or not root.is_dir():
        raise ValueError("Fixture directory is unavailable")
    files = []
    imports = []
    total = entries = 0
    for folder, dirs, names in os.walk(root, followlinks=False):
        current = Path(folder)
        entries += len(dirs) + len(names)
        if entries > ENTRY_LIMIT:
            raise ValueError("Repository entry limit exceeded")
        dirs[:] = sorted(
            name
            for name in dirs
            if not name.startswith(".")
            and name.lower() not in IGNORED
            and not SENSITIVE.search(name)
            and not (current / name).is_symlink()
            and not (current / name).is_junction()
        )
        for name in sorted(names):
            file = current / name
            if (
                name.startswith(".")
                or SENSITIVE.search(name)
                or file.suffix not in LANGUAGES
                or file.is_symlink()
                or not file.is_file()
            ):
                continue
            if not file.resolve().is_relative_to(root.resolve()):
                continue
            with file.open("rb") as handle:
                data = handle.read(FILE_LIMIT + 1)
            if len(data) > FILE_LIMIT or b"\0" in data:
                continue
            try:
                contents = data.decode("utf-8")
            except UnicodeDecodeError:
                continue
            total += len(data)
            if total > TOTAL_LIMIT:
                raise ValueError("Repository source size exceeds limit")
            path = file.relative_to(root).as_posix()
            source, edges = parse_source(path, contents)
            files.append(source)
            imports.extend((path, *edge) for edge in edges)
    files.sort(key=lambda item: item.path)
    paths = {file.path for file in files}
    edges = tuple(
        Edge(
            path,
            line,
            kind,
            label,
            resolve_import(path, label, paths) if kind != "route_decorator" else None,
        )
        for path, line, kind, label in imports
    )
    identity = json.dumps([(file.path, file.digest) for file in files], separators=(",", ":"))
    revision = hashlib.sha256(identity.encode()).hexdigest()
    return Snapshot(
        repo,
        revision,
        tuple(files),
        edges,
        tuple(chunk for file in files for chunk in source_chunks(file)),
    )
