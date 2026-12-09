# apriltag の概要

対象版 `94be783968e5091bcc9972c72c84fd63efce2935`

## 目的

このリポジトリは、ロボティクス研究で広く使われる視覚マーカー（フィデューシャル）システム AprilTag の AprilTag 3 です。依存が最小限の小さな C ライブラリで、検出器の高速化（2倍超）、小さなタグの検出率向上、柔軟なタグレイアウト、姿勢推定を特徴としています。大半の用途には tagStandard41h12 が推奨されています。タグ数を増やす場合や、円形、再帰的な配置、ArUco 互換が必要な場合には、別のファミリを選びます。

[README.md L1–32](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L1-L32) · [README.md L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L65-L96)

## 導入

公式サポートは Linux のみですが、Windows への導入に成功した利用者もいます。CMake でビルドとインストールを行い、既定では共有ライブラリが作られます。BUILD_SHARED_LIBS を OFF にすると静的ライブラリになります。python3 があれば Python ラッパーもインストールされます。

[README.md L33–64](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L33-L64)

## 入力

C の検出 API は、検出器と image_u8_t 形式の画像を受け取ります。Python の例ではグレースケール画像を渡します。OpenCV の cv::Mat は、image_u8_t のヘッダを作れば深いコピーなしで渡せます。四角形検出のソースには、画像の幅と高さがいずれも 32768 未満でなければならないという制限が記されています。

[apriltag.h L257–276](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L257-L276) · [README.md L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L65-L96) · [README.md L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L129-L160) · [apriltag_quad_thresh.c L1–32](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1-L32)

## 入口：デモプログラム

実行例の入口は example/apriltag_demo.c の main で、入力ファイルとオプションを受け取ります。主な既定値は、ファミリ tag36h11、スレッド数 1、許容ビット誤り 1、間引き率 2.0、ぼかし 0.0、エッジ補正は有効です。指定ファミリと検出器を生成して設定した後、入力ファイルを反復処理し、PNM/PGM または JPEG を読み込みます。未知のファミリ名や、hamming の範囲外指定、デコーダのメモリ不足はエラー終了になります。

```mermaid
flowchart TD
    N1["オプション解析"]
    N2["ファミリ生成"]
    N3["検出器生成#12539;登録"]
    N4["検出器の設定"]
    N5["入力ファイル反復"]
    N6["PNM#47;PGM読込"]
    N7["JPEG読込"]
    N1 --> N2
    N2 --> N3
    N3 --> N4
    N4 --> N5
    N5 -->|"pnm#47;pgm"| N6
    N5 -->|"jpg"| N7
```

