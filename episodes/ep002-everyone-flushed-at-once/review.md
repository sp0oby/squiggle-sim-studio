Result: PASS

Scores: picture 8/10, story 8/10, sound 7/10

QA re-run (tools/qa_check.py, patched): all 8 hard checks pass. Length 62.9 s, 9/9 facts verified with URLs, background 7.5 dB under the voice (need 7+), loudest effect -21.9 dB vs voice -23.2 dB, -15.3 LUFS, Whisper match 96%, no blank scenes.

Every fix from the last review landed. I checked the QA frames plus my own frames at 2.3, 8.8, 34.0, 34.8, 56.5, 57.5, 58.8 and 60.2 s:
- hook: all three lines stay inside the stage during the push-in.
- count: the counter is rolling by 8.8 s under a grid of toilets, so the middle is no longer empty.
- hammer: the title is clear of the hammer. "PIPES: ANGRY" stamp, then a big centered BANG! burst with a camera punch on "bang". The punchline reads.
- kicker: "except kevin." sits inside the safe area, the duplicate arrow label is gone, and "STILL SOAPY." is stamped on the tub. Kevin's face and suds stay visible.
- facts: the calculation and utility facts are now verified with URLs.

Story: hook in line 1, a real number (6 L x 8.2 billion) in line 2, then it escalates from Niagara to Kevin to water hammer. The real Edmonton hockey twist lands, and the "Still soapy" kicker calls back to the Kevin beat. Varied against ep001.

Optional polish next time (not blocking):
1. hammer: at the 34.8 s camera punch, the bottom of "hammer" touches the left pipe loop. Nudge the title up about 20 px.
2. sound: the gap of 7.5 dB only just clears the line, and loudness is -15.3 vs a -14 target. Next episode, start the music bed about 1 dB lower and master closer to -14.
