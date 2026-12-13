# EXPERIMENT-0013 — Ollama model comparison (episode scripts)

- date: 2026-11-29T11:06:51.694456+00:00
- provider: ollama (local) | prompt_version: episode_prompt_v3 | variant: 0
- method: draft_only generate-episode per seeded series (hank/alex-exe/willow); nothing persisted to the app DB
- decision: human judge picks the winner; winner recorded below after review

## Summary

| model | ok | words (h/a/w) | eval | seconds |
|---|---|---|---|---|
| llama3.1:8b | 3/3 | 75/106/71 | PASS,PASS,PASS | 51.3,41.0,32.9 |
| granite3.3:2b | 2/3 | -/95/109 | granite3.3:2,PASS,PASS | 10.2,10.6,12.0 |

## llama3.1:8b

### hank (51.3s)
- words: 75 | evaluation: PASS | issues: none
- premise: Hank's tractor, Old Red, gets a mechanical issue that challenges his DIY skills and forces him to seek outside help.

```text
Old Red's engine sputtered to a stop in the middle of harvest season. I couldn't just leave her there. I had to get her fixed. I trudged towards Alex.exe's headquarters, the last place I wanted to be. 'Alex, my trusty Old Red's engine is busted.' He raised an eyebrow. 'You want me to fix it?' I nodded, begrudgingly. He worked some magic, and Old Red roared back to life. 'Guess I owe you one, Alex.'
```

### alex-exe (41.0s)
- words: 106 | evaluation: PASS | issues: none
- premise: Alex.exe sees an opportunity to optimize Hank's tractor maintenance

```text
Hank's Tractor Tired. I saw Hank's Old Red tractor parked near the community seed library. I had an idea: automate tractor maintenance. I built a dashboard to track Hank's maintenance schedule. Alex.exe's Optimization Plan. I showed it to Hank, but he was skeptical. 'It's a little too... automated,' he said. I didn't understand. I thought I'd optimized his maintenance schedule. Oil, But Not Quite Right. I went to check the oil level on Old Red. It was... off. Hank was right. My optimization had added an extra zero to the maintenance interval. The tractor was due for oil change yesterday. And the engine was still running.
```

### willow (32.9s)
- words: 71 | evaluation: PASS | issues: none
- premise: Hank's Old Red tractor breaks down, and Willow must decide whether to trade seeds or fix the engine.

```text
Hank's Old Red sputtered to a halt on the demo arena's edge. Willow knew I'd promised seedlings for favors. But I'd also promised to keep the land running. I couldn't trade away what my community needed most – seedlings, or a tractor? I hesitated, then chose my seeds. But as I watched Hank struggle to start Old Red, I realized I'd have to fix it. And what a fix it'd be.
```


## granite3.3:2b

### hank (10.2s)
- FAILED: granite3.3:2b produced an unparseable episode: output is not valid JSON: Expecting ',' delimiter: line 18 column 1 (char 1746)

### alex-exe (10.6s)
- words: 95 | evaluation: PASS | issues: none
- premise: Hank's Tractor Talent Show

```text
Alex.exe, voice brimming with optimism, announces, 'Hank's going to the County Fair tractor talent show! My AI's going to optimize him for precision farming routines, making him a star!' The garage buzzes with activity. Alex.exe configures sensors, tunes engines, and recalibrates Hank's AI, imagining a tractor that's not just a workhorse, but a performance artist. Showday arrives, and Hank, now a precision tractor, takes the stage. His AI expertly navigates field obstacles, planting seeds with laser precision, and harvesting at optimal times. The audience is captivated, and Hank, with synchronized movements, becomes a crowd favorite.
```

### willow (12.0s)
- words: 109 | evaluation: PASS | issues: none
- premise: A chance encounter leads Willow to a new gardening challenge, testing her belief in the mycelial network.

```text
Willow ambled through the community garden, lush with greenery, yet now overgrown and desolate. The air hummed with residents' shared worry. 'What's ailing our gardens?' one voice asked. Willow's eyes landed on a hidden pond, its murky surface a stark contrast to the thriving foliage. 'Pollution,' she murmured, tracing the runoff from nearby industrial sites. 'Mycelial network, huh?' she chuckled, envisioning the network's potential. 'Let's see if it can cleanse this pond, too.' She sketched a plan: integrate the pond into a natural filtration system, combining wetland plants and bio-remediation methods. 'Traditional and innovative,' she mused, a twinkle in her eye. 'Nature's own design, if you'll pardon the analogy.'
```
