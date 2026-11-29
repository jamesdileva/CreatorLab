"""Seed the first real calibration slate: 3 series x 3 episodes.

Usage (repo root, backend running):
    python scripts/seed_checkpoint_slate.py
Creates episodes with premises (topic bucket) and scripts sized short (<60s)
or long (>60s) so the checkpoint's format bucket has both.
"""
import json
import urllib.request

BASE = "http://127.0.0.1:8000"

HANK_SHORT = (
    "Sensor kits say Old Red needs an update. Old Red says the field is wet, "
    "the fence is loose, and the coffee is getting cold. So far Old Red is "
    "three for three and the kit is still in the box."
)
HANK_LONG_1 = (
    "Weather radio says hail by four o'clock. The fence line says something "
    "different. It says fix the corner post before the storm gets here, because "
    "the corner post has been leaning since spring and the cows have noticed.\n"
    "I hitch up Old Red and we haul posts, a bag of concrete mix, and the "
    "good shovel, the one that hasn't been borrowed and lost yet.\n"
    "The sky over the gravel pit turns the color of a bad paint job. Alex.exe "
    "texts me an app that predicts fence failures with ninety-four percent "
    "confidence. The fence already told me that for free, and it was right in "
    "April, and it is right now.\n"
    "We set the post, pour the mix, and get the wire tight just as the first "
    "hail comes down like gravel from a dump truck. Old Red doesn't flinch. "
    "The app, as far as I know, does not have a hail plan.\n"
    "By five the storm moves east and the corner post stands straight. The "
    "cows come back out like nothing happened. Some forecasts you download. "
    "Some you nail in yourself."
)
HANK_LONG_2 = (
    "The county fair is Saturday and our float is a wagon behind Old Red, "
    "which technically makes Old Red the star. The fair board wants themes. "
    "I want paint that dries before noon.\n"
    "We haul lumber from the gravel pit sale pile and two cans of paint the "
    "color of a John Deere that never existed. Crash offers fireworks for the "
    "reveal. The fair board says no. Crash hears maybe.\n"
    "By Friday the wagon reads HANK'S HAPPY TRACTOR SERVICE in letters big "
    "enough to read from the highway. Willow brings seedlings for the bed, "
    "which is nicer than it sounds, and the wagon rolls.\n"
    "Saturday, we take the parade slow. Kids wave. Old Red idles like it was "
    "born for this, which it wasn't, but don't tell it that. We take third "
    "place. First and second went to floats with motors that start on the "
    "first try.\n"
    "Third place gets a ribbon and fifty dollars of feed store credit, which "
    "in this county is basically prize money. Some things you build to win. "
    "Some you build so the county has something to look at."
)
ALEX_SHORT = (
    "Big news: compost is now a subscription. Our AI measures decomposition "
    "in real time and emails Hank a decision framework. Hank replied with one "
    "word. Engagement is engagement. We are calling it a pilot."
)
ALEX_LONG_1 = (
    "Quick housekeeping: this channel now has a content calendar, a KPI tree, "
    "and a north star metric. The north star is hay. Ha. No. The north star "
    "is growth, but hay is a strong leading indicator.\n"
    "Today we pitch Hank's barn the single pane of glass. One dashboard. "
    "Temperature, humidity, cow sentiment, and a unified feed of tractor "
    "telemetry. Hank asked what the glass pane costs. I said freemium. He "
    "said the barn already has windows.\n"
    "Undeterred, we ran a pilot. Our pipeline ingested two days of barn data "
    "and produced one insight: it is cold in the barn at night. Groundbreaking. "
    "The barn confirmed this every winter since 1987.\n"
    "Alex.exe does not get discouraged. Alex.exe iterates. We shipped version "
    "two with actionable alerts. The alert fired at 3 a.m.: hay detected, "
    "unmoved. Hank moved it. Conversion.\n"
    "Some incumbents call this churn. We call it a learning journey. The "
    "roadmap is clear: barns first, silos second, the entire agricultural "
    "vertical by Q4. Send this to someone who still uses a spreadsheet."
)
ALEX_LONG_2 = (
    "Live from the gravel pit: we are disrupting demolition. Crash breaks "
    "things for free, which is a market inefficiency, and market "
    "inefficiencies are our favorite things to Optimize.\n"
    "We signed Crash to an exclusive content deal with stretch goals and a "
    "noise clause. He broke the signing table. That is what we call founder "
    "energy.\n"
    "Our data team built a breakage prediction model. It inputs the object, "
    "the crowd size, and how many energy drinks Crash has had. It predicts "
    "what breaks first and when. Accuracy so far: one hundred percent, "
    "because Crash always breaks everything, which makes the model either "
    "perfect or useless. We are calling it perfect.\n"
    "At the derby, the toaster-powered Old Red jump-start made the highlight "
    "reel. Hank counts his tools afterward. We count impressions. Same energy, "
    "different metrics.\n"
    "The takeaway for founders: when somebody hands you a market that already "
    "runs on chaos, do not fight the chaos. Instrument the chaos. Monetize "
    "the replay. The gravel pit is our growth engine. More on that after the "
    "invoice from Crash's lawyer clears."
)
WILLOW_SHORT = (
    "The bus library got a new shelf: seeds from the county fair swap. "
    "Sunflowers, slow-bolt lettuce, and a squash that volunteered all summer "
    "without being asked. The mycelium under the bus stop already networked "
    "them, quietly, the way good things happen."
)
WILLOW_LONG_1 = (
    "Under the old data center parking lot, the mycelium has been running "
    "its own internet longer than any of ours. No outages. No login. The "
    "trees just pass what they know along, root to root, patient as compost.\n"
    "We walked the gravel pit edge with paper bags and quiet feet. Chanterelles "
    "like the shady side. Oysters on the dead elm. Everything that breaks "
    "down gets invited back up as something else. That is the whole design "
    "pattern.\n"
    "Back at the bus, we dried the harvest on racks made from old shelf "
    "boards and traded starts with Hank, seedlings for tractor favors, which "
    "is the oldest currency there is. Alex.exe offered to optimize the "
    "forest. The forest declined, politely, through its lawyers, the moss.\n"
    "Here is what the network knows that we keep forgetting: nothing is "
    "waste. The storm-downed branch becomes the path. The failed crop feeds "
    "next year's soil. Even the data center's dead grass is a nursery now.\n"
    "Take a jar, take a walk, take a spore print. The slow web is always "
    "up. You only have to put your hands in the dirt to log on."
)
WILLOW_LONG_2 = (
    "Compost week at the seed library. The rule is simple: everything that "
    "was alive can come back as soil, and that includes the gadgets in the "
    "drawer nobody opens.\n"
    "We sorted the e-waste bin together: dead phones, a tablet with a cracked "
    "face, earbuds that only play the left channel of somebody else's "
    "opinions. Those go to the recycling drive at the fair, not the heap. "
    "The heap gets the hay, the rinds, the coffee grounds, and the newspaper "
    "Alex.exe printed about his growth metrics.\n"
    "Layer green with brown, water it like a gentle rain, and turn it when "
    "your shoulders remember how. In six weeks it smells like rain on stone, "
    "and in six months it is black gold that grows the tomatoes nobody can "
    "sell you a subscription for.\n"
    "Hank brought his apple drops. Crash brought a, quote, science pumpkin, "
    "end quote, that had seen things. It went in deep and the pile has been "
    "quietly glowing warm ever since, which is compost working, not a "
    "problem, probably.\n"
    "The lesson under the bus awning: the cloud we should trust holds rain. "
    "Upgrade your soil. Nothing about you needs to be replaced, only "
    "returned, and made useful, and loved back to life."
)

