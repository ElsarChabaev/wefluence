"""Rank the fictional demo creators for a demo campaign under every goal preset.

PYTHONPATH=packages/engine/src python examples/match_demo.py
"""

from wefluence_engine import CampaignGoal, MatchingEngine, Requirements
from wefluence_engine.samples import demo_campaign_oat_drink, demo_creators


def main() -> None:
    engine = MatchingEngine()
    for creator in demo_creators():
        engine.upsert(creator)

    campaign = demo_campaign_oat_drink()
    print(f"Campaign: {campaign.name}\n")

    for goal in CampaignGoal:
        print(f"── goal: {goal.value}")
        for rank, m in enumerate(engine.match(campaign, "creator", goal=goal), start=1):
            print(f"  {rank}. {m.name:<16} {m.explain()}")
        print()

    req = Requirements(platforms={"youtube"}, min_followers=30_000)
    print("── with hard requirements: YouTube, ≥ 30k followers")
    for m in engine.match(campaign, "creator", requirements=req):
        print(f"  {m.name:<16} fit {m.fit_score}")


if __name__ == "__main__":
    main()