[example/apriltag_demo.c L33–64](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/example/apriltag_demo.c#L33-L64) · [example/apriltag_demo.c L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/example/apriltag_demo.c#L65-L96) · [example/apriltag_demo.c L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/example/apriltag_demo.c#L97-L128) · [example/apriltag_demo.c L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/example/apriltag_demo.c#L129-L160) · [example/apriltag_demo.c L161–192](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/example/apriltag_demo.c#L161-L192)

## ライブラリの基本的な使い方

C では、画像を読み込み、検出器とタグファミリを生成して登録し、apriltag_detector_detect を呼びます。返された配列の各検出を利用した後、検出結果、ファミリ、検出器を解放します。

```mermaid
flowchart TD
    N1["画像読込"]
    N2["検出器#12539;ファミリ生成"]
    N3["ファミリ登録"]
    N4["apriltag_detector_detect"]
    N5["検出結果の利用"]
    N6["解放"]
    N1 --> N2
    N2 --> N3
    N3 --> N4
    N4 --> N5
    N5 --> N6
```

[README.md L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L97-L128) · [README.md L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L65-L96) · [apriltag.h L257–276](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L257-L276)

## 主要な処理と調整

実装には、クラスタに四角形を当てはめて候補を返す処理（apriltag_quad_thresh.c）と、勾配の強い点をサンプリングして四角形の辺を当てはめ直す refine_edges（apriltag.c）があります。quad_decimate を上げると四角形検出は速くなりますが、検出距離などが犠牲になります。ペイロードの復号はフル解像度で行われます。検出距離を伸ばすには、debug でパイプライン各段の画像を確認し、quad_decimate や decode_sharpening を調整します。提供された抜粋には検出関数の本体が含まれないため、各処理の呼び出し順の全体は未確認です。

[apriltag_quad_thresh.c L1977–2002](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1977-L2002) · [apriltag.c L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L65-L96) · [apriltag.c L737–768](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L737-L768) · [apriltag.h L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L129-L160) · [README.md L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L129-L160) · [README.md L161–189](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L161-L189) · [apriltag.h L257–276](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L257-L276)


apriltag_detector_create が設定する主な既定値は次のとおりです。nthreads は 1、quad_decimate は 2.0、quad_sigma は 0.0 です。四角形検出では max_nmaxima が 10、min_cluster_pixels が 5、max_line_fit_mse が 10.0、min_white_black_diff が 5 で、deglitch は無効です。臨界角の余弦 cos_critical_rad には 10 度の余弦が入ります。refine_edges は有効で、decode_sharpening は 0.25 です。

[apriltag.c L353–384](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L353-L384)

境界点のクラスタは、二値化画像で隣り合う画素の一方が白、他方が黒の箇所から作ります。2画素の中間点を、白領域と黒領域の ID の組に対応するクラスタへ追加し、白がどちら側かを示す勾配方向も記録します。隣接側の領域は、union-find 上の画素数が 24 を超える場合に対象となります。gradient_clusters は画像の行を範囲に分け、タスクとして処理する構成です。

[apriltag_quad_thresh.c L1569–1600](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1569-L1600) · [apriltag_quad_thresh.c L1721–1752](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1721-L1752)

fit_quads は、登録ファミリから最小タグ幅と、通常境界・反転境界のどちらが必要かを調べます。最小タグ幅は、間引き率が 1 を超えればその率で割り、下限を 3 とします。クラスタは分割してワーカープールで処理します。点数が min_cluster_pixels 未満、または 2×(2w+2h) を超えるクラスタは除外します。fit_quad は不要な境界の向きを棄却し、点を角度順に並べて直線当てはめ用の累積データを作り、quad_segment_maxima で4つの分割位置を選びます。成功した四角形はミューテックスで保護して結果に追加します。

```mermaid
flowchart TD
    N1["クラスタ"]
    N2["点数が範囲内か"]
    N3["除外"]
    N4["境界の向きを確認"]
    N5["点を角度順に整列"]
    N6["累積データを計算"]
    N7["4分割位置を選択"]
    N8["quadsへ追加"]
    N1 --> N2
    N2 -->|"いいえ"| N3
    N2 -->|"はい"| N4
    N4 -->|"不要な向き"| N3
    N4 -->|"対象"| N5
    N5 --> N6
    N6 --> N7
    N7 -->|"当てはめ成功"| N8
```

[apriltag_quad_thresh.c L1785–1816](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1785-L1816) · [apriltag_quad_thresh.c L1817–1848](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1817-L1848) · [apriltag_quad_thresh.c L1057–1088](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1057-L1088) · [apriltag_quad_thresh.c L833–864](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L833-L864)

復号側では、各四角形について、設定が有効なら辺を補正してからホモグラフィを計算し、境界の向きが一致するファミリごとに四角形のコピーを復号します。quad_decode は周囲の既知の白・黒セルから明るさモデルを作り、中心での白黒の大小関係がファミリの境界の向きと合わなければ棄却します。各ビットはセル中心をホモグラフィで画像上へ投影して読み取ります。判定余裕が 0 以上で hamming が 255 未満の場合に、検出結果を作ります。

```mermaid
flowchart TD
    N1["四角形候補"]
    N2["辺の補正#65288;有効時#65289;"]
    N3["ホモグラフィ計算"]
    N4["向きが合うファミリ"]
    N5["白黒モデルの確認"]
    N6["ビットを読み取り復号"]
    N7["棄却"]
    N8["検出結果を作成"]
    N1 --> N2
    N2 --> N3
    N3 --> N4
    N4 --> N5
    N5 -->|"不整合"| N7
    N5 -->|"整合"| N6
    N6 -->|"条件を満たす"| N8
```

[apriltag.c L929–960](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L929-L960) · [apriltag.c L545–576](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L545-L576) · [apriltag.c L673–704](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L673-L704)

復号時のシャープ化では、読み取った値の格子に 3×3 のカーネルを適用し、その結果に decode_sharpening を掛けて元の値に加えます。符号の照合 quick_decode_codeword はハッシュ表を使います。符号をエントリ数で割った余りの位置から順に調べ、一致しなければ符号を 90 度回転して、最大4つの向きを試します。一致すれば回転数を記録し、見つからなければ hamming を 255 にします。ヘッダには、現在の実装はハミング距離が 2 を超えるタグを検出できず、訂正を多く許すと誤検出率が大きく増えるとの注記があります。

[apriltag.c L545–576](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L545-L576) · [apriltag.c L289–320](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L289-L320) · [apriltag.h L193–224](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L193-L224)
## 出力と姿勢推定

検出の出力は apriltag_detection_t へのポインタの配列で、テストでは各検出の ID と4隅の座標を参照しています。姿勢推定には、検出結果、タグの実寸（メートル）、焦点距離 fx・fy、光学中心 cx・cy を apriltag_detection_info_t に設定し、estimate_tag_pose を呼びます。姿勢は apriltag_pose_t に格納され、戻り値として誤差が返ります。

[apriltag.h L257–276](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L257-L276) · [test/test_detection.c L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/test/test_detection.c#L97-L128) · [README.md L161–189](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L161-L189)

## テストの根拠

CMake には、3枚の画像それぞれに test_detection を実行するテストが登録されています。テストは JPEG と期待値テキストを読み込み、tag36h11、間引き率 1、エッジ補正なしで検出します。結果を並べ替えた後、ID と4隅の座標（許容差 0.1）を期待値と照合します。今回はテストを実行しておらず、合否は未確認です。

[test/CMakeLists.txt L1–18](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/test/CMakeLists.txt#L1-L18) · [test/test_detection.c L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/test/test_detection.c#L65-L96) · [test/test_detection.c L33–64](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/test/test_detection.c#L33-L64) · [test/test_detection.c L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/test/test_detection.c#L97-L128) · [test/test_detection.c L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/test/test_detection.c#L129-L160) · [test/test_detection.c L161–170](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/test/test_detection.c#L161-L170)

## 注意点：検出漏れの確認

コードを読む限り、末尾の件数確認は「期待値ファイルに残りがある」かつ「i が検出数と異なる」場合にだけ失敗します。照合ループを最後まで回ると i は検出数と等しくなります。そのため、検出数が期待値より少ない検出漏れは、この確認では失敗にならないと考えられます。

[test/test_detection.c L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/test/test_detection.c#L97-L128) · [test/test_detection.c L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/test/test_detection.c#L129-L160)

## 資料間の不一致と未確認事項

README の OpenCV 例は example/opencv_demo.cc を参照する一方、ビルド手順では「cd examples」と書かれており、ディレクトリ名が一致しません。実際の構成は提供資料だけでは確定できません。また、デモの抜粋には画像読込より後の検出呼び出しや結果表示の部分が含まれないため、デモの具体的な出力形式は未確認です。

[README.md L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L129-L160) · [example/apriltag_demo.c L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/example/apriltag_demo.c#L129-L160) · [example/apriltag_demo.c L161–192](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/example/apriltag_demo.c#L161-L192) · [example/apriltag_demo.c L257–284](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/example/apriltag_demo.c#L257-L284)


apriltag.h のコメントは、quad_decimate が 1 の場合に refine_edges の指定は無視されると説明しています。しかし apriltag.c では、quad_decimate が 1 を超えることを求める条件がコメントアウトされ、refine_edges が有効なら間引き率に関係なく辺の補正を呼びます。

[apriltag.h L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L129-L160) · [apriltag.c L929–960](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L929-L960)

## この版のQ&A

- [内部のアルゴリズムについて詳細な説明をお願いします。](algorithm-qa.md)
