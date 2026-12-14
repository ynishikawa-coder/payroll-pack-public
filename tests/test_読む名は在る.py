"""読む名の見張り: repo の全 .py が読む名（未定義の名・在らない import・在らない module の属性）が在るかを、走らせずに照らす。

なぜ要るか: 口は「入口の形が崩れた」と「パックの中が壊れた」を分け（月次/口の入口.py の 回す が後者を終わりの値 70 で返す）、
ここは後者を走らせる前に止める。v0.87.102 では 初期設定/答えの表.py が 見出しの幅に揃える を import しないまま出て、問いの鍵つきの
答えが全部 拒まれた（作り物の試験は線の外で置かない＝動かして見つける道が無い。名の在りは中身を走らせず全部の file で照らせる）。

照らす物（Python の標準の symtable と ast だけ・外の道具に頼らない）:
- module の頂で読む名・関数の中から global として読む名が、その module の頂で束ねられていない・組み込みでもない
- `from <repo の module> import X` の X が、その module の頂の名にも子の module にも無い
- `import <repo の module> as m` / `from <包> import <module>` で束ねた m の `m.X` の X が在らない
`import *` を持つ module・頂に `__getattr__` を持つ module は名を決められない＝照らさない（今の repo に無い）。
"""
import ast
import builtins
import symtable
from pathlib import Path

根 = Path(__file__).resolve().parents[1]
_組み込み = set(dir(builtins)) | {
    "__file__", "__name__", "__doc__", "__spec__", "__loader__", "__package__", "__builtins__", "__path__"}


def _files(根: Path):
    for p in sorted(根.rglob("*.py")):
        rel = p.relative_to(根)
        if any(x.startswith(".") for x in rel.parts) or "__pycache__" in rel.parts:
            continue
        yield p


