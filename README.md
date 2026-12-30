# Deep-Learning-Based-Weapon-Detection-Using-Drones
## YOLO11 screen review

[Arabic training guide](rescue-review/docs/GUNS_YOLO11_AR.md) · [Combined checkpoint](rescue-review/runs/guns_all/weights/best.pt) · [Test counts](rescue-review/runs/guns_all/screen_threshold.json) · [Training curves](rescue-review/runs/guns_all/results.svg)

The Windows preview processes the primary display locally while the window is open. It uses the NVIDIA GPU and a single firearm class. Press Esc in the preview to stop. From the repository root with uv installed, run

~~~powershell
Set-Location rescue-review
uv venv --python 3.10 .venv-train
uv pip install --python .venv-train/Scripts/python.exe --torch-backend=auto torch torchvision -r requirements.txt
./ScreenReviewAll.cmd
~~~

The three checkpoints include the Ultralytics AGPL-3.0 license notice. Raw datasets and screen captures are excluded. At confidence 0.35 and IoU 0.50, the combined model found 1,596 of 2,429 annotated objects across 1,981 held-out images, with 208 false positives. On the original subset it found 167 objects versus 173 for the original model. These measurements cover still images. They do not establish performance on a live desktop or aerial video.

## DroneSafe Studio 0.2

[خارطة الطريق العربية وقرار بدء التدريب](ROADMAP.md)

Automated car-count smoke test on Windows with uv and curl installed: `.\Run-Traffic.ps1`. The script prepares Python and runs YOLOX-S on [COCO128](https://docs.ultralytics.com/datasets/detect/coco128/). This also runs the separate parking experiment below. Once provisioned, the MCP tool `traffic_baseline` repeats the COCO check by default. Set `trainParking: true` to run both. Generated reports are overwritten on rerun. No game capture or scheduled background tasks. Set TEST_TRAFFIC=1 for the optional MCP integration test.

Local Windows telemetry bridge for VODKA. It uses MCP over stdio and reads launch summaries, process statistics and GPU counters. It has no in-game control, image capture, trained model or remote API. Dashboard and MCP recordings share runs/. Your MCP client may include tool responses in its conversation.

### Local dashboard

After installing dependencies, run `npm.cmd run dashboard` from this folder and open http://127.0.0.1:4317. No MCP approval is needed for this dashboard. It binds only to IPv4 loopback. Stop it with Ctrl+C.

Choose الجهاز for host monitoring or VODKA to end sampling when the game closes. Both show system-wide GPU and memory usage. FPS comes from the game window when available. Select two recordings in order to compare the second against the first. JSON export includes selected summaries or all displayed summaries if none are selected. Raw data stays in runs/.

### Quick start

Use Node.js 22+ and PowerShell from the repository root.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd test
npm.cmd run status
.\Start-Studio.ps1
```

The last command starts Codex CLI with this server for that session. In Claude Code, open this project and review the dronesafe project server when prompted. For a fresh checkout without a local .mcp.json, run the following once.

```powershell
claude mcp add --scope local dronesafe -- node "$PWD\server.js"
```

### Tools

| Tool | Result |
|---|---|
| simulator_status | VODKA processes, reported window FPS if available, working sets, free system RAM and host-wide NVIDIA metrics |
| session_settings | Build, resolution, target FPS, upscaler, frame generation and LarpFPV load marker from the first 64 KiB of each matching log |
| record_run | Label and 1–20 seconds requested. Saves timestamped JSON samples at roughly one-second intervals. Default game mode stops when VODKA closes. Set mode to host to keep sampling. |
| recent_runs | Last 20 summaries, newest first |

Try asking the client to record 10 seconds under the label baseline and compare it with the previous run. Compare the same scene and settings. Window FPS samples are approximate. Missing data stays null. A configured FPS target is not a measurement. Logs may reflect previous launches and are never attributed to a live process.

Set DRONESAFE_LOG_DIR to override C:\gta 6\Launcher\DroneTest and DRONESAFE_RUN_DIR to override runs/. Supported files include session.log, session-YYYYMMDD-HHMMSS.log and fpv-session.log. The bridge does not launch or alter the game.

## Automated parking experiment

The script parking.py uses NumPy and OpenCV on the CPU. Each 2D scene has three rows of eight known spaces. Generated colors, shadows, occupancy and noise vary. The split values in runs/parking/summary.json are [first seed, scene count]. Training, validation and test use different seeds from the same renderer. A ridge classifier predicts occupancy from centered grayscale features. Validation selects the penalty by mean absolute car-count error. The baseline always predicts the median training count. Test results are in runs/parking/counts.csv. The saved occupancy.npy weights require the same grid and preprocessing. This does not train YOLOX or establish accuracy in a game or on real footage.

## Offline vision check

Run from this repository in PowerShell. The model is [YOLOX-S from OpenCV Zoo](https://huggingface.co/opencv/object_detection_yolox). No training is performed. The script checks the model hash against the [Git LFS pointer](https://github.com/opencv/opencv_zoo/blob/main/models/object_detection_yolox/object_detection_yolox_2022nov.onnx) before loading it.

```powershell
uv venv --python 3.10 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements-vision.txt
New-Item -ItemType Directory -Force models
curl.exe -fL https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/object_detection_yolox/object_detection_yolox_2022nov.onnx -o models\yolox.onnx
.\.venv\Scripts\python.exe vision.py "C:\path\to\game.png"
```

The local CPU check reports counts only for the first 14 COCO categories, including vehicles, pedestrians and street furniture. It reads a single image and does not access the game, its NPC state, or any camera controls. A person prediction carries no information about intent, behavior or inventory. One menu-obscured screenshot is insufficient for measuring accuracy.

### Simulation references

- [DeepGTAV](https://github.com/David0tt/DeepGTAV) uses GTA V for synthetic data research. Compatibility with the local Legacy installation is untested. It does not demonstrate GTA VI support.
- [CARLA](https://carla.readthedocs.io/en/latest/core_actors/) exposes actors and camera transforms in a traffic simulator. World Z and height above ground differ on uneven roads.
- [AI2-THOR](https://github.com/allenai/ai2thor) supports visual AI in interactive scenes. It is a reference for repeatable experiments in a separate simulator.

For an offline traffic evaluation, use the same parked cars and scene across views. Record the camera position, orientation, field of view and resolution separately. Compare predicted vehicle counts against manually verified counts. Keep separate locations for testing. Game scripts determine staged actions. A still-image detector cannot establish why an actor moved.