# (series_id, title, premise, synopsis=hook, script)
# Premises deliberately use the audience pools' interest vocabulary
# (farming/trucks/weather, AI/startups/automation, gardening/DIY/cooking),
# and synopses are written as hooks of deliberately varied strength so the
# simulator has real signal to rank on.
EPISODES = [
    (1, "Old Red vs the Sensor Kit",
     "Farming wisdom, trucks, and weather beats a sensor subscription kit.",
     "One tractor, zero apps! Farming wins again",
     HANK_SHORT),
    (1, "Fence Before the Storm",
     "Weather says hail; farming says the fence gets fixed first.",
     "Can one fence post survive the hail storm?",
     HANK_LONG_1),
    (1, "The Fair Float",
     "Trucks, paint, and the county fair parade: a farming community float.",
     "Building the fair float in one weekend with two trucks and old paint",
     HANK_LONG_2),
    (2, "Compost as a Service",
     "AI and startups meet compost: automation turns decay into a dashboard.",
     "AI compost automation! Day 30 results",
     ALEX_SHORT),
    (2, "One Pane of Glass Barn",
     "Startups promise automation dashboards; the barn already has habits.",
     "One dashboard to rule the barn? Our automation pilot went sideways",
     ALEX_LONG_1),
    (2, "Disrupting the Gravel Pit",
     "AI disruption at the demolition derby: automation, gadgets, one subscription.",
     "We gave Crash 9 gadgets and a demolition automation budget",
     ALEX_LONG_2),
    (3, "The Mycelium Internet",
     "Gardening underground: the mycelium network runs the outdoors on fungal time.",
     "The internet was invented underground! Spore proof inside",
     WILLOW_SHORT),
    (3, "Trading Starts at the Bus",
     "DIY seed library on a bus: gardening, markets, and tools for favors.",
     "Trade 3 seedlings for a tractor favor?",
     WILLOW_LONG_1),
    (3, "Compost Week",
     "DIY cooking scraps and old gadgets composted into gardening soil.",
     "What 6 weeks of compost teaches about tech",
     WILLOW_LONG_2),
]


def post(path: str, payload: dict) -> dict:
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


SERIES = [
    (1, "Old Red Field Notes", "Hank: practical farm wisdom, dry humor"),
    (2, "Optimize Everything", "Alex.exe: startup jargon meets rural reality"),
    (3, "Seed Library Sessions", "Willow: permaculture and slow living from the bus"),
]


def main() -> None:
    existing = json.loads(urllib.request.urlopen(BASE + "/api/series").read())
    have = {(s["creator_id"], s["name"]) for s in existing}
    for creator_id, name, description in SERIES:
        if (creator_id, name) not in have:
            row = post("/api/series", {
                "creator_id": creator_id, "name": name,
                "description": description,
            })
            print(f"+ series {row['id']}: {name}")
    for series_id, title, premise, synopsis, script in EPISODES:
        row = post(f"/api/series/{series_id}/episodes", {
            "title": title, "premise": premise, "synopsis": synopsis,
            "script": script,
        })
        print(f"+ ep {row['id']}: series {series_id} — {title}")


if __name__ == "__main__":
    main()
