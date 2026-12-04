Result: FIX

Scores: picture 6/10, story 8/10, sound 6/10

QA (qa/qa_report.json): 2 hard failures.
- facts verified with sources: FAIL (4 facts still marked "corrected")
- voice on top while speaking: FAIL (background peaks 6.6 dB under the voice, need 7+)
- Passing: length 9.1 min, loudness -15.3 LUFS, Whisper hears 98% of the script, no blank scenes.

What works: the cold open is the payoff ("we beg the ants to come back"). The promise lands before 30 s, every chapter has a real
number, and the side board always matches the chapter. The open loops pay off (sandwich in step 8, the "somebody does the
math" setup paying off in step 6, Kevin reaching Antarctica). The kicker reframes the whole war. The doodle style matches ep001.
Strong images: the scoreboard flip 4:0 to 5:1, the peace treaty, the ants carrying the pen away, the clock with "humans: < 5 min".

## Fixes (director)

1. facts (script.json, Fact Checker): "weaver ant 100x", "driver ants over 20 million", "Dracula ants up to 90 m/s" and
   "Argentine supercolony thousands of km" have status "corrected". The voice and screen already use the corrected
   wording. Re-open each source, confirm the line matches, and set status to "verified" (keep the notes).

2. sound (scenes.py): the loudest effect during speech comes from stamp thuds stacking on other hits at 98.7 s (lift:
   UPSIDE DOWN thud + a second "pop" + whoosh), 379.9 s (piles: NOBODY WANTS IT thud 0.5 s after the sandwich "splat") and
   416.0 s (kwave: NONE STOP thud). Fix: add an sfx parameter to st(): `def st(c, s, x, y, size=90, at=0.0, ang=-6, sfx="thud")`
   and pass it to stamp(). Use sfx="pop" for UPSIDE DOWN, NOBODY WANTS IT and NONE STOP. Fix item 3 too, which removes the
   second pop. Re-mix, then re-run QA until the gap is 7+ dB.

3. lift (scenes.py lift()), at 97 to 99 s: after the flip, "100× its own weight" jumps to y=90 and prints on top of the
   "weaver ant" title (y=80), so both are unreadable. Because pop() is keyed by y, it also fires a second pop sound. The
   ×100 block hangs about 45 px below the end of the string, so the ant isn't holding it. The pre-flip "photo" icon (a
   white box with a grey circle) doesn't read as a camera. Fix: keep the red label at one fixed spot for the whole scene
   (for example y=190), or stop drawing "weaver ant" once f >= 1. After the flip, place the block so its top touches the
   string end (about y=435). Draw a real camera (body, lens, flash bump) or cut it.

4. beg (scenes.py _beg(), crowd == 1), at 459.6 to 463.6 s: the two-row crowd turns into a pile-up. The front-row heads sit
   on the back row's ground line "gr2" and overlap the back-row bodies, and the signs crowd each other. This is the payoff
   of the cold open, so it should read as cleanly as the cold open. Fix: remove "gr2" and stagger the rows so no head
   overlaps a body (back row y=600, k=0.5, x=130/330/530; front row y=900, k=0.8, x=40/250/460). Or reuse the crowd-0
   layout and keep "year 100" plus the COME BACK! stamp.

5. lunch (scenes.py lunch(), also check karrive()), at 526 to 530.7 s: Kevin's million-year beard is a white cone that
   runs the full length of his torso, so he reads as a cone-shaped body. His shins also sink into the ice block. This is
   the setup for the final reveal, so the picture needs to be clean. Fix: make the beard shorter, light grey, with 3 or 4
   strand lines (it reads instantly as a beard). End the ice as a ledge left of the lunchbox, with Kevin's legs hanging
   over the edge. Or keep his shins on the surface (feet at y=700).

6. kicker (scenes.py kicker()), at 536 to 538.4 s: "JUST LETTING US STAY" sits at y=960. The stage bottom cuts off its
   outline, and the letters sit over swarming ants and rays. This is the last line of the story. Fix: put the stamp at
   y=880 (or size 70), raise big_ant to cy=620, and skip the Wander ants inside the stamp band so the words sit on white.

7. dirt (scenes.py dirt()), at 393 to 396.5 s: "NOBODY PICKS THEM UP" at y=940 has its bottom cut off and covers the last
   row of shovels. Fix: stamp at y=870 and draw only 4 shovel rows (range(32)).

8. comments (script.json line "comments" + scenes.py comments()): the real comment on ep001 (comments.json) is one viewer:
   "No, we don't win if we sat on them. We lose 2-1". The voice says "A few of you", and the card puts "we'd lose this one"
   in quotation marks, but nobody wrote those words. Fix: change the line to "One of you told us in the comments we'd lose
   this one. We checked again. Still five to one. Please sit." Change the card text to the viewer's real words
   `"we lose 2-1"` (no username). Re-voice this one line only.

9. polish (optional, not blocking): the counters land 1 to 2 s after the voice says the number. At 42 s the screen shows
   11 quadrillion while he says "twenty quadrillion". It's 18.7M at "twenty million" (192 s), 7,345 at "fourteen thousand"
   (217 s) and 94M at "a hundred million" (486 s). Fix: use dur of about 1.0 s on these counter() calls, or start them at
   the line start, so the final number is on screen when it's spoken.

Tooling note (Studio, not the director): tools/qa_check.py crashes in the Whisper step with
`TypeError: open() got an unexpected keyword argument 'metadata_errors'`. The installed PyAV version doesn't accept the
argument that faster-whisper passes. This QA run used a wrapper that removes that one argument. Pin matching av and
faster-whisper versions.
