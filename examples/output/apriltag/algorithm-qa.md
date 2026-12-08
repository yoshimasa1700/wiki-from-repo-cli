# 内部のアルゴリズムについて詳細な説明をお願いします。
<!-- wiki-ledger-settings: 60964721bfd9b249c46303eff9264da80b29471704b6bd8952086a16a5ad09ed -->

対象版 `94be783968e5091bcc9972c72c84fd63efce2935`

## 全体像と確認できる範囲

確認できる内部処理は、四角形の候補検出、辺の補正、ペイロードの復号に関わる部品です。四角形検出は apriltag_quad_thresh が担い、quad_decimate で低解像度化した画像でも実行できます。ペイロードの復号はフル解像度で行われます。ただし、今回の抜粋には apriltag_detector_detect の本体がありません。そのため、段階全体の呼び出し順や重複検出の扱いは確認できません。以下は、抜粋で確認できる部分ごとの説明です。

[apriltag.h L257–276](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L257-L276) · [apriltag.h L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L129-L160) · [apriltag.c L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L65-L96)

## 前処理の調整と座標表現

quad_decimate を上げると速くなりますが、姿勢の精度、検出率、検出距離が犠牲になります。quad_sigma は四角形検出に使う画像へのガウシアンぼかしの標準偏差（画素単位）で、ノイズの多い画像では 0.8 などの非ゼロ値が有効とされています。四角形検出内部の点 pt は、座標を実際の値の2倍で保持し、勾配 gx・gy と slope も持ちます。小数部1ビットの16ビット固定小数点表現を使うため、画像の幅と高さは 32768 未満に制限されます。

[README.md L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L129-L160) · [apriltag.h L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L129-L160) · [apriltag_quad_thresh.c L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L65-L96) · [apriltag_quad_thresh.c L1–32](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1-L32)

## 二値化と連結成分のラベリング

連結成分の処理には union-find が使われます。do_unionfind_line2 は1行分の画素を左から走査し、値が 127 の画素は飛ばします。それ以外の画素では左隣との結合処理を行います。コメントは8連結を示しており、周囲の画素値に応じて追加の処理を条件分岐しています。結合マクロの中身と残りの分岐は抜粋にありません。また、最小値・最大値画像、ぼかし、しきい値処理用のタスク構造体がありますが、二値化の具体的な計算方法は確認できません。

```mermaid
flowchart TD
    N1["行の次の画素"]
    N2["値が127か"]
    N3["スキップ"]
    N4["左隣との結合処理"]
    N5["周囲の値に応じた分岐"]
    N1 --> N2
    N2 -->|"はい"| N3
    N2 -->|"いいえ"| N4
    N4 --> N5
```

[apriltag_quad_thresh.c L993–1024](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L993-L1024) · [apriltag_quad_thresh.c L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L97-L128) · [apriltag_quad_thresh.c L33–64](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L33-L64)

## クラスタ化と四角形の当てはめ

クラスタは zarray として扱われます。64ビットの id、クラスタ、次要素へのポインタを持つ構造体と、ハッシュ関数 u64hash_2 が定義されています。四角形当てはめ用の quad_task はクラスタの添字範囲 \[cidx0, cidx1) を持つため、範囲ごとに分割して処理する設計と読み取れます。当てはめの後は union-find とクラスタを破棄し、四角形の配列を返します。実際の直線当てはめや角の選択を行うコードは、抜粋にありません。

```mermaid
flowchart TD
    N1["クラスタ群"]
    N2["四角形の当てはめ"]
    N3["作業データの破棄"]
    N4["quadsを返却"]
    N1 --> N2
    N2 --> N3
    N3 --> N4
```

[apriltag_quad_thresh.c L33–64](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L33-L64) · [apriltag_quad_thresh.c L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L65-L96) · [apriltag_quad_thresh.c L1977–2002](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1977-L2002)

## 候補を絞り込むパラメータ

四角形検出には次の設定項目があります。min_cluster_pixels は画素数が少なすぎる候補を棄却します。max_nmaxima はクラスタを四角形に分割する際に検討する角候補の数です。critical_rad は辺の組の角度が直線に近い四角形を棄却します。max_line_fit_mse は輪郭への直線当てはめで許す平均二乗誤差の上限で、高コストな復号の前に候補を落とせます。min_white_black_diff は白モデルが黒モデルより明るくなければならない差の下限です。deglitch は非常にノイズの多い画像向けの、二値化画像の除去処理の指定です。

[apriltag.h L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L65-L96) · [apriltag.h L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L97-L128)

## 辺の補正（refine_edges）

