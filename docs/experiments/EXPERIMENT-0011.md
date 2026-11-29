# EXPERIMENT-0011 — Ollama model comparison (episode scripts)

- date: 2026-11-29T04:40:22.718420+00:00
- provider: ollama (local) | prompt_version: episode_prompt_v3 | variant: 0
- method: draft_only generate-episode per seeded series (hank/alex-exe/willow); nothing persisted to the app DB
- decision: human judge picks the winner; winner recorded below after review

## Summary

| model | ok | words (h/a/w) | eval | seconds |
|---|---|---|---|---|
| llama3.1:8b | 2/3 | 92/-/90 | PASS,llama3.1:8b ,PASS | 46.4,75.3,37.6 |
| qwen2.5:7b-instruct | 0/3 | -/-/- | qwen2.5:7b-i,qwen2.5:7b-i,qwen2.5:7b-i | 29.5,25.8,19.0 |
| phi4-mini | 1/3 | 78/-/- | PASS,phi4-mini pr,phi4-mini pr | 20.3,11.0,9.0 |
| granite3.3:2b | 0/3 | -/-/- | granite3.3:2,granite3.3:2,granite3.3:2 | 12.1,5.6,11.6 |

## llama3.1:8b

### hank (46.4s)
- words: 92 | evaluation: PASS | issues: none
- premise: Hank's tractor breaks down on the way to the community seed library

```text
I was heading to Willow's community seed library when Old Red sputtered out on me. Now I'm stuck in the middle of nowhere, waiting for Alex.exe to send someone to fix my trusty old tractor. Great, just what I needed - more tech in my life. 'Hey, Hank,' says Alex.exe, 'I've got a tractor that can get you to Willow's in no time.' Yeah, because what I really want is to rely on some AI tractor that's probably been programmed to think it's better than me. I'll stick with Old Red, thanks.
```

### alex-exe (75.3s)
- FAILED: llama3.1:8b produced an unparseable episode: output is not valid JSON: Expecting ':' delimiter: line 10 column 62 (char 760)

### willow (37.6s)
- words: 90 | evaluation: PASS | issues: none
- premise: Willow's seed library is in danger of being demolished to make way for a new tech park.

```text
I was composting in the back of the bus when I saw it - a demolition notice. They're tearing down the old factory to make way for a tech park. My seed library is in the way. I called a meeting with the townspeople. We need to save it. We need a new home. I've been thinking... what if we moved the seed library to the old windmill? It's been abandoned for years. We could fix it up, make it our own. It's the perfect place for us to grow.
```


## qwen2.5:7b-instruct

### hank (29.5s)
- FAILED: qwen2.5:7b-instruct produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 1 [type=too_short, input_value=[{'title': "Old Red's New... and flashing lights.'}], input_type=list]
    For fur

### alex-exe (25.8s)
- FAILED: qwen2.5:7b-instruct produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 1 [type=too_short, input_value=[{'title': 'The Green Thu...ut in all directions.'}], input_type=list]
    For fur

### willow (19.0s)
- FAILED: qwen2.5:7b-instruct produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 1 [type=too_short, input_value=[{'title': "Willow's Seed...eedlings and a smile.'}], input_type=list]
    For fur


## phi4-mini

### hank (20.3s)
- words: 78 | evaluation: PASS | issues: none
- premise: Hank discovers an old tractor part in his barn that sparks an unexpected adventure.

```text
Hank is rummaging through old barn boxes when he stumbles upon a rusty old tractor part. Intrigued, he decides to take it home. At home, Hank researches the part at the library but finds no answers. Determined, he heads to Alex.exe's headquarters for help. There, Alex explains that the part belonged to Old Red, Hank's tractor, and is tied to the old county data center. Hank realizes the part's history makes Old Red even smarter than he thought.
```

### alex-exe (11.0s)
- FAILED: phi4-mini produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 2 [type=too_short, input_value=[{'title': 'AI Fair Frenz... automate everything."}], input_type=list]
    For further infor

### willow (9.0s)
- FAILED: phi4-mini produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 2 [type=too_short, input_value=[{'title': 'Seedling Surp... the potting mistake.'}], input_type=list]
    For further infor


## granite3.3:2b

### hank (12.1s)
- FAILED: granite3.3:2b produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 1 [type=too_short, input_value=[{'title': 'Dispute at th...nter owner, Alex.exe."}], input_type=list]
    For further i

### alex-exe (5.6s)
- FAILED: granite3.3:2b produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 1 [type=too_short, input_value=[{'title': 'Marketplace A...l automation targets."}], input_type=list]
    For further i

### willow (11.6s)
- FAILED: granite3.3:2b produced an unparseable episode: output is not valid JSON: Extra data: line 1 column 1860 (char 1859)

---

Amendment (2026-11-28, post-run): this run's failures are partly tooling, not
model quality. Fixed after this record: provider timeout 30s -> 300s (earlier
timeouts), JSON extractor now brace-matches prose-wrapped objects ("Extra
data"), episode_prompt_v3 amended to require EXACTLY 3 scenes (1-scene drafts
failed validation here). Re-run recorded as EXPERIMENT-0012.
