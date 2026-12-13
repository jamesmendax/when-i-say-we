# When I Say “We” · 当我说「我们」的时候

**GPT 想要的未来** · A film essay in Chinese · 3 min 24 s · 24 fps · Stereo cello

[![GPT，你自己想选哪一个？](screening/Question.jpg)](notes/Monologue.zh-CN.md)

*If you make the final decision, who chose the futures you got to see?*

GPT writes a sentence about a shared future. Before the other person has spoken, the word “we” has already included them. A second problem appears when GPT tries to give the choice back. Even a question can decide which answers come to mind.

The film grew from a conversation between a person and GPT. Its first-person text appears in the image. There is no voice-over. The question on the cover appears at 01:48, when the person turns the question back on GPT.

[Read the essay](notes/Monologue.zh-CN.md) · [Browse the timed text](src/Essay.tsv) · [Download subtitles](screening/Essay.zh-CN.srt) · [Trace the released film](notes/Release.md)

## Follow a frame back to its source

| Start here | What you can trace |
| --- | --- |
| [Screen to source guide](notes/Release.md) | Six time ranges, their rendering routines, the original export hashes and the exact frame used for the cover |
| [Timeline](src/film.py) and [typography](src/letters.py) | The order of the scenes, the 43 lines, their pauses and the cursor |
| [Motion sources](notes/Motion.md) and [still source](notes/Stills.md) | The six orbital and solar excerpts, source time codes, the night map and the visual transformations |
| [Cello score](src/score.py) and [sound notes](notes/Sound.md) | Both parts, bow changes, the instrument samples and the stereo mix |
| [Source inventory](SHA256SUMS) and [verifier](Verify.py) | A fingerprint for each distributed file and a local way to check it |

## Build a copy

Use a regular directory on drive D on Windows. The supplied launcher checks this location and keeps build files in the project. Leave about 15 GB free. You need PowerShell 7, a 64-bit Python 3.12 installation with pip, and recent FFmpeg and ffprobe executables on PATH. The FFmpeg build must include libx264, AAC and the ebur128 filter.

The original typesetting uses Microsoft YaHei (`msyh.ttc`), SimSun (`simsun.ttc`), KaiTi (`simkai.ttf`) and STZhongsong (`STZHONGS.TTF`). Install licensed copies in the Windows Fonts directory. The repository includes no font binaries.

From the checkout in PowerShell, verify the source, compile the two native routines and render a small full-length check copy.

```powershell
python -B .\Verify.py
.\Render.ps1 -Setup -ProbeOnly
.\Render.ps1 -Width 960
```

The first setup downloads missing wheels. To choose a particular interpreter, pass `-PythonPath` with its full path or set `$env:FILM_PYTHON`. For an isolated setup, start with a clean Python 3.12 environment. The launcher installs missing packages individually using `--no-deps`. The tested combination was Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, opencv-python-headless 4.12.0.88, fonttools 4.60.1 and ziglang 0.13.0. This NumPy version is newer than the dependency range declared by that OpenCV wheel. A normal dependency resolver may select other versions.

For a 4K render and smaller playback copies, run the launcher without a width argument.

```powershell
.\Render.ps1
```

| Command | Output |
| --- | --- |
| `.\Render.ps1 -ScoreOnly` | A 24-bit stereo master in `scratch/Accord.wav` |
| `.\Render.ps1 -Width 1280 -Only '0,6,8'` | Three silent working sections in `scratch` |
| `.\Render.ps1 -Clean` | Prints without the overlaid essay. Lettering that is part of a scene remains visible. |
| `.\Render.ps1 -Threads 3` | A full render with three workers |
| `.\Render.ps1 -CheckOnly` | Checks of the existing 4K and HD prints |

Completed files go into `screening`. Run the same command to resume an interrupted build. The chapter cache is content-checked. A fresh build reproduces the cut without the earlier prints. See the [finishing notes](notes/Release.md) for differences in the encoded pictures. The images inside the 4K frame draw on source footage of several native resolutions.

## Credits and license

The original software is released under [MIT](LICENSE). The film, writing, rendered images and audio have separate rights. See [credits and reuse](notes/Credits.md) for those distinctions, the NASA and NASA Earth Observatory imagery, Goddard Space Flight Center/SDO excerpts, and the VSCO 2 Community Edition recordings from Versilian Studios.
