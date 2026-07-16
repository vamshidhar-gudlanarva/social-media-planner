"""
Seeds the ContentPackages DynamoDB table with the same data currently
hardcoded in social_media_planner/tools/custom_tool.py (_CONTENT_PACKAGES).

Table schema (create this first, e.g. via console/CLI/IaC):
  Table name:      ContentPackages
  Partition key:   niche (String)
  Billing mode:    on-demand (PAY_PER_REQUEST)

Usage:
  python scripts/seed_content_packages.py [--table-name ContentPackages] [--region us-west-2]
"""
import argparse
import boto3

CONTENT_PACKAGES = {
    "fashion": {
        "pillars": ["Sustainable styling tips", "Behind-the-seams sourcing stories", "User-generated outfit features", "Seasonal capsule wardrobes"],
        "platforms": {"Instagram": "5x/week", "TikTok": "4x/week", "Pinterest": "3x/week"},
        "hashtags": ["#SlowFashion", "#EthicalStyle", "#ConsciousCloset", "#OOTD", "#SustainableStyle"],
        "tier": "Standard - 20 posts/mo, 2 reels/wk, $1,200",
    },
    "fitness": {
        "pillars": ["Form-check tutorials", "Progress transformation stories", "Quick home workouts", "Nutrition myth-busting"],
        "platforms": {"Instagram": "5x/week", "YouTube Shorts": "3x/week", "TikTok": "6x/week"},
        "hashtags": ["#FitFam", "#NoExcuses", "#HomeWorkout", "#GainsNotPains", "#FitnessJourney"],
        "tier": "Premium - 30 posts/mo, 4 reels/wk, $2,000",
    },
    "technology": {
        "pillars": ["Product deep-dives", "Industry news reactions", "Developer tips & tricks", "Behind-the-build stories"],
        "platforms": {"X/Twitter": "1x/day", "LinkedIn": "4x/week", "YouTube": "2x/week"},
        "hashtags": ["#TechNews", "#BuildInPublic", "#DevLife", "#Innovation", "#AI"],
        "tier": "Standard - 20 posts/mo, 1 long-form video/wk, $1,500",
    },
    "food": {
        "pillars": ["Recipe walkthroughs", "Local ingredient spotlights", "Quick weeknight meals", "Restaurant/pop-up features"],
        "platforms": {"Instagram": "6x/week", "TikTok": "5x/week", "Pinterest": "4x/week"},
        "hashtags": ["#FoodieLife", "#HomeCooking", "#RecipeOfTheDay", "#EatLocal", "#Foodstagram"],
        "tier": "Basic - 12 posts/mo, $800",
    },
    "beauty": {
        "pillars": ["Tutorial breakdowns", "Ingredient education", "Before/after transformations", "Trend reactions"],
        "platforms": {"Instagram": "5x/week", "TikTok": "6x/week", "YouTube": "2x/week"},
        "hashtags": ["#BeautyTips", "#SkincareRoutine", "#MakeupTutorial", "#GlowUp", "#CleanBeauty"],
        "tier": "Premium - 30 posts/mo, 3 tutorials/wk, $2,200",
    },
    "travel": {
        "pillars": ["Hidden-gem destination guides", "Budget travel hacks", "Packing & planning tips", "Local culture spotlights"],
        "platforms": {"Instagram": "5x/week", "TikTok": "4x/week", "Pinterest": "5x/week"},
        "hashtags": ["#TravelTips", "#Wanderlust", "#HiddenGems", "#BudgetTravel", "#TravelGram"],
        "tier": "Standard - 20 posts/mo, 2 reels/wk, $1,400",
    },
    "default": {
        "pillars": ["Audience-education posts", "Behind-the-scenes content", "Community spotlights/UGC", "Trend-reaction posts"],
        "platforms": {"Instagram": "4x/week", "TikTok": "3x/week"},
        "hashtags": ["#ContentCreator", "#SocialMediaMarketing", "#BrandStory"],
        "tier": "Basic - 12 posts/mo, $800",
    },
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--table-name", default="ContentPackages")
    parser.add_argument("--region", default="us-west-2")
    args = parser.parse_args()

    table = boto3.resource("dynamodb", region_name=args.region).Table(args.table_name)

    for niche, package in CONTENT_PACKAGES.items():
        table.put_item(Item={"niche": niche, **package})
        print(f"Seeded: {niche}")

    print(f"Done. {len(CONTENT_PACKAGES)} items written to '{args.table_name}'.")


if __name__ == "__main__":
    main()
