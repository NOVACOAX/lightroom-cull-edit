# Lightroom culling

Claude culls a Lightroom Classic folder to 0 / 1 / 2 stars, then learns from the photographer's corrections.

## Ratings

The scale depends on the job. Check with the photographer which one a job uses.

- 2026-10-31, 2026-12-02 and 2026-12-13 (family events): 2 = select, 1 = maybe, 0 = reject.
- 2026-11-08-09, 2026-11-14-15, 2026-11-21-22, 2026-11-22-23 and the later club nights: 1 = delivered, 2 = a small set sent separately to specific people (picked by who is in it, not by quality), 0 = reject. **For selection, a 2★ counts as a 1★.** Claude writes 1/0 and leaves the 2★ set to the photographer.

The 2026-10-31 scale in detail:

- **2**: select (about 29% of an event, e.g. ~250 of 866)
- **1**: maybe
- **0**: duplicate, blink, soft or blurred, test shot, unrecoverable exposure

## Selection rules (from the photographer)

- **Every speaker gets a photo.** Mark all of one speaker's frames as one `SPK` set, including wide and tight shots, so nobody is left out.
- **Large groups get at least 2.** Mark groups of about 8 or more people as `BIG` by eye on the contact sheet. Detected face counts are unreliable for stage groups, so don't rely on them.
- Small posed groups (`GRP`) get 1 select; the runner-up gets 1 star.
- Key moments (`KEY`: blessing, cake cutting, gift giving, the guest of honour dancing) get more than one select when the sequence is long.
- Composition:
  - Keep the subject whole and centred. A frame where the subject is cut at the edge loses, even if it is sharper.
  - Frame speakers tightly.
  - For decor, food and venue shots, prefer wider frames that show context over tight crops.

## Event types

