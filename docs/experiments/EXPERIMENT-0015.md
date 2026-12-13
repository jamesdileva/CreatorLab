# EXPERIMENT-0015 — Ollama model comparison (episode scripts)

- date: 2026-11-29T11:12:52.160301+00:00
- provider: ollama (local) | prompt_version: episode_prompt_v3 | variant: 0
- method: draft_only generate-episode per seeded series (hank/alex-exe/willow); nothing persisted to the app DB
- decision: human judge picks the winner; winner recorded below after review

## Summary

| model | ok | words (h/a/w) | eval | seconds |
|---|---|---|---|---|
| llama3.1:8b | 3/3 | 103/44/108 | PASS,PASS,PASS | 46.0,33.0,40.9 |
| granite3.3:2b | 2/3 | 77/-/141 | PASS,granite3.3:2,PASS | 13.6,8.0,11.9 |

## llama3.1:8b

### hank (46.0s)
- words: 103 | evaluation: PASS | issues: none
- premise: Hank's Old Red vs. the AI-Powered Sprayer

```text
I got a new sprayer delivered today, claims it can optimize my yields with AI. But I'm not buying it. Old Red's been doing just fine without all that tech. The sprayer says I need to input all my crop data, but I'm not sure I want to give it that much control. Old Red's not exactly high-tech, but it's got a feel for this land. I'm not sure I want to trust some machine over my old girl. Old Red, what do you say we take it for a spin and see how it handles? Maybe I'll just stick with what works.
```

### alex-exe (33.0s)
- words: 44 | evaluation: PASS | issues: none
- premise: Alex.exe convinces Hank to let him optimize the community seed library's inventory management

```text
I'm telling you, Willow, my single pane of glass dashboard will revolutionize the way you manage your seed library! We can automate the cataloging, predict demand, and optimize your storage space for maximum efficiency. You'll be the most optimized seed library in the county!
```

### willow (40.9s)
- words: 108 | evaluation: PASS | issues: none
- premise: Willow's seed library faces a new challenge as the town's children start demanding high-tech gadgets instead of seeds.

```text
The seed library's been getting quieter. Kids aren't coming in like they used to. I saw Hank the other day, holding one of those new tablets, looking like a lost puppy. He said the kids are all about tech now. I thought, 'What's wrong with these kids?' But then I looked at my own hands, stained with dirt, and I realized... we're the ones who've been holding them back. Here's a little something I started in my greenhouse. It's a new strain of sunflower, with petals that change color like the seasons. Maybe if we showed them what real magic looks like, they'd come back to the library.
```


## granite3.3:2b

### hank (13.6s)
- words: 77 | evaluation: PASS | issues: none
- premise: Hank's Old Red refuses to use the new GPS system; a rival farmer offers a bet on a field trial.

```text
Hank: 'Old Red ain't got no use for them fancy GPS gizmos. He knows this land better than any map or sensor ever could.' Rival farmer: 'Well, gentlemen, we got ourselves a little contest then. See which of our methods yields the best harvest. Old Red's got his old-world wisdom, and your tractor's got its fancy tech. Let's see who gets closer to the gold standard.' Hank: 'Gold standard, huh? Sounds like a bet I can't refuse.'
```

### alex-exe (8.0s)
- FAILED: granite3.3:2b produced an unparseable episode: output is not valid JSON: Expecting ',' delimiter: line 10 column 1 (char 1458)

### willow (11.9s)
- words: 141 | evaluation: PASS | issues: none
- premise: Fallen Leaves Feast: Seedlings from discarded materials become a feast for the senses at the CreatorLab County Fair.

```text
At the heart of the CreatorLab County Fair, amidst the cacophony of laughter and the aroma of smoking meats, Willow's seedlings take center stage. 'Look closer,' she murmurs, gesturing to the unassuming mounds of verdant growth. 'These weren't meant for the soil, but they're about to transform our feast. Discarded materials, transformed with my seedlings, are about to become a culinary marvel.' As the crowd gathers, she begins to weave tales of nitrogen-fixing beans, vitamin-rich spinach, and earthy mushrooms, now grown from discarded wood chips, fabric scraps, and even old tires. With each twist of her wrist, a colorful array of salads, garnishes, and even a savory seed-crusted pork tenderloin emerges, each bite a testament to sustainability and resourcefulness. 'Seeds don't just grow plants,' Willow explains, 'they can also inspire creativity, and today, we're celebrating the feast born from discarded materials.'
```
