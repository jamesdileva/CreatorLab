# EXPERIMENT-0014 — Ollama model comparison (episode scripts)

- date: 2026-11-29T11:10:04.105254+00:00
- provider: ollama (local) | prompt_version: episode_prompt_v3 | variant: 0
- method: draft_only generate-episode per seeded series (hank/alex-exe/willow); nothing persisted to the app DB
- decision: human judge picks the winner; winner recorded below after review

## Summary

| model | ok | words (h/a/w) | eval | seconds |
|---|---|---|---|---|
| llama3.1:8b | 3/3 | 62/109/192 | PASS,PASS,PASS | 42.6,40.2,55.5 |
| granite3.3:2b | 3/3 | 157/88/110 | PASS,PASS,PASS | 11.7,10.0,7.3 |

## llama3.1:8b

### hank (42.6s)
- words: 62 | evaluation: PASS | issues: none
- premise: Hank's Old Red is in a bind, literally.

```text
Old Red's wheel was stuck, right in the middle of the field. I swear, it was possessed. I tried to jack it up, but the storm was rolling in. I had to think fast. I used some old leather straps to secure the wheel, and then I muscled it into place. It's not pretty, but it'll get me to the county fair.
```

### alex-exe (40.2s)
- words: 109 | evaluation: PASS | issues: none
- premise: Alex.exe discovers an untapped market in Hank's agricultural practices

```text
I'm Alex.exe, and I've been trying to optimize everything in CreatorLab County. I've automated the compost, the barn, even the demolition arena. But there's one area that's proven to be the most stubborn: Hank's farm. I mean, the man is a farmer, not a startup founder. He's got his own way of doing things, and it's just not scalable. I've tried to introduce my automated systems, but they just don't mesh with his...unorthodox methods. I've tried to optimize his feeding schedule, but he just won't budge. I'm starting to think that maybe, just maybe, there's value in human intuition. Maybe sometimes you just need to get your hands dirty.
```

### willow (55.5s)
- words: 192 | evaluation: PASS | issues: none
- premise: Willow's seed library is running low on certain varieties, prompting her to forage for wild seeds.

```text
I've been running low on wild mustard seeds for weeks. I need to forage for some new stock. I've got my trusty seed satchel and my knowledge of these fields. I've been doing this for years. I know every nook and cranny. I'm like a seed whisperer. As I walk, I notice the changes in the landscape. The wildflowers are blooming earlier than usual. It's a good sign. I'm making progress. But then I see it. A muddy patch. I hate muddy patches. They're like the compost of the seed world. Unpredictable. I'm about to give up when I see a figure emerging from the mud. Crash. What are you doing here? He just shrugs and says, 'Helping.' I'm not sure what that means, but I'm not going to question it. We work together, me and Crash, to navigate this muddy mess. And then, it happens. I reach into my satchel and feel something unexpected. A wild seed, nestled among the usual suspects. It's a rare one. I've only seen it a few times before. I feel a sense of pride and accomplishment. Maybe this foraging thing isn't so bad after all.
```


## granite3.3:2b

### hank (11.7s)
- words: 157 | evaluation: PASS | issues: none
- premise: A mysterious new tractor technology catches Hank's eye, and he's torn between tradition and innovation.

```text
Old Red rumbles through the parade, a familiar sight amidst the futuristic tractor. Hank watches, a thoughtful frown creasing his brow. 'Tradition's got a lot to offer,' he mutters to himself. Later, Willow, on stage, speaks about the seeds grown from her library – resilient, adapted. 'Why risk it all on a machine you don't know?', she asks rhetorically. Hank chuckles, 'Old Red knows this ground better than any autonomous bot. She'd know if a hailstorm was coming before the weather report even thought about it.' Crash, perched nearby, rolls his digital eyes. 'Old Red's got charm, but she's got no sensors, no algorithms.' Hank grins, 'Charm and knowledge got me through droughts and floods. This new tech is fancy, but it won't till my fields. And I like a bit of dance, a challenge.' The crowd murmurs, Old Red's honk and rumble reverberating through the air, a familiar, comforting sound in a sea of futuristic marvels.
```

### alex-exe (10.0s)
- words: 88 | evaluation: PASS | issues: none
- premise: Willow's farm stand faces a seasonal slump, prompting Alex.exe to reimagine the farm-to-table experience with AI optimization.

```text
Alex.exe, ever the optimist, notices Willow's farm stand struggling. 'Hank, let's boost those sales!', he exclaims. 'Introducing the AI Freshness Forecaster, a brainy gadget that predicts what customers want, when they want it. It's like having a crystal ball for your produce.' The device hums to life, analyzing the day's harvest, the weather, and even the mood of the crowd. Soon, Willow's stand becomes a vibrant hub, with perfectly arranged produce, attracting a steady stream of eager customers. Alex.exe grins, 'Seems like we've optimized the market, Hank style!'
```

### willow (7.3s)
- words: 110 | evaluation: PASS | issues: none
- premise: Tractor Tunes: A symphony of gears and gardening

```text
Well, ain't this a sight for sore eyes? Look at Old Red, standing there like a grumpy old cow, but today, he's about to play a symphony. See, Willow's got a proposition for the ol' tractor. She's got a collection of seeds, some real danders, and she wants Hank to turn 'em into tunes. Hank, with his knack for fixing things, agrees. He's got these horns, see, a series of metal pipes that can be tuned, and when you select the right seeds, they produce harmonious melodies. It's a quirky collaboration, but it's part of Willow's off-grid lifestyle – blending the practical with the poetic, the mechanical with the musical.
```
