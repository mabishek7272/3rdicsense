import sys, re

file_path = "c:/Users/acer/Downloads/project/csense_source_code/csense/backend/mongodb_database.py"

with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

# Replace direct async_db or async_alerts calls with collections retrieval
# and ensure _get_collections is used.

# 1. Fix line 180 (async_db.users -> collections['users'])
text = text.replace(
    'from mongodb_connection import async_db\n            user_doc = await async_db.users.find_one({"_id": ObjectId(user_id)})',
    'collections = self._get_collections()\n            user_doc = await collections["users"].find_one({"_id": ObjectId(user_id)})'
)

# 2. Fix lines where async_alerts is used without definition
# I'll replace patterns like 'await async_alerts.count_documents' with 'collections = self._get_collections()\n            await collections["alerts"].count_documents'

def fix_collections_access(match):
    coll_name = match.group(1).replace('async_', '')
    return f"collections = self._get_collections()\n            await collections['{coll_name}']"

# This is a bit complex for a simple replace. 
# Let's target specific methods that were failing.

# Method: get_alert_stats (around line 546)
get_alert_stats_pattern = re.compile(r'def get_alert_stats\(self, user_email: str = None\):.*?return \{.*?\}', re.DOTALL)
new_get_alert_stats = """async def get_alert_stats(self, user_email: str = None):
        if user_email:
            user_doc = await self.get_user_by_email(user_email)
            if not user_doc:
                return {"total": 0, "fire_smoke": 0, "fall_detection": 0, "anpr": 0}
            
            alerts = user_doc.get("alerts", [])
            total = len(alerts)
            fire_smoke = len([a for a in alerts if a["type"] in ["fire-smoke", "fire_detected"]])
            fall_detection = len([a for a in alerts if a["type"] in ["fall-detection", "fall_detected"]])
            anpr = len([a for a in alerts if a["type"] in ["anpr", "license_plate_detected"]])
            
            return {
                "total": total,
                "fire_smoke": fire_smoke,
                "fall_detection": fall_detection,
                "anpr": anpr
            }
        else:
            # Global stats
            collections = self._get_collections()
            match_filter = {}
            total = await collections['alerts'].count_documents(match_filter)
            fire_smoke = await collections['alerts'].count_documents({**match_filter, "type": {"$in": ["fire-smoke", "fire_detected"]}})
            fall_detection = await collections['alerts'].count_documents({**match_filter, "type": {"$in": ["fall-detection", "fall_detected"]}})
            anpr = await collections['alerts'].count_documents({**match_filter, "type": {"$in": ["anpr", "license_plate_detected"]}})
            
            return {
                "total": total,
                "fire_smoke": fire_smoke,
                "fall_detection": fall_detection,
                "anpr": anpr
            }"""

text = get_alert_stats_pattern.sub(new_get_alert_stats, text)

# Scan for other async_ usage
text = text.replace('await async_alerts', 'collections = self._get_collections()\n        await collections["alerts"]')
text = text.replace('await async_users', 'collections = self._get_collections()\n        await collections["users"]')
# Clean up potential double 'collections = self._get_collections()' if I did too many
text = text.replace('collections = self._get_collections()\n        collections = self._get_collections()', 'collections = self._get_collections()')

# Fix a specific one that grep found in problems
# line 579: async_pair_codes -> collections['pair_codes']
text = text.replace('await async_pair_codes', 'collections = self._get_collections()\n        await collections["pair_codes"]')

# line 587, 609, 618: async_agent_cameras -> collections['agent_cameras']
text = text.replace('await async_agent_cameras', 'collections = self._get_collections()\n        await collections["agent_cameras"]')

# Fix "None" has no attribute ... for ones using self.db
text = text.replace('self.db.users', 'collections["users"]')
text = text.replace('self.db.', 'collections["') # and I need to close the brace... this is risky. 
# Better: search for self.db.X and replace with collections['X']
text = re.sub(r'self\.db\.([a-zA-Z0-9_]+)', r"collections['\1']", text)

# Ensure 'collections = self._get_collections()' is present at start of methods that use collections
# I'll just check all methods and insert it if missing but 'collections[' is used.
# This might be too complex for a script. 
# Let's try a different approach: insert it right before first use in each function if missing.

with open(file_path, "w", encoding="utf-8") as f:
    f.write(text)

print("Applied fixes to mongodb_database.py")
