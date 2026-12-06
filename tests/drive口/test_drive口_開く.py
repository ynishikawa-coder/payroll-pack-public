"""開く: 鍵は file か環境の変数の名から読み、無い・形が違う時は理由つきで止め、訳に鍵の値を出さない。
google の module が無くても drive口 は import でき、開く だけが理由つきで止まる。値は全部作り物。"""
import builtins
import json
import subprocess
import sys

import pytest

import drive口
from drive口 import _google, 開けない, 開く

秘密の印 = "作り物の秘密-ZZZ"
作り物の鍵 = {"type": "service_account", "private_key": 秘密の印, "client_email": "作り物@example.invalid"}


def test_googleが無くてもimportできる():
    code = ("import sys; sys.modules['google']=None; sys.modules['googleapiclient']=None; "
            "import drive口, drive口.置き場, drive口.作り物; print('ok')")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=str(_根()))
    assert r.stdout.strip() == "ok", r.stderr


def _根():
    from pathlib import Path
    return Path(drive口.__file__).resolve().parent.parent


def test_変数に鍵が無ければ変数の名を言って止める(monkeypatch):
    monkeypatch.delenv("GOOGLE_DRIVE_SA_JSON", raising=False)
    monkeypatch.delenv("GOOGLE_DRIVE_SA_JSON_B64", raising=False)
    monkeypatch.delenv("GOOGLE_DRIVE_SA_JSON_1", raising=False)
    with pytest.raises(開けない, match="GOOGLE_DRIVE_SA_JSON・GOOGLE_DRIVE_SA_JSON_B64・GOOGLE_DRIVE_SA_JSON_1"):
        開く()


def test_形の違う鍵は値を出さずに止める(monkeypatch):
    monkeypatch.setenv("作り物の鍵の変数", json.dumps({"type": "user", "x": 秘密の印}))
    with pytest.raises(開けない) as e:
        開く(鍵の変数名="作り物の鍵の変数")
    assert 秘密の印 not in str(e.value)
    monkeypatch.setenv("作り物の鍵の変数", "{" + 秘密の印)
    with pytest.raises(開けない, match="JSON でも JSON の base64 でもない") as e:
        開く(鍵の変数名="作り物の鍵の変数")
    assert 秘密の印 not in str(e.value)


def test_鍵のfileから読み_無いfileは止める(tmp_path):
    p = tmp_path / "鍵.json"
    p.write_text(json.dumps(作り物の鍵), encoding="utf-8")
    assert _google.鍵を読む(鍵の変数名="使わない", 鍵のファイル=str(p))["private_key"] == 秘密の印
    with pytest.raises(開けない, match="鍵の file が読めない"):
        開く(鍵のファイル=str(tmp_path / "無い.json"))


def test_代理の人の変数が空なら止める(monkeypatch):
    monkeypatch.setenv("作り物の鍵の変数", json.dumps(作り物の鍵))
    monkeypatch.delenv("作り物の代理", raising=False)
    with pytest.raises(開けない, match="作り物の代理"):
        開く(鍵の変数名="作り物の鍵の変数", 代理の人の変数名="作り物の代理")


