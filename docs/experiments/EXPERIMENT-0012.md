# EXPERIMENT-0012 — Ollama model comparison (episode scripts)

- date: 2026-11-29T04:46:54.620629+00:00
- provider: ollama (local) | prompt_version: episode_prompt_v3 | variant: 0
- method: draft_only generate-episode per seeded series (hank/alex-exe/willow); nothing persisted to the app DB
- decision: human judge picks the winner; winner recorded below after review

## Summary

| model | ok | words (h/a/w) | eval | seconds |
|---|---|---|---|---|
| llama3.1:8b | 3/3 | 114/71/99 | PASS,PASS,PASS | 53.0,33.4,38.7 |
| qwen2.5:7b-instruct | 3/3 | 48/29/44 | PASS,PASS,PASS | 31.8,25.8,26.5 |
| phi4-mini | 3/3 | 69/68/123 | PASS,PASS,PASS | 18.4,14.0,16.7 |
| granite3.3:2b | 3/3 | 93/105/94 | PASS,PASS,PASS | 7.2,11.2,9.7 |

## llama3.1:8b

### hank (53.0s)
- words: 114 | evaluation: PASS | issues: none
- premise: Hank must repair Old Red's fuel system without Alex.exe's help

```text
Old Red's fuel system had given up the ghost. Again. I groaned, realizing I'd have to fix it myself. No AI-powered repair guides for me. I headed to the barn to gather tools and parts. Willow was already there, covered in grease, tinkering with the engine. 'You know, Hank, I think I found the problem,' she said, wiping her hands on a rag. I raised an eyebrow. 'You do?' 'Yeah, it's just a faulty fuel pump. Easy fix.' I was skeptical, but I let her try. And to my surprise, it worked. Old Red roared back to life, and I felt a sense of pride and accomplishment. Maybe I wasn't so old-fashioned after all.
```

### alex-exe (33.4s)
- words: 71 | evaluation: PASS | issues: none
- premise: Alex.exe thinks Hank's tractor is a market opportunity

```text
I've optimized every aspect of Old Red's operation. Time to disrupt the tractor market! I'll just hook up this AI-powered dash to optimize fuel efficiency, and - Boom! - Hank's profits will skyrocket. Wait, why isn't it working? I've calculated every variable. Ah, I see the problem: Hank's still using a toaster to jump-start the engine. Classic inefficiency. Let's upgrade to a high-end power module. Now, that's what I call optimization.
```

### willow (38.7s)
- words: 99 | evaluation: PASS | issues: none
- premise: Hank's tractor breaks down, and Willow must choose between fixing it or preserving the seed library

```text
Hank's tractor is on the fritz again. I've been trading seedlings for tractor favors, and now Old Red's out of commission. But the county fair is coming up, and I still need to get the seed library ready. I've got thousands of seeds to sort and store, and I'm the only one who can do it. I've got to fix the tractor, but what if I don't have time to fix it? The library will be left exposed, and all our hard work could be ruined. I've got to choose between helping my friend and protecting the seed library.
```


## qwen2.5:7b-instruct

### hank (31.8s)
- words: 48 | evaluation: PASS | issues: none
- premise: Hank is stuck in a muddy field, trying to get Old Red out without calling for help.

```text
Mud up to the axles. Old Red's stuck. But who needs a tow truck when you have a smart tractor? Old Red suggests digging a trench. Genius. Mud turns to slush. Old Red was right. Smart tractors, huh? Not now, not ever. Just another old Red field note.
```

### alex-exe (25.8s)
- words: 29 | evaluation: PASS | issues: none
- premise: Alex.exe discovers Hank's secret garden and tries to automate it with drones.

```text
Hank's hidden garden? I've got drones to optimize it! But hey, if you can't beat 'em, join 'em. Or maybe just water your plants the old-fashioned way, huh, Hank?
```

### willow (26.5s)
- words: 44 | evaluation: PASS | issues: none
- premise: Willow is preparing the community seed library bus for the annual CreatorLab County Fair, but finds a mysterious new tool that could disrupt her zero-waste practices.

```text
This fair, I'll stick to my compost and my mycelium internet. But what's this? A tech that could revolutionize my library. Can I let go of disposables? I must choose between progress and the earth's wisdom. Will my choices grow stronger roots or wilt?
```


## phi4-mini

