# EXPERIMENT-0010 — Ollama model comparison (episode scripts)

- date: 2026-11-29T04:26:31.984030+00:00
- provider: ollama (local) | prompt_version: episode_prompt_v3 | variant: 0
- method: draft_only generate-episode per seeded series (hank/alex-exe/willow); nothing persisted to the app DB
- decision: human judge picks the winner; winner recorded below after review

## Summary

| model | ok | words (h/a/w) | eval | seconds |
|---|---|---|---|---|
| qwen3.5:9b | 0/3 | -/-/- | ,, | 30.7,30.3,30.4 |
| qwen3.5:4b | 0/3 | -/-/- | ,, | 30.3,30.3,30.3 |
| llama3.1:8b | 0/3 | -/-/- | ,llama3.1:8b , | 30.3,27.5,30.3 |
| qwen2.5:7b-instruct | 0/3 | -/-/- | qwen2.5:7b-i,qwen2.5:7b-i,qwen2.5:7b-i | 25.4,22.3,17.3 |
| phi4-mini | 2/3 | 89/-/86 | PASS,phi4-mini pr,PASS | 20.3,13.1,16.1 |

## qwen3.5:9b

### hank (30.7s)
- FAILED: 

### alex-exe (30.3s)
- FAILED: 

### willow (30.4s)
- FAILED: 


## qwen3.5:4b

### hank (30.3s)
- FAILED: 

### alex-exe (30.3s)
- FAILED: 

### willow (30.3s)
- FAILED: 


## llama3.1:8b

### hank (30.3s)
- FAILED: 

### alex-exe (27.5s)
- FAILED: llama3.1:8b produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 2 [type=too_short, input_value=[{'title': 'Alex.exe in t...ng along a dusty road'}], input_type=list]
    For further inf

### willow (30.3s)
- FAILED: 


## qwen2.5:7b-instruct

### hank (25.4s)
- FAILED: qwen2.5:7b-instruct produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 1 [type=too_short, input_value=[{'title': "Old Red's New...Red, looking puzzled.'}], input_type=list]
    For fur

### alex-exe (22.3s)
- FAILED: qwen2.5:7b-instruct produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 1 [type=too_short, input_value=[{'title': "Optimizing Ha... devices in the barn.'}], input_type=list]
    For fur

### willow (17.3s)
- FAILED: qwen2.5:7b-instruct produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 1 [type=too_short, input_value=[{'title': 'The Unusual V...gure at the bus door.'}], input_type=list]
    For fur


## phi4-mini

### hank (20.3s)
- words: 89 | evaluation: PASS | issues: none
- premise: Hank discovers an unusual tractor tire in his backyard.

```text
Hank kneels beside Old Red, his brow furrowed. 'What in tarnation is this tire?' he mutters. He picks it up, its markings unlike any he’s seen. Next door, Willow waves at him. 'You found that tire!' he calls. 'It's not from around here.' She rushes over, eyes wide. 'No way! It’s from my dad’s old truck!' Hank's jaw drops. 'He used to work at the data center,' Willow explains. 'He was tinkering with AI and left something behind.' Hank chuckles dryly. 'Well, I’m glad it landed in my backyard.'
```

### alex-exe (13.1s)
- FAILED: phi4-mini produced an unparseable episode: episode draft failed validation: 1 validation error for EpisodeDraft
scenes
  List should have at least 3 items after validation, not 2 [type=too_short, input_value=[{'title': 'Seedling Stan...h of bizarre gadgets.'}], input_type=list]
    For further infor

### willow (16.1s)
- words: 86 | evaluation: PASS | issues: none
- premise: Willow discovers an unexpected guest in her seed library bus.

```text
Willow sorts through donated seeds, her hands gently turning over each packet. Her eyes widen when she finds a mysterious seed packet labeled 'Unknown'. Intrigued, she carefully plants it under the sunlight. A few days later, Willow observes the seed sprouting, noticing its rapid growth and unusual appearance. Suddenly, a small, glowing creature emerges from the seed, startling Willow. The creature explains it is a new species of fungi, a potential breakthrough in mycology. Willow's heart races with excitement; she may have stumbled upon something extraordinary.
```