def _模の名(根: Path, p: Path) -> str:
    parts = list(p.relative_to(根).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _絶対(根: Path, p: Path, level: int, mod: str | None) -> str:
    包 = _模の名(根, p).split(".")
    if p.name != "__init__.py":
        包 = 包[:-1]
    基 = 包[: len(包) - (level - 1)] if level else []
    return ".".join(基 + ([mod] if mod else []))


def 見張る(根: Path) -> list[str]:
    """根の下の全 .py で、在らない名を読む所を `path:行: 訳` の並びで返す（空＝緑）。"""
    模たち = {_模の名(根, p): p for p in _files(根)}
    頂たち: dict[str, set | None] = {}
    out: set[str] = set()

    def 頂の名(mod: str):
        """module の頂で束ねる名と子の module（None＝ import * か頂の __getattr__ で決められない）。"""
        if mod not in 頂たち:
            src = 模たち[mod].read_text(encoding="utf-8")
            木 = ast.parse(src)
            st = symtable.symtable(src, str(模たち[mod]), "exec")
            名 = {s.get_name() for s in st.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
            名 |= {x for n in ast.walk(木) if isinstance(n, ast.Global) for x in n.names}
            動的 = any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) for n in ast.walk(木)) or \
                any(isinstance(n, ast.FunctionDef) and n.name == "__getattr__" for n in 木.body)
            子 = {m[len(mod) + 1:].split(".")[0] for m in 模たち if m.startswith(mod + ".")}
            頂たち[mod] = None if 動的 else 名 | 子
        return 頂たち[mod]

    class 歩き(ast.NodeVisitor):
        """scope ごとに import で束ねた名（→ module）と import でなく束ねた名を持ち、属性の読みの基を解く。"""

        def __init__(self, p: Path):
            self.p, self.rel, self.束 = p, p.relative_to(根).as_posix(), []

        def _同じscopeの節(self, node):
            todo = list(ast.iter_child_nodes(node))
            while todo:
                n = todo.pop()
                yield n
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                    todo.extend(getattr(n, "decorator_list", []))     # 名と飾り・既定の値は外の scope・中身は別
                    if isinstance(n, ast.ClassDef):
                        todo.extend(n.bases)
                    elif not isinstance(n, ast.Lambda):
                        todo.extend(d for d in n.args.defaults + n.args.kw_defaults if d is not None)
                    continue
                todo.extend(ast.iter_child_nodes(n))

        def _scope(self, node, 引数=()):
            im, other = {}, set(引数)
            for n in self._同じscopeの節(node):
                if isinstance(n, ast.Import):
                    for a in n.names:
                        if a.asname and a.name in 模たち:
                            im.setdefault(a.asname, set()).add(a.name)
                        else:
                            other.add(a.asname or a.name.split(".")[0])
                elif isinstance(n, ast.ImportFrom):
                    m = _絶対(根, self.p, n.level, n.module) if n.level else (n.module or "")
                    for a in n.names:
                        if a.name == "*":
                            continue
                        k = a.asname or a.name
                        if f"{m}.{a.name}" in 模たち:
                            im.setdefault(k, set()).add(f"{m}.{a.name}")
                        else:
                            other.add(k)
                elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
                    other.add(n.id)
                elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    other.add(n.name)
                elif isinstance(n, ast.ExceptHandler) and n.name:
                    other.add(n.name)
                elif isinstance(n, (ast.Global, ast.Nonlocal)):
                    other |= set(n.names)
                elif isinstance(n, ast.MatchAs) and n.name:
                    other.add(n.name)
            return im, other

        def visit_Module(self, node):
            self.束.append(("mod",) + self._scope(node))
            self.generic_visit(node)

        def _fn(self, node):
            a = node.args
            引数 = [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs] + [x.arg for x in (a.vararg, a.kwarg) if x]
            self.束.append(("fn",) + self._scope(node, 引数))
            for s in ([node.body] if isinstance(node, ast.Lambda) else node.body):
                self.visit(s)
            self.束.pop()

        visit_FunctionDef = visit_AsyncFunctionDef = visit_Lambda = _fn

        def visit_ClassDef(self, node):
            self.束.append(("cls",) + self._scope(node))
            for s in node.body:
                self.visit(s)
            self.束.pop()

        def visit_Attribute(self, node):
            if isinstance(node.value, ast.Name) and isinstance(node.ctx, ast.Load):
                名 = node.value.id
                for i in range(len(self.束) - 1, -1, -1):
                    kind, im, other = self.束[i]
                    if kind == "cls" and i != len(self.束) - 1:
                        continue        # 関数の中から class の頂の名は見えない
                    if 名 in im or 名 in other:
                        if 名 in im and 名 not in other and len(im[名]) == 1:
                            mod = next(iter(im[名]))
                            頂 = 頂の名(mod)
                            if 頂 is not None and node.attr not in 頂:
                                out.add(f"{self.rel}:{node.lineno}: {名}.{node.attr} が {mod} に在らない")
                        break
            self.generic_visit(node)

        def visit_ImportFrom(self, node):
            m = _絶対(根, self.p, node.level, node.module) if node.level else (node.module or "")
            if m in 模たち and (頂 := 頂の名(m)) is not None:
                for a in node.names:
                    if a.name != "*" and a.name not in 頂:
                        out.add(f"{self.rel}:{node.lineno}: from {m} import {a.name} が在らない")

    def 頂から読む名(rel: str, t, 頂: set):
        for s in t.get_symbols():
            n = s.get_name()
            if s.is_referenced() and n not in 頂 and n not in _組み込み and (s.is_global() or t.get_type() == "module"):
                out.add(f"{rel}: 未定義の名 {n}（{t.get_name()}）")
        for c in t.get_children():
            頂から読む名(rel, c, 頂)

    for mod, p in 模たち.items():
        src = p.read_text(encoding="utf-8")
        rel = p.relative_to(根).as_posix()
        if (頂 := 頂の名(mod)) is not None:
            頂から読む名(rel, symtable.symtable(src, str(p), "exec"), 頂)
        歩き(p).visit(ast.parse(src, filename=str(p)))
    return sorted(out)


def test_repo_の読む名は全部在る():
    赤 = 見張る(根)
    assert not 赤, "在らない名を読む所（走らせると NameError・ImportError・AttributeError で口が止まる）:\n" + "\n".join(赤)


def test_見張りは在らない名を見つける(tmp_path):
    """見張りが空を返すのが「見ていない」からでない事の証（v0.87.102 の import 漏れの形と、import・属性の在らない名）。"""
    (tmp_path / "包").mkdir()
    (tmp_path / "包" / "__init__.py").write_text("def 在る(): return 1\n", encoding="utf-8")
    (tmp_path / "使う.py").write_text(
        "import 包 as p\nfrom 包 import 無い名\n\n\ndef _行たち(x):\n    return 見出しの幅に揃える(x) + p.在る() + p.無い属性\n",
        encoding="utf-8")
    赤 = 見張る(tmp_path)
    assert any("未定義の名 見出しの幅に揃える" in x for x in 赤), 赤
    assert any("import 無い名 が在らない" in x for x in 赤), 赤
    assert any("p.無い属性" in x for x in 赤), 赤
    assert not any("p.在る" in x for x in 赤), 赤
