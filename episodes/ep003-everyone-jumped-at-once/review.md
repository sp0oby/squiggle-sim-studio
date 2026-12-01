Result: FIX

Scores: picture 7/10, story 7/10, sound 7/10

Hard check failing: length is 57.9 s (need 61 to 70). Everything else passes (facts 8/8 verified, voice on top 7.6 dB with 7 needed, loudest effect under the voice, -15.4 LUFS, voice matches the script at 95%, no blank scenes).

What works: the hook stamp "JUMPED" pops with a crowd hopping under it. 8.2 billion and 400 Mt come early and the 70 pyramids "GOING UP" make them concrete. The atom under the magnifying glass ("< 1/1000 of one atom") is a clear focal point. The 1 vs 17 sun bar chart is honest and easy to read. The bored "meh." Earth and Kevin's late solo jump in a library (books falling, "ALONE.", "SHHH!") make a good deadpan kicker. The facts check out: 8.2e9 people, about 49 kg average gives about 400 Mt, about 68 pyramids, 4e11/5.97e24 x 0.3-0.5 m gives about 1/3000 to 1/5000 of an atom, about 1e12 J against 1.74e17 W x 1e-4 s = 1.7e13 J. The style matches ep001.

Fixes:

1. length (script.json): add about 15 to 20 spoken words to reach 63 to 66 s. Any new number needs a verified fact entry. Suggestions that add no new facts:
   - push: "Then everyone kicks off at once. Four hundred million tonnes of people shove the planet, and Earth moves less than a thousandth of the width of one atom." (+10 words, sets up the atom payoff)
   - kevin: end with a real kicker after "In a library.": "Final score: Earth, zero damage. Kevin, banned for life." (+9 words). Animate it with a "BANNED" stamp and the librarian pointing at the door.
   Re-render and re-run qa_check. Confirm 61 to 70 s.

2. alarm (scenes.py, the night-side push-in before "set"): the camera zooms to 1.9x, so the globe runs off the right edge. "day" and the "PROBLEM #1" stamp leave the frame. The 26 yellow sparkles pile on top of the white "night" label, which becomes hard to read (see qa/frame_alarm.png). The sparkles also read as stars, not alarms. Fix:
   - cap the zoom at about 1.3 with focus near (470, 560) so the whole night half and the stamp stay in frame
   - draw the "night" label after the sparkles, or keep sparkles out of a box around it
   - replace the sparkles with tiny ringing alarm-clock doodles (or "!" marks) so "billions set an alarm" reads visually

3. kevin (scenes.py, `pop(c, "1 second late", 540, 140, 90, ...)`): the red text is about 520 px wide and overlaps the tops of both bookshelves (shelves span x 60-330 and 750-1020 from y 130). Move it above the shelves (y about 70) or size it with fit("1 second late", 380, 90) so it sits in the gap.

4. land (scenes.py, the bar-chart half): the "17 trillion J" label at (730, 370) collides with the moving sunbeam lines and touches the bar top at y 420. Move the label above the beams' end point (y about 340), or stop the beams at x 600 so they hit the bar's left side. The "every 0.0001 s" pop at (690, 135) also shares the top band with the sun's rays. Check that the rays (r + 55 around (190, 190)) don't reach it.

5. thumbnail (renders/thumbnail.jpg): the red stamp "EARTH BARELY NOTICES" is clipped at the right edge (the final S and the stamp border are cut) and covers Kevin's mouth. Shorten it to "EARTH: MEH." or shrink it to fit inside x 220-1040. Optionally match the Earth's face to it ("bored" instead of "panic") so the stamp and picture tell the same joke.

6. count (scenes.py, optional polish): while the counters roll, the lower 60% of the stage is empty (see qa/frame_count.png). Bring in the crowd standing on a giant bathroom scale, or start the pyramids faint early, so there is a focal point under the numbers.

7. variety (schedule/package): ep002 "everyone flushed at once" uses the same "all 8 billion of us do X at once" premise, the same 8.2 billion counter, and nearly the same hook shape ("What if all eight billion people on Earth..." vs "What if every human on Earth..."). Do not publish ep003 directly after ep002. Slot it after ep004 or ep005. Reword the hook opener so the two don't sound templated, for example "Everybody on Earth. One countdown. One jump. What happens?" with the question asked plainly at the end of the line.

Story notes (no action needed for PASS, but worth knowing): every beat lands on "it's tiny", so the chain de-escalates on purpose. The twist ("it cancels out") makes the result smaller rather than flipping it, and Kevin carries the payoff. That works as anticlimax comedy, and the kicker added in fix 1 makes it land harder.