refine_edges は四角形の4辺を順に処理します。まず現在の端点から辺の単位法線を求め、境界が反転したタグ（reversed_border）では法線の向きを逆にします。次に、元の直線の近くで勾配の大きい点をサンプリングし、新しい直線を当てはめます。サンプル数は 16 と「辺の長さ÷8」の大きい方で、大きなタグほど多くなります。ヘッダでは、間引きを使う場合に初期推定を改善する低コストな処理とされ、quad_decimate が 1 なら無視されると説明されています。直線当てはめ後の角の再計算は、抜粋では確認できません。

```mermaid
flowchart TD
    N1["辺を選ぶ"]
    N2["法線を計算"]
    N3["反転境界なら法線を反転"]
    N4["勾配の強い点をサンプリング"]
    N5["新しい直線を当てはめ"]
    N1 --> N2
    N2 --> N3
    N3 --> N4
    N4 --> N5
```

[apriltag.c L737–768](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L737-L768) · [apriltag.h L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L129-L160)

## 座標変換と明るさモデル

各四角形は4隅のほかに、行列 H と Hinv を持ちます。H はタグ座標（黒の角が \[-1,1\]）から画素座標への変換、Hinv はその逆です。明るさについては graymodel が intensity(x,y) = C0·x + C1·y + C2 という平面を回帰します。サンプルを追加するたびに J'J と J'gray を累積し、3×3の対称方程式を解いて係数を求め、任意の位置の値を補間します。これは照明の傾きを表せる形のモデルです。復号側の関数の末尾では、白と黒それぞれの平均スコアの小さい方を返しています。

```mermaid
flowchart TD
    N1["サンプル追加"]
    N2["J#39;JとJ#39;grayを累積"]
    N3["3#215;3方程式を解く"]
    N4["明るさを補間"]
    N1 --> N2
    N2 --> N3
    N3 --> N4
```

[apriltag.h L33–64](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L33-L64) · [apriltag.c L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L65-L96) · [apriltag.c L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L97-L128) · [apriltag.c L737–768](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L737-L768)

## 符号の復号と誤り訂正

タグファミリは、符号の一覧 codes、ビット数 nbits、各ビットの位置 bit_x・bit_y、符号間の最小ハミング距離 h を持ちます。impl には、復号を高速化するための前処理データを置けます。quick_decode の各エントリは、照会した符号、タグID、訂正した誤りビット数、回転数（0〜3）を保持し、復号関数の中で quick_decode_codeword が呼ばれます。許容誤りビット数は apriltag_detector_add_family_bits で指定します。デモは範囲外（EINVAL）とデコーダのメモリ不足（ENOMEM）を扱い、後者では値を下げるか別のファミリを選ぶよう促します。検索表の構築方法と照合手順は抜粋にありません。

[apriltag.h L65–96](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L65-L96) · [apriltag.c L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L97-L128) · [apriltag.c L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L129-L160) · [apriltag.c L737–768](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L737-L768) · [example/apriltag_demo.c L97–128](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/example/apriltag_demo.c#L97-L128)

## 回転の扱い

rotate90 は、符号を表すビット列を4分の1ずつ巡回させて、90度回転した並びを作ります。ビット数を4で割った余りが 1 の場合は、中央の画素にあたる1ビットを別扱いにします。最後に nbits の範囲でマスクします。この関数を復号のどこで何回呼ぶかは、抜粋では確認できません。

[apriltag.c L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L129-L160)

## 並列処理とシャープ化

検出器の nthreads でスレッド数を指定します。ヘッダには1スレッドあたりのタスク数の目標値 10 が定義されています。復号用の quad_decode_task は、担当する添字範囲、四角形の配列、画像、検出結果の配列などを持ちます。復号画像には decode_sharpening によるシャープ化の量も指定でき、既定値は 0.25 です。小さなタグの復号に役立つ場合がありますが、特殊な照明や暗所では効果が一定しません。シャープ化の計算式は確認できません。

[apriltag.h L129–160](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L129-L160) · [apriltag.h L33–64](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L33-L64) · [apriltag.c L385–416](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.c#L385-L416)

## 未確認の事項と追加で必要な資料

姿勢推定については、estimate_tag_pose に検出結果、タグ寸法、カメラ内部パラメータを渡す使い方は確認できますが、内部の計算方法は確認できません。より詳しく追うには、apriltag.c の apriltag_detector_detect と復号関数・検索表の構築部分、apriltag_quad_thresh.c の二値化・クラスタ生成・直線当てはめ部分、apriltag_pose.c にあたる姿勢推定の実装が必要です。README によれば、debug=1 で実行するとパイプライン各段のデバッグ画像が生成されるため、実際の段階を観察する手がかりになります。

[README.md L161–189](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/README.md#L161-L189)
