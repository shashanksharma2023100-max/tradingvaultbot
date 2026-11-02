"""
Update Minecraft Store Data in Firebase
This script reads the local store_config.json and updates the minecraft section in Firebase
"""
import asyncio
import json
import os
import sys
from dotenv import load_dotenv

# Set UTF-8 encoding for Windows
if sys.platform == "win32":
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Load environment variables
load_dotenv()

# Initialize Firebase
from firebase_client import initialize_firebase, get_store_config, set_store_config

async def update_minecraft_data():
    """Update Minecraft store data in Firebase from local JSON"""

    # Initialize Firebase
    print("Initializing Firebase...")
    db = initialize_firebase()
    if not db:
        print("X Failed to initialize Firebase. Check your .env credentials.")
        return

    # Load local store config
    print("Loading local store_config.json...")
    try:
        with open("data_files/store_config.json", "r", encoding="utf-8") as f:
            local_config = json.load(f)
    except Exception as e:
        print(f"X Error loading local config: {e}")
        return

    # Get current Firebase config
    print("Loading current Firebase store config...")
    firebase_config = await get_store_config()

    # Update minecraft section
    if "minecraft" in local_config:
        print("Updating Minecraft data in Firebase...")
        firebase_config["minecraft"] = local_config["minecraft"]

        # Update banner config for minecraft if exists
        if "banner_configs" in local_config and "minecraft_style_1" in local_config["banner_configs"]:
            if "banner_configs" not in firebase_config:
                firebase_config["banner_configs"] = {}
            firebase_config["banner_configs"]["minecraft_style_1"] = local_config["banner_configs"]["minecraft_style_1"]

        # Save to Firebase
        print("Saving to Firebase...")
        success = await set_store_config(firebase_config)

        if success:
            print("OK Minecraft store data updated successfully in Firebase!")
            minecraft_data = local_config["minecraft"]
            print(f"OK Found {len(minecraft_data['items'])} Minecraft items")
            print(f"OK Account features: {len(minecraft_data.get('account_features', []))}")
            print(f"OK Banner URL: {minecraft_data.get('banner_url', 'None')}")
            print("\nItems updated:")
            for item in minecraft_data["items"]:
                if not item.get("is_section_header"):
                    section = item.get("section", "main")
                    print(f"  - [{section}] {item.get('emoji', '⛏️')} {item['name']} - INR {item['inr']}/USD {item['usd']}")
        else:
            print("X Failed to save to Firebase")
    else:
        print("X No minecraft section found in local store_config.json")


if __name__ == "__main__":
    asyncio.run(update_minecraft_data())