def test_googleのmoduleが無ければ理由つきで止める(monkeypatch):
    monkeypatch.setenv("作り物の鍵の変数", json.dumps(作り物の鍵))
    元 = builtins.__import__

    def 無い(name, *a, **k):
        if name.startswith(("google", "googleapiclient")):
            raise ImportError(name)
        return 元(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", 無い)
    with pytest.raises(開けない, match="google の module が無い") as e:
        開く(鍵の変数名="作り物の鍵の変数")
    assert 秘密の印 not in str(e.value)


def test_表の値は字に直す():
    assert [_google.セルの字(v) for v in (12.0, 1.5, True, None, "あ")] == ["12", "1.5", "TRUE", "", "あ"]


class _呼び:
    """Google の API の呼び方（files().list(...).execute()）を真似る作り物。受けた引数を記録する。"""
    def __init__(self, 返し, 記録):
        self._返し, self._記録 = 返し, 記録

    def __getattr__(self, 名):
        def f(*a, **k):
            self._記録.append((名, k))
            return _呼び(self._返し, self._記録)
        return f

    def execute(self):
        return self._返し.pop(0)


def test_Googleの口は共有ドライブ込みで引き_名の引用を外さない():
    記録 = []
    d = _呼び([{"files": [{"id": "作り物-1", "name": "a'b", "mimeType": "x"}]}], 記録)
    口 = _google.Googleの口(d, None)
    assert 口.名で引く("作り物-親", "a'b")["id"] == "作り物-1"
    _, k = 記録[-1]
    assert "name = 'a\\'b'" in k["q"] and k["supportsAllDrives"] and k["includeItemsFromAllDrives"]
    d = _呼び([{"files": [{"id": "1", "name": "n", "mimeType": "x"}, {"id": "2", "name": "n", "mimeType": "x"}]}], [])
    with pytest.raises(LookupError, match="2 つ在る"):
        _google.Googleの口(d, None).名で引く("作り物-親", "n")


def test_Googleの口は表をRAWで書き読む時は字に直す():
    記録 = []
    s = _呼び([None, {"values": [[1.0, True]]}], 記録)
    口 = _google.Googleの口(None, s)
    口.表へ書く("作り物-表", "'タブ'!A1", [["1"]])
    assert ("update", {"spreadsheetId": "作り物-表", "range": "'タブ'!A1", "valueInputOption": "RAW", "body": {"values": [["1"]]}}) in 記録
    assert 口.表を読む("作り物-表", "'タブ'!A1:Z") == [["1", "TRUE"]]
    assert ("get", {"spreadsheetId": "作り物-表", "range": "'タブ'!A1:Z", **_google.読む形}) in 記録


def test_Googleの口は式を読む時だけ計算結果でなく式を求める():
    記録 = []
    式 = '=ARRAYFORMULA(LET(x,1,x))'
    口 = _google.Googleの口(None, _呼び([{"values": [[式]]}], 記録))
    assert 口.表を読む("作り物-表", "'タブ'!A1", 式で=True) == [[式]]
    assert ("get", {"spreadsheetId": "作り物-表", "range": "'タブ'!A1",
                    **_google.読む形, "valueRenderOption": "FORMULA"}) in 記録


def test_Googleの口の移すは今の親を全部外して新しい親だけにする():
    # 2 度目に出す時、前の版を 9_履歴 へ移す口（共有ドライブ込み）
    記録 = []
    d = _呼び([{"parents": ["作り物-出す物", "作り物-別"]}, {"id": "作り物-前の版"}], 記録)
    _google.Googleの口(d, None).移す("作り物-前の版", "作り物-9_履歴")
    名, k = 記録[-1]
    assert 名 == "update" and k["fileId"] == "作り物-前の版" and k["addParents"] == "作り物-9_履歴"
    assert k["removeParents"] == "作り物-出す物,作り物-別" and k["supportsAllDrives"]
    assert ("get", {"fileId": "作り物-前の版", "fields": "parents", "supportsAllDrives": True}) in 記録


def test_Googleの口のリンクは開くURLを返す():
    記録 = []
    d = _呼び([{"webViewLink": "https://作り物.invalid/作り物-1"}], 記録)
    assert _google.Googleの口(d, None).リンク("作り物-1") == "https://作り物.invalid/作り物-1"
    assert 記録[-1][1]["fields"] == "webViewLink" and 記録[-1][1]["supportsAllDrives"]


def test_Googleの口のシートを作るは名のタブを並びどおりに持たせる():
    記録d, 記録s = [], []
    d = _呼び([{"id": "作り物-表"}], 記録d)
    s = _呼び([{"sheets": [{"properties": {"sheetId": 0, "title": "シート1"}}]}, {}], 記録s)
    assert _google.Googleの口(d, s).シートを作る("作り物-親", "作り物の表", ["1_一", "2_二", "3_三"]) == "作り物-表"
    assert any(n == "create" and k["body"] == {"name": "作り物の表", "parents": ["作り物-親"], "mimeType": _google.シートのmime}
               for n, k in 記録d)
    名, k = next((n, k) for n, k in 記録s if n == "batchUpdate")
    assert k["spreadsheetId"] == "作り物-表" and k["body"]["requests"] == [
        {"updateSheetProperties": {"properties": {"sheetId": 0, "title": "1_一"}, "fields": "title"}},
        {"addSheet": {"properties": {"title": "2_二"}}}, {"addSheet": {"properties": {"title": "3_三"}}}]
    # タブを渡さなければ作るだけ（表の API を呼ばない）
    記録s.clear()
    d = _呼び([{"id": "作り物-表2"}], [])
    assert _google.Googleの口(d, s).シートを作る("作り物-親", "作り物の表2") == "作り物-表2" and 記録s == []


def test_Googleの口の作ったシートにタブを持たせるは足りないタブだけ足し_そろっていれば打たない():
    # シートを作る の file を作った後で落ちた時の続き＝同じ並びで打ち直しても重ねて足さない・消さない
    記録 = []
    s = _呼び([{"sheets": [{"properties": {"sheetId": 0, "title": "1_一"}}, {"properties": {"sheetId": 7, "title": "外"}}]}, {}], 記録)
    _google.Googleの口(None, s).作ったシートにタブを持たせる("作り物-表", ["1_一", "2_二"])
    名, k = next((n, k) for n, k in 記録 if n == "batchUpdate")
    assert k["body"]["requests"] == [{"addSheet": {"properties": {"title": "2_二"}}}]
    記録.clear()
    s = _呼び([{"sheets": [{"properties": {"sheetId": 0, "title": "1_一"}}, {"properties": {"sheetId": 3, "title": "2_二"}}]}], 記録)
    _google.Googleの口(None, s).作ったシートにタブを持たせる("作り物-表", ["1_一", "2_二"])
    assert [n for n, _ in 記録 if n == "batchUpdate"] == []


@pytest.mark.parametrize("形", ["そのまま", "base64", "base64の改行つき", "url_base64"])
def test_鍵はそのままのJSONとbase64の両方の形で読む(monkeypatch, 形):
    """台帳 K30: パックは生の JSON・環境は base64 で渡していた。どちらの形も同じ鍵として読む（値は作り物）。"""
    import base64
    字 = json.dumps(作り物の鍵)
    値 = {"そのまま": 字, "base64": base64.b64encode(字.encode()).decode(),
          "base64の改行つき": "\n".join(base64.encodebytes(字.encode()).decode().split()),
          "url_base64": base64.urlsafe_b64encode(字.encode()).decode().rstrip("=")}[形]
    monkeypatch.setenv("作り物の鍵の変数", 値)
    assert _google.鍵を読む(鍵の変数名="作り物の鍵の変数", 鍵のファイル=None)["private_key"] == 秘密の印


def test_変数が空なら名に_B64を付けた変数も読む(monkeypatch):
    """台帳 K30: 環境の変数の名が違う（GOOGLE_DRIVE_SA_JSON と GOOGLE_DRIVE_SA_JSON_B64）。既定の名が空なら _B64 の名も見る。"""
    import base64
    monkeypatch.delenv("作り物の鍵の変数", raising=False)
    monkeypatch.setenv("作り物の鍵の変数_B64", base64.b64encode(json.dumps(作り物の鍵).encode()).decode())
    assert _google.鍵を読む(鍵の変数名="作り物の鍵の変数", 鍵のファイル=None)["private_key"] == 秘密の印
    monkeypatch.setenv("作り物の鍵の変数", json.dumps(dict(作り物の鍵, private_key="作り物の別の鍵")))
    assert _google.鍵を読む(鍵の変数名="作り物の鍵の変数", 鍵のファイル=None)["private_key"] == "作り物の別の鍵"   # 名どおりの変数が先
    assert drive口.鍵の変数名の既定 + _google.鍵のbase64の尾 == "GOOGLE_DRIVE_SA_JSON_B64"


def test_base64でも形の違う鍵は値を出さずに止める(monkeypatch):
    import base64
    monkeypatch.setenv("作り物の鍵の変数", base64.b64encode(json.dumps({"type": "user", "x": 秘密の印}).encode()).decode())
    with pytest.raises(開けない, match="サービスアカウントの鍵の形でない") as e:
        開く(鍵の変数名="作り物の鍵の変数")
    assert 秘密の印 not in str(e.value)


def _分けて置く(monkeypatch, 字, 数):
    for n in ("作り物の鍵の変数", "作り物の鍵の変数_B64"):
        monkeypatch.delenv(n, raising=False)
    幅 = -(-len(字) // 数)
    for i in range(数):
        monkeypatch.setenv(f"作り物の鍵の変数_{i + 1}", 字[i * 幅:(i + 1) * 幅])


@pytest.mark.parametrize("形", ["そのまま", "base64"])
def test_名と_B64が空なら分けて置いた_1_2を順につないで読む(monkeypatch, 形):
    """1 つの変数の長さに限りがある環境は鍵を _1・_2・… に分けて置く。空でない間だけ順につなぐ（中の改行・空白は字の端だけ落とす）。"""
    import base64
    字 = json.dumps(作り物の鍵)
    if 形 == "base64":
        字 = base64.b64encode(字.encode()).decode()
    _分けて置く(monkeypatch, 字, 3)
    monkeypatch.setenv("作り物の鍵の変数_2", " " + __import__("os").environ["作り物の鍵の変数_2"] + "\n")
    monkeypatch.delenv("作り物の鍵の変数_4", raising=False)
    monkeypatch.setenv("作り物の鍵の変数_5", "作り物の続かない値")   # _4 が無いので読まない
    assert _google.鍵を読む(鍵の変数名="作り物の鍵の変数", 鍵のファイル=None)["private_key"] == 秘密の印
    assert _google.分けた鍵の変数名たち("作り物の鍵の変数") == ["作り物の鍵の変数_1", "作り物の鍵の変数_2", "作り物の鍵の変数_3"]


def test_名の変数が在れば分けた鍵は読まない(monkeypatch):
    _分けて置く(monkeypatch, "作り物の壊れた鍵", 2)
    monkeypatch.setenv("作り物の鍵の変数", json.dumps(作り物の鍵))
    assert _google.鍵を読む(鍵の変数名="作り物の鍵の変数", 鍵のファイル=None)["private_key"] == 秘密の印


def test_つないだ鍵が読めなければ値を出さず変数の名だけ言う(monkeypatch):
    _分けて置く(monkeypatch, "{" + 秘密の印, 2)
    with pytest.raises(開けない, match="作り物の鍵の変数_1〜作り物の鍵の変数_2 をつないだ物") as e:
        開く(鍵の変数名="作り物の鍵の変数")
    assert 秘密の印 not in str(e.value)


def test_求める範囲はdriveだけ_代理の人の委任をdriveだけで開ける(monkeypatch):
    """ドメイン全体の委任は求めた範囲が全部許されていないとトークンを断る。drive だけを委任した事務所でも開けるよう、
    資格に求める範囲は drive の 1 つだけ（Sheets v4 も drive の範囲で通る）。google の module は作り物で差し替える。"""
    import types
    求めた = {}

    class 作り物の資格:
        @classmethod
        def from_service_account_info(cls, 鍵, scopes):
            求めた["範囲"] = list(scopes)
            return cls()

        def with_subject(self, 人):
            求めた["代理"] = 人
            return self

    google = types.ModuleType("google")
    oauth2 = types.ModuleType("google.oauth2")
    sa = types.ModuleType("google.oauth2.service_account")
    sa.Credentials = 作り物の資格
    oauth2.service_account = sa
    google.oauth2 = oauth2
    api = types.ModuleType("googleapiclient")
    disc = types.ModuleType("googleapiclient.discovery")
    disc.build = lambda 名, 版, **k: (名, 版, k["http"])
    api.discovery = disc
    h2 = types.ModuleType("httplib2")
    h2.Http = lambda timeout=None: ("Http", timeout)
    gah = types.ModuleType("google_auth_httplib2")
    gah.AuthorizedHttp = lambda 資格, http: http
    for 名, m in {"google": google, "google.oauth2": oauth2, "google.oauth2.service_account": sa,
                 "googleapiclient": api, "googleapiclient.discovery": disc,
                 "httplib2": h2, "google_auth_httplib2": gah}.items():
        monkeypatch.setitem(sys.modules, 名, m)
    monkeypatch.setenv("作り物の鍵の変数", json.dumps(作り物の鍵))
    monkeypatch.setenv("作り物の代理", "作り物の人@example.invalid")
    口 = 開く(鍵の変数名="作り物の鍵の変数", 代理の人の変数名="作り物の代理")
    assert 求めた["範囲"] == ["https://www.googleapis.com/auth/drive"]
    assert 求めた["代理"] == "作り物の人@example.invalid"
    assert 口 is not None
    from drive口 import _google
    assert 口._口._d[2] == ("Http", _google._呼びの秒)   # 頼みは時間切れを持つ口で打つ（答えない Google を待ち続けない）
