# 色栅台

色栅台是一个浏览器 SDR 视频信号校样工位。它读取 8 位 C444 Y4M，比较 BT.601 / BT.709 和演播 / 全幅量程的信号解释，提供亮度示波、越界标记、像素探针、区间扫描及可复核的 Y4M 交接包。

## 启动

需要 Python 3.11+ 和支持 JavaScript 模块的浏览器。服务仅使用 Python 标准库。

```bash
python3 -m chromarail serve --port 8754
```

浏览器打开 `http://127.0.0.1:8754`。首次自动载入「铜光校准条」。也可选择其他内置图卡或上传 Y4M。用顶部的档位确定源和目标解释，在双联画面点击取样，或在下方输入矩形选区。设置起格和不包含在内的止格后，可以扫描并点选异常帧，也可以生成交接包。另一工位上传 ZIP 可独立复核。

素材、解释与已经生成的交接包保存在 `.chromarail-data/`。可用 `--data 路径` 指定另一个工作目录。单素材限制为 320×180、240 格、1–60 格/秒，支持逐行、方形像素、8 位 C444。仅输入和输出视频信号，无需额外编解码器。格式、色彩语义与接口见 [项目规范](PROJECT_SPEC.md)。

## 本地核验

```bash
python3 -m compileall -q chromarail
python3 -m chromarail walkthrough scope
python3 -m chromarail walkthrough scan
python3 -m chromarail walkthrough receipt
```

完整流程名见 `.project-runtime.json`。核验用临时目录和真实 HTTP 端点运行内置素材，覆盖正常与拒收路径。测试套件暂缓。