- **Family / ceremony events** (graduation, 2026-10-31): the selection rules above. About 29% selects. Wide dance-floor shots count.
- **Club nights / brand activations** (2026-11-08-09): about 33% kept overall, in two phases.
  - **Backdrop phase**: guests pose in front of the branded step-and-repeat. About 43% kept. Each person or group gets about 3 frames, and 1 is kept. They keep 2 only when the pose or framing clearly changes. Reject the empty-backdrop test shot.
  - **One sitting = one `GRP` set**: 1 select for 2–5 frames, 2 for 6+ frames. On 2026-11-14-15, 125 of 137 short sittings kept 1, and 7 of 13 long ones kept 2.
  - **A person's separate visits are separate sets.** Two trips to the backdrop, or the backdrop and then the venue poster, each get their own select. Merging them cost 5 selects on 2026-11-14-15.
  - **Party phase**: about 25% kept, and the rate drops as the night goes on (52% early, 20–30% after midnight). Keep a frame when there is a clear subject facing the camera with energy, e.g. a dancer, a pair or a table group. Reject wide crowd shots with no foreground subject, backs and turned heads, and blur.
  - **Repeated scenes get 1–2 frames**, however long the sequence runs: the DJ booth (2 of 11 in one stretch, 0 of 12 in another), the band (4 of 18) and one long group dance (1 of 13).
  - **Headliner scenes get more.** The headliner at the booth, the crowd in front of them and their entrance: label 6+ frame runs `KEY` (2–3 selects), not `S`, which only ever gives 1. On 2026-11-14-15 they kept 2–4 of each.
  - **Key moments still get more**: the cake brought to the DJ booth got 5 selects.
  - **Hard rejects**: frames where the flash didn't fire (preview mean luma under 60: 67 rejected, 6 kept) and closed eyes (29 rejected, 5 kept). On originals, `DARK_LUM` = 30 in `resolve_v2.py`: on 2026-11-14-15 they kept 1 of 13 frames under it.
  - **Dim is not dark.** Ambient night frames (original luma 30–40, e.g. a lit corridor) are kept like any other, because the edit lifts them. Don't hand-drop them.
  - **Faces must show.** A hug with the face hidden and a crouched, awkward pose were dropped.
  - **Client-specific rejects.** One club-night client wants couples kissing rejected (the photographer's rule, 2026-11-16). Label them `R n 0`. This doesn't apply to other clients.

## Pipeline (`tools/`)

Steps 1–3, 5 and 7 are the original scripts. Run them from a copy in the job folder; they read and write next to themselves. `resolve_v2.py` and the `eval_*` scripts take the job folder as an argument.

1. `analyze.py` decodes the JPEGs and records whole-frame sharpness (Laplacian variance on tiles), exposure and dHash.
2. `group.py` groups frames into bursts by capture time and dHash.
3. `sheets.py` builds labelled contact sheets so every frame gets a look.
4. Claude writes `dec_v2.txt` by hand from the sheets. The kinds are listed in the `resolve_v2.py` docstring: `R`, `C`, `S`, `S1`, `V`, `SPK`, `GRP`, `BIG`, `KEY`, `PEAK`, `REP`, and `SW` for focus-check swaps.
5. `faces.swift` runs macOS Vision: face boxes, capture quality, eye openness. `facesharp.py` measures sharpness inside each face.
6. `resolve_v2.py <job>` rates every frame:
   - It scores each frame as face quality + 0.6 × face sharpness − blink penalty.
   - It picks the number of selects each kind calls for, plus any hand promotions in `promote.txt`.
   - `resolve.py` is the v1 version, kept for comparison.
0. `recover_previews.py <job> <folder_photos.json>`: if the originals were already deleted, rebuild 900 px stand-ins from Lightroom's preview cache (all 718 recovered for 2026-11-08-09). Previews show the photographer's edit and crop, so use them for faces and sharpness, not for tone.
7. `strips.py` renders face crops for each set so the chosen winners can be checked by eye.
8. `focuscheck.py <job>` (added 2026-12-14) renders every set that got a select with each frame cropped to its main subject at about 320 px. The select is framed in green and the runner-up in yellow. Look at every sheet before applying ratings. Where the select's subject is soft and a neighbour's is sharp, add `SW a b` to `dec_v2.txt`; where the whole set is soft, add `R n 1`. Then resolve again. A swapped-in frame can still be flagged as blinking (eyes looking down, or a tiny far face in a crowd), and the blink pass then hands the select back. Where the eyes are open by eye, pin it with `F n r` (final rating, set after the blink pass; added 2026-12-20). The 180 px contact sheets hide focus misses. No sharpness number has caught them (see the 2026-12-13 review), so this check is by eye.

Frames whose original mean luma is under 30 (`DARK_LUM`, flash didn't fire) lose 0.8 in the score, so they never win a set. Added 2026-11-15.

Thresholds: eyes count as closed when the larger eye's height/width is below 0.15 and as squinting below 0.185. Faces under 250 px (at half resolution) are ignored.

## After each cull

Ask the photographer whether to review their changes. With a yes:

1. Export the job's ratings with `export_photo_metadata` to `jobs/<job>/lightroom_export_reviewN.json`.
2. Run `python3 -I compare.py jobs/<job> <export>`. It writes `jobs/<job>/review.md`, which covers the change matrix, winner swaps, and promotions and demotions.
3. Render every changed set and single side by side, and look at them for composition patterns.
4. Check the rules against the photographer's ratings:
   - `tools/eval_scoring.py <job> <export>`: how often the top-scored frame is one they selected.
   - `tools/eval_coverage.py <job> <export>`: whether each moment got the right number of selects.
   - `tools/resolve_v2.py <job> <export>`: overall precision and recall.
5. Update the rules and log the review below.

## Jobs

| Job | Event | Photos | Claude 2 / 1 / 0 | Photographer 2 / 1 / 0 | Reviewed |
|---|---|---|---|---|---|
| 2026-10-31 | Graduation party | 866 | 197 / 101 / 568 | 252 / 111 / 503 | 2026-11-02 |
| 2026-11-14-15 | Club night (outdoor venue) | 709 | 214 / 495 (1 = deliver) | 223 1★ + 30 2★ / 456 | 2026-11-16 |
| 2026-11-21-22 | Club night (outdoor venue, headliner DJ) | 645 | 219 / 426 (1 = deliver) | 209 1★ + 23 2★ + 5 3★ / 408 | 2026-11-22 |
| 2026-11-22-23 | Club night (indoor venue, band then DJ) | 475 | 129 / 346 (1 = deliver) | 111 1★ + 14 2★ / 350 | 2026-11-23 |
| 2026-11-28-29 | Club night (outdoor venue, band then headliner DJ) | 724 | 184 / 540 (1 = deliver) | 153 1★ + 17 2★ / 554 | 2026-11-30 |
| 2026-12-02 | 50th birthday dinner (family event) | 618 | 164 / 90 / 364 | 185 / 109 / 324 | 2026-12-03 |
| 2026-12-05-06 | Club night (indoor venue, backdrop-heavy, band then headliner DJ) | 475 | 152 / 323 (1 = deliver) | 141 1★ + 21 2★ / 313 | 2026-12-06 |
| 2026-12-11-12 | Club night (indoor venue, backdrop-heavy, host at the booth) | 259 | 101 / 158 (1 = deliver) | 93 1★ + 14 2★ / 152 | 2026-12-12 |
| 2026-12-12-13 | Club night (indoor bar, backdrop then headliner DJ, bottle parades) | 462 | 105 / 357 (1 = deliver) | 94 1★ + 18 2★ / 350 | 2026-12-14 |
| 2026-12-13 | Graduation party (speeches, stage dances, cake, arch portraits) | 924 | 262 / 157 / 505 | 272 / 189 / 463 | 2026-12-14 |
| 2026-12-18-19 | Club night (sports bar, backdrop then headliner at the booth, packed late dance) | 313 | 96 / 217 (1 = deliver) | 103 1★ / 210 | 2026-12-19 |
| 2026-12-19-20 | Club night (bar with garden, backdrop, glow-stick parade, headliner at the booth) | 549 | 206 / 343 (1 = deliver) | 198 1★ + 6 2★ / 345 | 2026-12-20 |
| 2026-12-26-27 | Club night (lounge with a stage, backdrop, headliner at the booth, stage dances, late dance line) | 326 | 113 / 213 (1 = deliver) | | |
| 2026-12-31-01 | Club night (outdoor New Year's Eve party; stage, MC, headliner, midnight fireworks) | 353 JPEG + 38 NEF | 85 JPEG + 5 fireworks NEF / rest 0 (1 = deliver), plus one fireworks composite | 65 1★ + 16 2★ JPEG, 4 NEF, composite / rest 0 | 2027-01-01 |
| 2026-11-08-09 | Club night (brand event) | 718 | not culled by Claude | 1★ 218 delivered, 2★ 20 sent separately, 480 rejected | 2026-11-15, learning source |

## Learnings

### 2026-10-31 review (2026-11-02)

The photographer changed 128 of 866 ratings: 95 up and 33 down. My select precision was 83%, but I found only 65% of their selects.

- **Winner scoring is fine.** Quality + 0.6 × face sharpness picked one of their frames in 134/157 sets (85%). Giving face sharpness more weight or adding a framing term did worse (71–75%), and an edge penalty made no difference, so the scoring stays as it was.
- **Too few selects per speaker.** Six speakers had no select at all in v1. They give a speaker 1 select, 2 when the speaker has 5+ frames or both orientations, and 3 for a long speech of 15+ frames. With these rules, v2 gets 16/18 speakers exactly right and leaves none out.
- **Key moments get more than one select.** Blessing/prayer got 3 + 3 + 2, cake cutting 2, and the graduate dancing 3. Rule: 1, then 2 at 6+ frames, then 3 at 10+ frames. That matched 9/11 moments.
- **Small posed groups (arch portraits): 1 select is right.** They kept a second only when the pose changed. dHash can't detect a pose change (it did worse than "always 1"), so I mark visibly different poses as `V` or separate sets.
- **Large groups:** they said at least 2. In this job they gave 3 to the final stage group and 2 to two others, but 1 to some (385–388, 802–804). I follow their stated rule.
- **Candids they demoted (2→1):** busy scenes, faces turned away or hidden, the subject small in an empty room, a tight food crop (#48). They kept #49, the wider shot of the same table. **Candids they promoted:**
  - wide shots of the dance floor and hall, even with soft faces
  - the MC working the crowd
  - every frame where the graduate is clearly the subject
  - venue and decor (the venue wide, a table setting, favours)
- **Minor moments (S1)** were rated too low. They selected 25 frames from these sets. An S1 winner scoring ≥ 1.15 is now a select.
- **Result:** v2 on this job gives 236 selects, 73% precision, and finds 69% of their selects (v1 was 83% and 65%). The precision drop is mostly large groups getting 2 under their stated rule, and near-identical group frames where they picked the other frame.

### 2026-11-08-09 learning (2026-11-15)

The photographer culled and edited this job without Claude, then deleted the originals. The previews were recovered from Lightroom's cache. The job folder has the contact sheets with their ratings (`rsheets/`) and `eval_sittings.py`.

- **Event type changes the cull.** See Event types above. The 2026-10-31 rule "wide dance-floor shots are selects" did not hold here: wide crowd shots without a foreground subject were rejected.
- **The winner score could not be checked.** In time-gap moments, quality + 0.6 × face sharpness picked one of their frames in 52% of backdrop moments, against 48% for a random pick, and 49% vs 41% in the party. At 900 px most faces are under 60 px, so face metrics are weak, and select previews carry the edit. **Don't retune the score from this job.** To learn properly next time, run the cull pipeline before the originals are deleted.
- **Backdrop picks** look like expression and pose calls: a laugh, the best stance, everyone looking at the camera. Sharpness barely differs between their pick and the others.
- **The separate 2★ set (20)** is mostly one couple: their portraits, wide-angle selfies, a detail shot and the cake feeding. It is personal delivery, not a "best of".

### 2026-11-14-15 review (2026-11-16)

The first club night Claude culled, on the 1 = deliver / 0 = reject scale. The photographer changed 95 of 709 ratings: 60 up, 21 down, and 30 frames went to the separate 2★ set (2★ counts as 1★ here). Claude's precision was **90%** and it found **76%** of their 253 keeps, against 83% / 65% on the graduation. The diff tools are in the job folder: `review_diff.py`, `review_k.py`, `review_backtest.py`, `review_sets.txt`.

- **They keep more: 36%, not 30%.** Most of the gap is a second frame in a long sitting, and second frames in the headliner scenes.
- **Rule changes in `resolve_v2.py`:**
  - `GRP` gives 2 selects at 6+ frames.
  - A blink never leaves a set without a select. On the 1/0 scale it used to drop #437–439 to nothing; the best blink-free frame now takes its place.
- **Labelling changes:** split separate visits into separate sets, and use `KEY` for headliner/DJ-crowd runs (`dec_v3.txt` is this job relabelled).
- **Backtest on this job:**

  | Version | Selects | Precision | Recall |
  |---|---|---|---|
  | as delivered | 214 | 90% | 76% |
  | new resolver | 230 | 86% | 78% |
  | new resolver + v3 labels | 239 | 84% | 79% |

  The graduation job is unchanged (73% / 69%). **The volume now matches better, but overall accuracy is about level.** In a long sitting their second frame is often a different one from mine, so this needs another club night before the 6+ rule counts as proven.
- **Hand fixes went wrong twice.** Dropping dim corridor frames (#614, #620) was wrong: they kept 3 of them. Their pick for one guest was both #7 and #101, not the #5 that the score chose.
- **Dropped whole:**
  - two couples kissing (#479/#497, #687–697)
  - both sittings on a prop seat by the venue's banner (#593–595, #628–629)
  - one backdrop crew (#477–478, #480–481)

  The photographer confirmed couples kissing as a reject for this client only (2026-11-16).
- **The 2★ set is the same idea as on 2026-11-08-09: a few specific people, with all their good frames.** It is mostly one couple, plus two other guests and an ultra-wide selfie couple. For them they also kept frames Claude rejected: 3 of #73–75, and both selfies at #221–222. That alone accounts for 15 of the 60 promotions. Claude can't predict it.

### 2026-11-21-22 review (2026-11-22)

The photographer changed 56 of 645 ratings. At the keep level (any star = keep) that is 29 promotions and 11 demotions. Claude's precision was **95%** and it found **88%** of their 237 keeps (37%), against 90% / 76% on 2026-11-14-15. The change sheets are `review_a.jpg` and `review_b.jpg` in the job folder.

- **A 3★ level appeared:** 5 frames, all of one guest (#354, 356, 359, 360, 365). It looks like a second personal set alongside the 2★ one. Like 2★, it counts as a keep, and Claude can't predict it.
- **The 2★ set is again a few specific people with all their good frames:** one guest (#5, 6, 344), two friends (#18–19 and #48–55), another guest's creative portraits (#103, 109, 111, 164, 167), the selfie couple (#235–239, 266–268), and one outfit detail (#493, which Claude rejected as an accidental frame). That accounts for 9 of the 29 promotions.
- **The peak headliner run gets about half its frames.** They kept 6 of 11 at #555–565 and 3 of 7 at #566–572; `KEY` gave 3 and 2. A new kind, `PEAK`, gives half. Earlier booth runs stayed at about 2 of 8, so use `PEAK` only for the packed run at the height of the night.
- **Wide crowd-only runs late at night get nothing** (#599, 640, 644 were dropped), and neither do wide band shots (#182). Their band keep was the close shot of the singer and the keyboard (#309). Label crowd-only and wide band runs `S1`, not `S`.
- **Hand swaps for "pose variety" were wrong 2 times out of 4.** #369 lost to #365, and #112 vs #114 made no difference; only #555 over #556 (a blurred hand across the front) was right. **Only override a winner for a visible defect, not for variety.**
- **Some long sittings get more than 2** when the pose clearly changes (one guest: 5 of 9, hood up and down; #376–381: 3 of 6). Most 6+ sittings still kept 2, so the rule stays. Split clearly different poses into their own sets.
- **Backtest:** `dec_v3.txt` (the changes above, with the variety swaps removed) scores the same overall, 95% / 88%. It gains #561 and drops #599 and #644, but picks #560 and #112, which they didn't.

### 2026-11-22-23 review (2026-11-23)

The photographer changed 16 of 475 ratings: 6 promotions and 10 demotions. Claude's precision was **92%** and it found **95%** of their 125 keeps (26%), the best match so far. The change sheet is `review_a.jpg` in the job folder.

- **The keep rate follows the content; 36% is not a target.** They kept 26% here, because most of the night was repeated DJ and dance runs. Claude delivered 27% without padding, and that was right. Don't add frames to reach a percentage.
- **The labels held.** Every `KEY`, `S`, `S1` and `R` set got exactly the count they kept, including the hand overrides that gave 0 to the wide band and crowd-from-behind frames the score had promoted. The winner score picked one of their frames in 97 of 100 sets.
- **What they dropped:**
  - The first person at the backdrop (#5–14, 10 frames in two framings) got **1 frame in total** (#14), not 2 + 1. They were shot while the lights were being set. Treat the opening backdrop run as one set with 1 select.
  - Faces covered or dim: the heart-hands pose over the face (#267), and two dim party pairs (#291, luma 60; #303, luma 47).
  - The weak singles #454 and #455. #455 was Claude's hand promotion, so **hand promotions of singles were wrong again**. Leave singles to the score.
  - A solo frame before a pair (#458); they kept only the pair (#463).
- **What they added:** a second frame for the featured hosts (a host with the DJ, #86; the host's solo #97 instead of #89) and for one 4-frame couple (#34). #328 replaced #331, which has a blurred arm across the front: check winners for blurred limbs in the foreground.
- **The 2★ set is two specific parties again:** one couple (backdrop #19–30, seated #316/#325, dancing #351/#354), and one other guest (#200, #209, #392, #395).
- **Dropped later, at export:** #201, #344, #377 and #457 (all 1★). #201 is a dark frame of that guest, whose other frames went to the 2★ set.

### 2026-11-28-29 review (2026-11-30)

The photographer changed 76 of 724 ratings: 31 promotions and 45 demotions. They kept 170 (23%): 153 1★ and 17 2★. Claude's precision was **76%** and it found **82%** of their keeps, down from 92% / 95% on 2026-11-22-23. Almost all of the drop is one pattern.

- **Once the headliner's booth is covered, later visits get nothing.** The early booth runs (#271–433) were kept generously: they gave 4 frames each to KEY 276–286 and KEY 287–295, where KEY gave 3 and 2. After that the headliner went back to the same booth with the same dancers and the MC. They kept **2 of my 24** frames in #491–600, and **0** of the 36 frames from #691–718, including the packed end-of-night run I labelled `PEAK`. A new kind, `REP a-b`, gives 0 to a scene that is already covered. Use `PEAK` only when the packed run is the first good coverage of the headliner over the crowd; if the booth already has its frames, it is `REP`.
- **Backtest:** `dec_v3.txt` (REP on #494–529, #541–559, #566–599 and #691–718, plus removing two wrong overrides) gives 158 selects, **88% precision** and the same 82% recall. `resolve_v2.py` now takes `--dec FILE` for backtests and scores club jobs with any star as a keep. 2026-11-21-22 and 2026-11-22-23 resolve unchanged.
- **Band: one frame per band set, even wide.** They kept #28 and #29, #132 (the young drummer) and #161 (wide accordion). On the two jobs before this one, wide band shots got 0, so this is inconsistent. Keep labelling band runs `S1`, but **don't override an S1 winner to 0 by hand**: 2 of my 7 such overrides were wrong (the sets at #130–132 and #370–372).
- **The hug swap was wrong.** I swapped the face-hidden hugs #621/622 for #617/620. They dropped all four and put #618 and #624 in the 2★ set. The head-in-front swaps (#413, #491) were kept.
- **The 2★ set is again a few specific people:** the opening subject (#3, 5, 11), one guest's close portraits (#112, 114), #126, #418, a late couple (#603, 607, 612, 618, 624), one guest (#666, 670) and one late group (#683, 686, 689). Claude can't predict it.
- **Dim couples late in the night were dropped** (#536, #539, #544, #627, #630, #633, #653, #655), while brighter late groups gained a second frame (#682–687). Not a rule yet; watch the last hour next time.
- **Dropped later, during the edit:** #147 (the headliner arriving, dim), #329 and #659 (all 1★). That leaves 167 kept.

### 2026-12-02 review (2026-12-03)

The second family event, back on the 2 / 1 / 0 scale. The photographer changed 88 of 618 ratings: 55 promotions and 33 demotions, 29 of them 2→1, so most of my demoted picks still counted as maybes. They kept 185 selects (30%). Claude's precision was **80%** and it found **71%** of their selects, close to the graduation job (73% / 69%). The change sheets are `review/changes_*.jpg` in the job folder.

- **Long key moments get about 4 selects.** They kept 4 in each of the bottles (13 frames), the three cake runs (12, 10 and 9 frames), the walking-stick gift (12) and the glasses clinked down the table (24); `KEY` gave 3, 3, 3, 2, 3 and 3. The guest of honour's own speech got 4 of 11 (`SPK` gave 2), and the long sung tribute by a big group round the guest of honour got 6 of 16 (`BIG` gave 3).
- **Raising the counts doesn't help yet.** `KEY` at 2 / 3 / 4 for 5 / 9 / 12+ frames matches their counts but adds **no** matching frames here: 131 matched either way and precision fell to 76%. It also cost 1–4 points on every club job. Inside a long burst of near-identical frames, the extra picks land on other frames than theirs. `resolve_v2.py` is unchanged.
- **Which frame, not how many, is most of the gap.** There were 20 winner swaps, 8 of them in the cake-feeding runs. They took the frame at the peak of the action (cake at the mouth, the embrace, both cheeks kissed) over the frame with the cleaner face. The winner score picked one of their frames in 95 of 117 sets (81%); no other formula in `eval_scoring.py` did better.
- **Wide shots follow the guest of honour.** Guest-table and hall wides without the guest of honour went 2→1 (#79, #104, #109, #268, #281, #549). Wides with the guest of honour in them were promoted (#212, #208, #325, #331). Label the first `S1` and the second `S`.
- **Hugs with a face showing are keepers at a family event** (#85, #216, #373 promoted), unlike club nights. Greeting pairs went to the frame where the embrace is happening (#36, #38, #56).
- **Decor:** they kept the symmetric, centred long-table frame (#3 over #1) and the flower foreground (#5, #23), and dropped the table-and-balloon repeat (#10). For the dessert table they kept two close frames (#236, #237) over the wide one (#233), the opposite of the graduation's food rule.
- **Also promoted:** two tight table candids I had rejected as obscured (#286, #287), and one frame of a guest photographing the guest of honour at the arch (#117). The guest of honour setting up before the portraits (#61–63) got nothing, and one speaker's run (#463–466) got 0.
- **Backtest:** `dec_v3.txt` (the wide-shot, hug and big-group-as-`KEY` relabels) gives 164 selects at **81% / 72%**, a small in-sample gain.

### 2026-12-05-06 review (2026-12-06)

The photographer changed 57 of 475 ratings: 41 promotions and 16 demotions. They kept 162 (34%): 141 1★ and 21 2★. Claude's precision was **89%** and it found **84%** of their keeps. About 300 of the frames were backdrop sittings, and most of the changes are there. The change sheets are `review/changes_*.jpg` in the job folder.

- **A sitting that changes framing is two sets.** When the photographer stepped in from full length to a close vertical, or the pose changed outright (sitting on the stool, back to camera, a friend joining), they kept one of each. Examples: #206–208 (4058 + 4060), #300–304 (4156 + 4158/4159), #216–222 (5 of 7 kept across both framings), #248–250, #251–253 and #185–190 (solo, then with a man). Split the `GRP` label at the framing change, as #96–99 / #100–104 already were. Doing it automatically (split where the largest face grows ≥1.8×) added 5 matches for 11 extra picks across five club jobs, so it stays a labelling call, not a resolver rule.
- **A subject already covered close-up gets nothing for a repeat run.** The blue-jacket woman talking to camera (#122–127) got 0 after her close-ups (#105–107) had been kept. Label such runs `REP`.
- **Band sets: one frame each, again.** They kept 3853, 3855 and added the keyboard frame 3860 (#36–39). That makes two club nights in a row. Label a band set with a clear player `S`; keep wide crowd-only band frames `S1`.
- **Wide crowd runs: the frame with a clear face in the foreground** (4236 over 4232, 4296 over 4291). This was the existing rule; the score missed it because the foreground face is soft.
- **The headliner booth is kept generously again:** 13 frames against Claude's 11 (#326–330 and #347–350 each got one more). The first DJ booth swapped 4085 for 4088, the DJ at the decks under the banner.
- **Dropped:** the dim corridor handshake (#128–131), the C singles 3907 and 4046, 4172, 4209 and 4329.
- **The 2★ set is backdrop portraits this time:** 21 frames, mostly the opening couples and solos (3823–3943) and the man in white with the orange hat (4121–4123). Claude still can't predict it.
- **Backtest:** `dec_v3.txt` (framing splits, `REP` on #122–127, band #36–39 as `S`) gives 154 selects at **90% / 86%**.

### 2026-12-11-12 review (2026-12-12)

The photographer changed 21 of 259 ratings, but only 8 at the keep level: 5 promotions and 3 demotions. The other 13 moved frames I had kept into the 2★ set. They kept 107 (41%): 93 1★ and 14 2★. Claude's precision was **97%** and it found **92%** of their keeps, the best match so far. The change sheet is `review/changes_a.jpg` in the job folder.

- **The keep rate followed the content again.** 41% is the highest yet, because 162 of the 259 frames were backdrop sittings (they kept about half of those). The framing-split rule from 2026-12-05-06 held: no split set lost or gained a frame.
- **The 2★ set is one guest, with all their good frames:** at the backdrop (#11, #14, #34), having their face painted (#26–28, #30), with the host (#132–133), walking through the venue (#182) and dancing (#192, #195). It also has one candid frame that Claude rejected (#24). As before, Claude can't predict it.
- **A run of clearly different poses can keep every frame.** They kept all three of the host's pointing frames (#123–125); `GRP` gave 1. Split visibly different poses into their own sets (`dec_v3.txt`: 123–124 / 125).
- **Wide dance-floor frames with small, soft faces got nothing** (#145–150; the score picked #147). That is the existing rule; labelling the run `S1` doesn't help here, because #147 clears `S1_PROMOTE`. Across the club nights, 2 of the 3 S1 winners that cleared the bar were kept, so the threshold stays.
- **A dance run with the host got a second frame** (#158 next to #161).
- **Two winner swaps for expression:** #6 over #7 (calm hands-in-pockets over a mid-gesture frame), and #34 over #31 inside the 2★ set. The faces scored the same, so neither swap could have been predicted.
- **The fur-hat split held:** splitting the first booth run (#162–164 / #165–167) because Vision finds no face under the hat gave #164 and #166, and both were kept. The late return to the booth (#247–250, `REP`) stayed at 0.
- **Backtest:** `dec_v3.txt` gives 102 selects at **97% / 93%**. `resolve_v2.py` is unchanged.

### 2026-12-12-13 review (2026-12-14)

The photographer changed 42 of 462 ratings: 18 promotions and 11 demotions at the keep level, and 13 frames I had kept moved into the 2★ set. They kept 112 (24%): 94 1★ and 18 2★. Claude's precision was **90%** and it found **84%** of their keeps. The change sheets are `review/changes_*.jpg` in the job folder.

- **The end-of-night packed dance was right to split into `S` sets.** They kept 8 frames from the 43 at photos 5641–5683 against Claude's 7: a second frame of the synchronized dance (5651) and the frame over the decks (5657 instead of 5654). So a packed late run that shows a new scene (the whole floor dancing, not the headliner back at the same booth) gets about one frame per moment, not `REP` and not `PEAK`.
- **Different subjects or poses inside one label are separate sets, again.** The opening couple and then the man alone each got a frame (5173, 5176); the group of five got the posed frame and the jump (5178, 5180); a couple at a table got the seated frame and the hug (5393, 5397). The "opening subject gets 1" rule is about one person reshot while the lights are set, not about different people.
- **The headliner's own backdrop portraits get 2 per framing:** two tight (5316, 5318) and two medium (5320, 5323). The horizontal pointing frame (5319) was dropped. `GRP` can't give 2 of 3; it stays a hand call.
- **An obstructed scene still gets its one clean frame.** In the dance behind the phone on a gimbal they kept 5567, and near the late booth they kept 5612 (a guest in front of the booth, not the booth itself). Label such runs `S`, not `REP`; the score picks a neighbouring frame (5568, 5615), so the count is right but the frame usually isn't.
- **Booth close-ups: one frame per run.** `KEY 198-205` gave 2 (5399, 5403); they kept only 5404, the wider frame over the crowd without the light flaring in.
- **Winner swaps toward the cleaner, wider frame:** 5279 over 5278 (band), 5347 over 5344, 5404 over 5403, 5532 over 5530 (no face cut at the frame edge in front) and 5657 over 5654.
- **Dropped:** a dim portrait at the LED arch (5312) and a frame of the same guest with a shoulder in front (5348), the blurred dancers 5561, and the DJ close-up with a guest (5399).
- **The 2★ set is one guest again,** the one who was given flowers (5222–5251, with the DJ 5327, dancing 5455), plus a few others: another backdrop guest (5227, 5230), the wide-angle selfie (5352), two guests filming the screen (5478, 5480, which Claude rejected) and one seated guest (5510, 5512). Claude can't predict it.
- **After the edit, 6 more keeps dropped to 0 (112 → 106):** 5316 (so the headliner's tight framing ends with one frame, not two), two bottle parade frames (5482, 5490), two casual bar frames (5540, 5617) and one end-of-night dance frame (5648). A cull that also gets reviewed after the edit loses about 5% more. There is no rule change, because these are by eye.
- **Backtest:** `dec_v3.txt` (pose splits, `S` for the booth close-ups and the obstructed scenes, a second set in the end-of-night dance) gives 110 selects at **86% / 85%**, against 88% / 82% for the resolver on the original labels. The extra picks are right in count but often land on the neighbouring frame. `resolve_v2.py` is unchanged; the other club jobs resolve as before.

### 2026-12-13 review (2026-12-14)

The third family event. The photographer changed 134 of 924 ratings: 75 promotions and 59 demotions of my selects (55 to 1, 4 to 0). They kept 272 selects (29%). Claude's precision was **77%** and it found **75%** of their selects: recall was better than the earlier family jobs (69%, 71%), but precision was the lowest of the three. Their complaint was that many selects had a blurred main subject, and that held up.

- **Most demotions are soft subjects.** By eye, the demoted selects 5751, 5805, 5825, 5888, 5892, 5896, 6227, 6230, 6257, 6259, 6321, 6374/6375, 6382 and 6420 have a subject softened by motion (dancing) or a missed focus point. In 24 of the 59 demotions they kept a neighbouring frame of the same set instead, often the one where the subject is sharp: 5803 over 5805, 5893 over 5892. In 29 they left the set with no select at all. The whole job was shot at f/2.8 and 1/250–1/320 s, with flash on 660 frames, so the dancing at the party blurs and the depth of field is thin. The early party candids (#1–330) lost 35% of my selects, against 16–17% for the stage, cake and arch portraits.
- **No sharpness number separated them**, so the resolver is unchanged.
  - The median face sharpness (`fs`) of the selects they demoted was 100, against 168 for those they kept. The ranges overlap almost completely.
  - A floor on the largest face does trade recall for precision, but badly. At `fs` < 60 it drops 43 selects: only 15 of them are ones they demoted, and 28 are ones they kept. Precision gains 3 points (80%) and recall falls 11 (64%).
  - Other measures did no better. Full-resolution face Laplacian and a contrast-normalised version scored AUC 0.4–0.6 between the selects they kept and the ones they demoted. The Crete no-reference blur metric (`tools/subjectblur.py`) had quartiles of 0.31/0.34/0.38 for the kept selects and 0.33/0.37/0.42 for the demoted ones.
  - Reweighting the winner score made the backtest worse on every job:
    - Largest face only, sharpest face, size-weighted faces, or face sharpness at 1.0 instead of 0.6: worse everywhere. For example, the largest face only gives 165/199 here, against 175 for the current score, and 124/157 against 136 on 2026-10-31.
    - Lowering the minimum face height (to 150 px) or adding a soft-largest-face penalty also lost 1–5 sets per job.

  Focus misses are visible at full size but sit inside the normal range of every number, so the fix is a look: `focuscheck.py` and `SW`.
- **The printed graduate portrait on the arch banner counts as a face** (5888, 5921, 6356), and so do soft foreground heads cut by the frame edge (5733, 5896, 5952). Both distort the face score. The focus sheets show them; swap or demote by hand.
- **Some swaps were expression or variety, not blur:** speaker repeats and arch portraits whose faces scored the same (5718, 6523, 6533, 6566, 6581, 6602, 6639, 6659). These can't be predicted, as on earlier jobs.
- **Minor moments were promoted.** 17 frames I left at a maybe became selects: 16 `S1` winners (5791, 5794, 5835, 5850, 5863, 5867, 5883, 5936, 5944, 5957, 5985, 5988, 6052, 6102, 6124, 6299) and the single 5916, and 22 sets got a second select. Lowering `S1_PROMOTE` from 1.15 to 0.8 gives 286 selects at 74% / 78% here, but costs precision on 2026-10-31 (73% to 70%) and 2026-12-02 (80% to 78%). It stays at 1.15.
- **Backtest:** the winner score's top frame is one of theirs in 175 of 199 sets (88%). That is the same as 2026-10-31 (87%) and above 2026-12-02 (83%). So the misses are mostly which sets get a select and focus misses inside bursts, not the score's ranking. `resolve_v2.py` gains only the `SW` label; every job resolves as before.

After the edit (2026-12-14), they dropped 13 more of the 272 selects to 1★: 5712, 5747, 5779, 5997, 6018, 6032, 6083, 6119, 6132, 6143, 6215, 6327, 6436. That leaves 259 delivered. Noted only; at full size, frames get judged harder than on the cull sheets.

### 2026-12-18-19 review (2026-12-19)

The photographer changed 17 of 313 ratings: 12 promotions and 5 demotions, all on the 1 / 0 scale (no 2★ set this time). They kept 103 (33%). Three of the promotions are banter they kept for fun (photos 6870, 6887, 7088, the man in the blue shirt); the photographer said to leave those out of the review. Without them, Claude's precision was **95%** and it found **91%** of their keeps. The change sheets are `review/changes_*.jpg` in the job folder.

- **Backdrop: a clear pose or framing change gets its own frame, again.** They added the second pose in four sittings: a hand to the sunglasses (6843 next to 6845), the shush gesture (6995 next to 6993), the tighter framing at the end of an 8-frame sitting (7045 next to 7040/7042) and the wide frame of the face painting next to the close one (6817 next to 6822). The headliner's close vertical portraits kept all three frames (6865–6867), as the headliner's backdrop portraits did on 2026-12-12-13. One sitting of near-identical frames also kept two (6781, 6782); that can't be predicted.
- **Early-party crowd frames with no clear subject got nothing.** They dropped the dim corridor dance of the headliner (6883), the booth crowd with a face pulled at the camera (6914), a dance-floor frame with a soft foreground face (6939) and a booth-side frame (6991). Each was the only pick of its `S` set, so the set went to 0. Label such runs `S1`, not `S`.
- **The arm-wave burst at the peak got 3 of 9** (7111, 7115, 7116): two near-identical frames of the smiling woman plus the wider one. `KEY` gave 2.
- **A late repeat of a covered guest got 0.** The purple-shirt man had three sets earlier in the night; his last sitting with a hookah (7130–7133) was dropped. Label a covered guest's late return `REP`.
- **The focus-check swaps held.** 8 of the 12 `SW` swaps were confirmed (the smiling frame over the one looking down, soft foreground heads, the background couple winning the face score, the wider booth frame). In three more the whole set went to 0, and the near-duplicate swap at the arm-wave was half right (they kept both near-duplicates and the frame I swapped in).
- **Backtest:** `dec_v3.txt` (pose splits, `S1` for the four crowd sets, `REP` for the late sitting, the headliner close-ups at 3) gives 99 selects at **97% / 96%**, banter excluded. `resolve_v2.py` is unchanged.

### 2026-12-19-20 review (2026-12-20)

The photographer changed 24 of 549 ratings: 9 frames added, 11 dropped and 4 of my keeps moved to a 2★ personal set of 6 (backdrop portraits 7773, 7775, 7776, 7841, 7855 and the booth-side portrait 8168). They kept 204 (37%). Claude's precision was **95%** and it found **96%** of their keeps. The change strips are built from `review.md`.

- **The glow-stick parade outdoors got less than `KEY`.** Of 29 parade frames (7963–7991) they kept 5, all from the first minutes, and dropped my picks in the later stretch (7981, 7987, 7989) and the frame the score liked best in the first burst (7964, in favour of the wider 7968). A parade that loops past the camera is one moment, not several: label its bursts `S`, and `REP` once it comes round again.
- **The headliner's late booth run was kept after all.** On 2026-11-28-29 they kept nothing of the late packed run, so I labelled this one `S1` / `REP` and demoted two winners. This time they kept 6 of 28 frames (8275, 8277, 8280, 8286, 8289, 8301): new faces at the booth and the gold-painted headliner in frame. Judge a late booth run by whether the crowd at the booth is new, not by the clock.
- **The face score picks the wrong frame in packed crowd frames.** In the parade and the late booth run, the score's winner (8274, 8292, 8302, 7964) was never their pick; they chose the frame where the headliner or the group reads clearly, not the one with the sharpest single face. `dec_v3.txt` (parade `S` / `REP`, booth run `S`) gets the counts closer but scores **94% / 95%**, no better than v2, because the winners still differ. `resolve_v2.py` is unchanged; pick these by eye in the focus check.
- **Singles and small sets they dropped:** a backdrop sitting I split into two (7867, 7868), a man posing alone in the garden (8018), a pair at the backdrop late on (8033) and a dark close group selfie (8173). Four more dark parade picks went too, but dark picks are kept on most nights (backtest: 64 of 81 picks under luma 62 kept across the club jobs), so no luma rule.
- **One focus swap was wrong.** `SW 383 381` moved the pick to 8164 (mouth open mid-shout); they dropped the whole set. The `F` override (7837 over 7835, 8155 over 8157) held, as did 13 of the 15 swaps.
- **A hand swap:** 7914 (raised glass) over 7912, in a seated table set.

### 2026-12-31-01 review (2027-01-01)

The photographer changed 21 of 353 JPEG ratings: 5 dropped, 1 added (9672), and 15 of my keeps moved to a 2★ set (the portraits by the tent wall, 9347-9394, plus 9630 and 9677). They kept 81 (23%), 4 of the 5 fireworks NEFs (9551 dropped) and the composite. Claude's precision was **94%** and it found **99%** of their keeps, the best recall so far. `resolve_v2.py` is unchanged.

- **The drops are weak extras, not wrong winners.** In none of the sets did they pick another frame instead: the second frame of the 02:15 fireworks (9620, lens flare and backs to the camera; 9619 with the crowd's hands up stayed), a candid single with a person cut off at the edge (9673), a dim headliner-at-the-decks frame (9674), a friends' group where one person has their back to the camera (9695), and 9557 from the midnight crowd.
- **The one miss, 9672,** is a candid I labelled `C` (maybe): two people laughing together with a braided head in the foreground. Interaction between guests counts for more than a clean foreground.
- **Habit to keep:** in the last hour, a dim or back-turned set can end at zero. A set does not earn a pick just for existing.
- **The by-eye pass paid off.** None of the hand swaps was reversed, including the two pinned with `F` after false blink flags.
