# AprilTag v3.4.5 の図解

[AprilTagの設定](../../apriltag.json)を使ってClaudeで生成した概要とQ&Aから、図とその出典を抜粋しました。

## デモの初期化と画像の読み込み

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

## 検出器・ファミリー・検出結果の構造体

```mermaid
classDiagram
    class N1["apriltag_detector_t"]
    class N2["apriltag_family_t"]
    class N3["apriltag_detection_t"]
    N1 o-- N2 : tag_families
    N3 --> N2 : family
```

[apriltag_quad_thresh.c L1785–1816](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag_quad_thresh.c#L1785-L1816) · [apriltag.h L193–224](https://github.com/AprilRobotics/apriltag/blob/94be783968e5091bcc9972c72c84fd63efce2935/apriltag.h#L193-L224)