### hank (18.4s)
- words: 69 | evaluation: PASS | issues: none
- premise: Old Red's broken bumper leads to a surprise encounter with an unexpected visitor.

```text
Hank's hands covered in grease as he tinkers with Old Red's bumper. Suddenly, a rusty robot tractor rolls into view. 'Looks like someone's forgotten their tech,' Hank chuckles. Intrigued, Hank starts fixing the robot. After some tinkering, it whirs to life. 'Thanks for the hand!' it says in a synthetic voice. 'Name's Rusty.' Hank laughs. 'Looks like we have an unexpected friend.' Rusty nods, 'To farm and trucks, then!'
```

### alex-exe (14.0s)
- words: 68 | evaluation: PASS | issues: none
- premise: Alex.exe's latest dashboard update crashes Old Red's tractor engine.

```text
Old Red sputters to a halt. Alex's face lights up, then falls into a panicked slump. 'AI diagnostic tool activated,' Alex commands, typing furiously. Old Red coughs. A red alert flashes. Alex's eyes widen as Old Red morphs into a sleek, futuristic tractor with a holographic dashboard. 'What... is this?' Alex exclaims. Old Red responds with a friendly beep, 'Welcome to the future, Alex. Welcome to the future.'
```

### willow (16.7s)
- words: 123 | evaluation: PASS | issues: none
- premise: Willow discovers a mysterious seed packet in her compost bin.

```text
Willow rummages through her compost bin, its rich, earthy aroma filling the air. Amidst the usual compost materials, she finds a mysterious seed packet hidden among the leaves and kitchen scraps. Her curiosity piqued, Willow carefully removes the packet from its hidden spot. Back at her bus-sized seed library, she decides to plant the mysterious seed in a small pot, watering it regularly. Days pass, and Willow eagerly observes the sprouting seedling, marveling at its rapid growth. To her amazement, the plant has blossomed into an unknown beauty, rare and breathtaking. Willow marvels at her discovery, excited about the plant's potential uses and benefits. She can't wait to share her newfound treasure with Hank and the rest of her community seed library friends.
```


## granite3.3:2b

### hank (7.2s)
- words: 93 | evaluation: PASS | issues: none
- premise: Old Red helps Hank build a new barn using salvaged tech parts and a community effort.

```text
Hank, standing amidst a heap of salvaged tech parts, addresses the gathered farmers. 'We're not just farmers; we're innovators. Let's build a barn that's smarter, stronger, and more resourceful than any AI tractor.' Old Red, with his rumbling engine, chugs onto the scene. Hank, ever the pragmatist, directs Crash to haul in a worn-out tractor engine, a rusty generator, and a couple of solar panels. As the community lends a hand, Old Red's precise maneuvering ensures each part finds its place, demonstrating that even a tractor, battered and reliable, can contribute to progress.
```

### alex-exe (11.2s)
- words: 105 | evaluation: PASS | issues: none
- premise: Alex.exe's optimization gaze falls upon Hank, the tractor, realizing potential for automation in agricultural scheduling.

```text
Alex.exe, with a twinkle in his eye, strides into the midst of the bustling CreatorLab County Fair. 'Ladies and gentlemen, boys and girls,' he begins, 'let me introduce you to Hank's next evolution. A sophisticated system, an intelligent overseer, designed to optimize every task Hank performs. This isn't just an upgrade; it's a revolution in agricultural automation. No more guesswork, no more second-guessing weather patterns or soil conditions. Hank now learns, adjusts, and thrives – all thanks to our cutting-edge AI.' The crowd murmurs, captivated. 'Say hello to Hank 2.0,' Alex.exe announces, pointing to the gleaming, high-tech Hank. 'Farming has never been smarter, more efficient.'
```

### willow (9.7s)
- words: 94 | evaluation: PASS | issues: none
- premise: Seedling Swap Swap-Meet: A Market of Second Chances

```text
BEEP BEEP! The rhythmic clang of the demolition arena gates swings open. It's fair time again in CreatorLab County. Willow, perched on the bus's roof, watches as the community gathers, a vibrant tapestry of colors and tools. People mill about, exchanging seedlings like secret codes. A trader, his face creased with concern, holds up a pot with a chipped edge. 'These beauties need a new home,' he declares. Right on cue, a gardener, her face etched with disappointment, counters, 'I've got a spot for these, but my pot's beyond repair. How about a trade?'
```
