"""Patch narration scripts onto the checkpoint slate episodes.

EpisodeCreate has no script field, so scripts are set via PATCH. Sizes are
chosen for the Shorts renderer (15-45s cap at rate 175): shorts ~40 words,
long-form ~95-105 words.
"""
import json
import urllib.request

BASE = "http://127.0.0.1:8000"

SCRIPTS = {
    1: (
        "Sensor kits say Old Red needs an update. Old Red says the field is "
        "wet, the fence is loose, and the coffee is getting cold. So far Old "
        "Red is three for three and the kit is still in the box."
    ),
    2: (
        "Weather radio says hail by four. The fence line says something "
        "different: the corner post has been leaning since spring, and the "
        "cows have noticed. I hitch up Old Red and we haul posts and the "
        "good shovel. Alex.exe texts an app that predicts fence failures "
        "with ninety-four percent confidence. The fence told me that for "
        "free. We set the post just as hail comes down like gravel. Old Red "
        "doesn't flinch. By five the storm moves east and the post stands "
        "straight. Some forecasts you download. Some you nail in yourself."
    ),
    3: (
        "The county fair is Saturday and our float is a wagon behind Old "
        "Red, which makes Old Red the star. We haul lumber from the gravel "
        "pit and two cans of paint the color of a tractor that never "
        "existed. Crash offers fireworks. The board says no. Crash hears "
        "maybe. By Friday the wagon reads Hank's Happy Tractor Service, big "
        "enough to read from the highway. Saturday we take the parade slow "
        "and Old Red idles like it was born for this. We take third place "
        "and feed store credit. Some things you build to win. Some you "
        "build so the county has something to look at."
    ),
    4: (
        "Big news: compost is now a subscription. Our AI measures "
        "decomposition in real time and emails Hank a decision framework. "
        "Hank replied with one word. Engagement is engagement. We are "
        "calling it a pilot."
    ),
    5: (
        "Today we pitch Hank's barn the single pane of glass: one dashboard "
        "for temperature, cow sentiment, and tractor telemetry. Hank asked "
        "what it costs. I said freemium. He said the barn already has "
        "windows. Undeterred, we ran a pilot. Our pipeline ate two days of "
        "barn data and produced one insight: it is cold in the barn at "
        "night. Groundbreaking. Version two shipped actionable alerts. The "
        "alert fired at 3 a.m.: hay detected, unmoved. Hank moved it. "
        "Conversion. Some incumbents call this churn. We call it a learning "
        "journey. Barns first, silos second, the whole ag vertical by Q4."
    ),
    6: (
        "Live from the gravel pit: we are disrupting demolition. Crash "
        "breaks things for free, which is a market inefficiency, and "
        "inefficiencies are our favorite things to optimize. We signed "
        "Crash to an exclusive content deal. He broke the signing table. "
        "That is founder energy. Our team built a breakage prediction "
        "model: the object, the crowd size, and how many energy drinks "
        "Crash has had. Accuracy: one hundred percent, because Crash "
        "always breaks everything. We are calling the model perfect. Hank "
        "counts his tools afterward. We count impressions. Same energy, "
        "different metrics. Do not fight the chaos. Instrument the chaos."
    ),
    7: (
        "The bus library got a new shelf: seeds from the county fair swap. "
        "Sunflowers, slow-bolt lettuce, and a squash that volunteered all "
        "summer without being asked. The mycelium under the bus stop "
        "already networked them, quietly, the way good things happen."
    ),
    8: (
        "Under the old data center parking lot, the mycelium has been "
        "running its own internet longer than any of ours. The trees pass "
        "what they know along, root to root, patient as compost. We walked "
        "the gravel pit edge with paper bags and quiet feet. Chanterelles "
        "like the shady side. Oysters on the dead elm. Everything that "
        "breaks down gets invited back up as something else. At the bus we "
        "dried the harvest and traded starts with Hank: seedlings for "
        "tractor favors, the oldest currency there is. Alex.exe offered to "
        "optimize the forest. The forest declined through its lawyers, the "
        "moss. Nothing is waste. The slow web is always up."
    ),
    9: (
        "Compost week at the seed library. The rule is simple: everything "
        "that was alive can come back as soil, including the gadgets in "
        "the drawer nobody opens. We sorted the e-waste bin: dead phones, "
        "a cracked tablet, earbuds that only play the left channel. Those "
        "go to the recycling drive, not the heap. The heap gets the hay, "
        "the rinds, the coffee grounds, and the newspaper Alex.exe printed "
        "about his growth metrics. Layer green with brown, water it like "
        "gentle rain, and turn it when your shoulders remember how. Hank "
        "brought apple drops. Crash brought a science pumpkin. The cloud "
        "we should trust holds rain. Upgrade your soil."
    ),
}


def patch(path: str, payload: dict) -> dict:
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="PATCH",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main() -> None:
    for episode_id, script in SCRIPTS.items():
        row = patch(f"/api/episodes/{episode_id}", {"script": script})
        words = len(row["script"].split())
        print(f"ep {episode_id}: script set ({words} words)")


if __name__ == "__main__":
    main()
