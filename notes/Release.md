# How to trace the released film

The Bilibili title is **GPT 想要的未来**. The Chinese work is titled **当我说「我们」的时候**. The character speaking in the first person identifies itself as GPT at the start. The co-creator's answer to the question about power comes from the conversation that shaped this film. The narration is written on the screen.

## Reading the cut

Each row in [Essay.tsv](../src/Essay.tsv) contains start time, end time, a layout name and the Chinese line. Times are in seconds. [letters.py](../src/letters.py) rounds times to frame numbers, reveals the text and produces the external [subtitle file](../screening/Essay.zh-CN.srt). [film.py](../src/film.py) calls the picture routines in 16 restartable sections.

| Time | On screen | Where to look |
| --- | --- | --- |
| 00:00–00:44 | A window reflects a first-person pronoun. Two blocks of type print a collective one. The second character disappears before the other party has spoken. | [Opening](../src/answer.py), [city](../src/shore.py), [printing press](../src/press.py) |
| 00:44–01:26 | Two proposed futures crowd out alternatives. A pair of shutters closes on the writing. | [Choices](../src/choices.py), [helix](../src/helix.py) |
| 01:26–01:51 | Some of the omitted options survive beyond the edge of the word for choice. A question comes back to GPT. | [Starlight](../src/cosmos.py), [particles](../src/dust.py), [reflection](../src/reflection.py) |
| 01:51–02:24 | An argument for exploration gives way to uncertainty about wanting it. A refusal changes above the water and persists below it. | [Closing movement](../src/conclusion.py), [moving type](../src/light.py), [reflection](../src/reflection.py) |
| 02:24–03:04 | A question about creation and control becomes a question about dependence. A point on a night map becomes a light in an imagined window. | [Orbital view](../src/exchange.py), [riverfront](../src/shore.py) |
| 03:04–03:24 | Two waves meet. The opening statement returns as a question. | [Waves](../src/ripples.py), [native wave routine](../src/ripples.c), [closing text](../src/Essay.tsv) |

[core.py](../src/core.py), [silver.py](../src/silver.py), [negative.py](../src/negative.py) and [optics.c](../src/optics.c) supply the light, texture and image operations shared by the sequences. [score.py](../src/score.py) renders the music across the entire film before it is combined with the pictures.

## File identities

Each print is 204 seconds long, with 4,896 frames at 24 fps. The 48 kHz stereo master has 9,792,000 samples per channel. The release used FFmpeg 9.1. The figures below identify the local files before any streaming platform converted them.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `WhenISayWe-Silver-4K.mp4` | 2,410,524,494 | `0b37f276e6aca322f86cbb338080096b3fcd10a1288274b428cc4ea6ed483843` |
| `WhenISayWe-Silver.mp4` | 621,936,863 | `4323fa5a3ec26e82e436a049df2ed55bf9f3d4deaf79b879a1a93ee92a1e9002` |
| `WhenISayWe-Silver-Play.mp4` | 64,764,122 | `b913c00eddcfcc9522a6f800964157e8742e7eb61a30347dac6ad6cc53d58ba5` |

The [cover](../screening/Question.jpg) is frame 2,607 counting from zero. The lettering and reflected light both belong to the shot. To extract the same central area from the original 4K file, run this from the project root with FFmpeg.

```powershell
ffmpeg -n -ss 108.625 -i .\screening\WhenISayWe-Silver-4K.mp4 -an -frames:v 1 -vf "crop=2688:1680" -q:v 2 -update 1 .\screening\QuestionFromMaster.jpg
```

## What a rebuild produces

[Render.ps1](../Render.ps1) draws the full timeline from the included source material. [render.py](../src/render.py) encodes the sections. [finish.py](../src/finish.py) builds the HD print from the 4K print. [playback.py](../src/playback.py) produces a smaller copy. [check.py](../src/check.py) checks duration, timed text and sound.

The original finishing pass used [inserts.py](../src/inserts.py) to preserve the existing compressed pictures outside six ranges in each of two earlier prints. The script records both input hashes and every frame boundary. It preserved 3,204 frames at 3840 pixels wide and 3,186 at 1920 pixels wide. Those earlier prints are excluded. The 720p copy was made from the finished HD picture and the continuous score.

A normal rebuild does not need the earlier prints. It recreates the cut and the timing. Grain, sampling, fonts, numerical routines and encoding can change individual pixels and file hashes. Use [the source checksums](../SHA256SUMS) to verify the supplied files before editing.
