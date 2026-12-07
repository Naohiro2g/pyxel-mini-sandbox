# 1人で遊ぶ小さな箱庭（試作）

1つのコマンドで、箱庭（64×64×64 の世界と、127.0.0.1 で待ち受けるサーバー）と、Pyxel の窓（アプリ）を立てます。
建築コードは、別のプロセスの Python クライアントからつなぎます。クライアントは公開版の
`minecraft-remote-api==2400.0.0` で、手を入れていません。違うのは接続先だけです。

名前は未定。「Python箱庭＋Pyxelデスクトップアプリ」か「Pyxel箱庭」か。ここでは仮に `mini_sandbox` 。

## 動かし方

```bash
# pyproject.tomlを使う通常ルート
uv sync

uv run python -m mini_sandbox          # Python箱庭サーバーが127.0.0.1:25595 で待ち受け、Pyxelアプリの窓が開く

# 新しいターミナルを開き、建築コードを実行
cd learner
uv run python hello.py                 # 最初の接続。catalog から mc_constants.py ができる
uv run python build.py                 # 金のピラミッド（TRACE で1段ずつ）

# さらに、新しいターミナルを開き、
cd learner/clocks
uv run python digitalclock.py  # デジタル時計、日付つき

# さらに、新しいターミナルを開き、
cd learner/clocks
uv run python analogclock.py  # アナログ時計

```

[<img src="./images/pyramid.png" width="320">](./images/pyramid.png)

窓は開いたままで、建築コードを動かしたり停止したりできる。エラーで止まっても問題なし。
WireScopeを開いてペアリングもできる。

操作：矢印キーかドラッグで回す、ホイールか Z／X でズームイン／アウト、R で北向きにリセット、1〜4 で北・東・南・西。
Pyxelアプリ実行時に、`--spin 1.2` を付けると、展示用に回り続けます。

```bash
# ＊＊＊ 通常はやらなくて良い！！ ＊＊＊　uv の初期設定からやり直す場合
uv init --python 3.13
uv add minecraft-remote-api pyxel ipykernel
```

## 形

| file | 層 | 中身 |
| --- | --- | --- |
| `mini_sandbox/blocks.py` | 箱庭 | 39種類のブロック（.NET箱庭 `2400.1.0` と同じ。states と既定は 1.21.11）と、描画の色 |
| `mini_sandbox/world.py` | 箱庭 | 世界データ。共有メモリに置き、8×8×8 の区切りごとに版を持つ |
| `mini_sandbox/server.py` | 箱庭 | 改行区切りの JSON-RPC を TCP で受けるサーバー |
| `mini_sandbox/view.py` | アプリ | Pyxel Cube の描画。版の変わった区切りだけ作り直す |
| `learner/` | クライアント | 学習者が書くコード。Python クライアントのガイドと同じ形 |

- **世界の範囲：** x と z は 178〜231（既定の原点 (200, 0, 200) を中心に 64）、y は 56〜119。y=62 が草（`y_sea`）、その下が土と石です。
  範囲の外は `out_of_bounds` で返し、`world_border` は中心 (200, 200)、大きさ 32 です。本物の箱庭では y=0 は地下で置けますが、ここでは範囲の外になります。
- **答える method：** `hello`、`catalog.get`、`chat.post`、`world.setBlock`、`world.setBlocks`、`world.getBlock`、
  `world.getBlocks`（各軸10、全体1000まで）、`build.setOrigin`、`build.setDimension`（overworld だけ）、`connection.flush`。
  ほかは `method_not_found` です。認証は強制せず、token なしの `hello` で通します。
- **プロセスを2つに分けた理由：** Pyxel のループと同じプロセスの thread で受けると、要求1つの往復が約40〜50ms
  （約1フレーム半）待たされました。サーバーだけなら約0.1msです。Pyxel がフレームの待ちの間も GIL を持ったままと見られます。
  そこで箱庭は子プロセスで動かし、世界データは共有メモリで窓に渡します。
- **座標：** Pyxel Cube は右手系で y が上なので、Minecraft の座標を符号を変えずに写します。既定は北向き（カメラは南に立ち、-Z を見る）です。
- **半透明：** ガラス、色付きガラス、氷、スライム、ハチミツは、ディザで透けて見せ、隣の面を隠しません。

## 確かめたこと

Ubuntu 24.04とWindows 11、Python 3.13、Pyxel 3.0.5、`minecraft-remote-api` 2400.0.0, 2400.1.0 で確かめました。

- `hello.py` と `build.py` が手を入れずに動き、`mc_constants.py`（`block.GOLD_BLOCK`、`world_info.Y_SEA` など）ができた。チャットは日本語も窓に出る。
- `out_of_bounds`（y の外、水平の外、`setBlocks` の一部が外なら何も置かない）、`unknown_block`、`invalid_property_value`、
  `work_limit_exceeded`、state 付きの `tnt` の読み書きが、本物と同じ reason と data の形で返る。
- 窓を開いたまま、DEBUG の `setBlock` 200回が約25〜35ms、FAST の `setBlock` 1000回と `flush` が約25ms。窓は 30 FPS を保った。


[<img src="./images/clock.png" width="320">](./images/clock.png)

## まだのこと

- macOSでは確かめていません。Python 3.12 以前では、共有メモリのつなぎ方が少し違います。
- pairing（`auth.*`）、`events.poll`、`world.getHeight`、`player.*`、entity などは答えません。世界の保存もしません。
- Web（Pyxel Web）には、この形のままでは載りません。Pyodide は TCP で待ち受けられず、プロセスも分けられないので、別の形が要ります。
