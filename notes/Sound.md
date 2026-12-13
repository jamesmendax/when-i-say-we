# Sound in When I Say We

Two quiet cello parts overlap. The lower part carries each change of harmony across the cut. The other usually enters after a sentence has begun. The recording keeps its own dynamics within the long bowed notes. There is no piano, percussion, synthetic oscillator, typewriter, mechanical sound, traffic, page turn, surf or speech.

The cue softens under the question at 1:46, the deletion of a character at 2:19, the exchange on control and the final question. The level of the mix assumes a listener reading the words in a quiet place. In a noisy room, a few passages can be hard to hear. No sound is needed to follow the argument.

## Source

The performance samples are the soft sustained vibrato layer of [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) from Versilian Studios. The [cello section](https://github.com/sgossner/VSCO-2-CE/tree/master/Strings/Cello%20Section/susvib) was recorded for the library by Sam Gossner and Simon Dalzell with sample cutting by Elan Hickler / Soundemote. The project includes a [local copy of the license](../assets/audio/VSCO-License.txt). See the [publisher’s release](https://versilian-studios.com/vsco-community/) and [source license](https://github.com/sgossner/VSCO-2-CE/blob/master/LICENSE).

The eight FLAC files in `assets/audio` contain excerpts at 48 kHz. E1, G1, B1, D2, F2, A2, C3 and E3 in the source names correspond to MIDI notes 40, 43, 47, 50, 53, 57, 60 and 64 in the [published pitch map](https://github.com/sgossner/VSCO-2-CE/blob/SFZ/CelloEnsSusVib.sfz). The arrangement, phrase timing, gain curves, overlapping sustains and stereo treatment were made for this film.

## Playback and rebuilding

`src/score.py` contains the two parts and their gain curve in seconds. Each sustain draws on the pitched portion of one bow, with a long internal crossfade if needed. The filter softens the upper partials. Reflections are derived only from these recordings. The mix is independent of the rendering sections and joins the picture in one pass.

Run `.\Render.ps1 -ScoreOnly` from the project folder for `scratch/Accord.wav`. The print master contains 9,792,000 stereo sample frames at 48 kHz, 24 bits per sample. Its measured integrated loudness is −35.0 LUFS, loudness range 5.5 LU and true peak −19.8 dBTP. The final film files use AAC. Their decoded sound is measured independently against this master.
