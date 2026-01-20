import csv
import asyncio
import aiohttp
from aiohttp import ClientSession, ClientTimeout, TCPConnector
import os
import time

SPECIES_CSV = "species.csv"           # your input CSV
OUTPUT_CSV = "species_updated.csv"    # new CSV with max_inat_id

async def fetch_last_id(session: ClientSession, species_name, license_str="any"):
    """
    Fetch the latest iNaturalist observation ID for a species.
    Returns 0 if no observations exist.
    Implements retry + exponential backoff to handle rate limiting.
    """
    species_name_clean = species_name.replace("_", " ")
    url = (
        f"https://api.inaturalist.org/v1/observations?"
        f"taxon_name={species_name_clean}&has[]=photos&license={license_str}"
        f"&order_by=id&order=desc&per_page=1"
    )

    retries = 5
    for attempt in range(retries):
        try:
            async with session.get(url) as resp:
                if resp.status == 429:
                    wait = 2 ** attempt
                    print(f"[429] Rate limited for {species_name}. Waiting {wait}s...")
                    await asyncio.sleep(wait)
                    continue
                elif resp.status != 200:
                    print(f"[{resp.status}] Unexpected response for {species_name}")
                    await asyncio.sleep(2)
                    continue

                data = await resp.json()
                results = data.get("results", [])
                return results[0]["id"] if results else 0

        except Exception as e:
            wait = 2 ** attempt
            print(f"ERROR fetching {species_name}: {e}. Retrying in {wait}s...")
            await asyncio.sleep(wait)

    print(f"Failed to fetch last ID for {species_name}, setting 0")
    return 0

async def update_species_csv():
    if not os.path.exists(SPECIES_CSV):
        print(f"ERROR: {SPECIES_CSV} not found")
        return

    # Read species CSV
    species_list = []
    with open(SPECIES_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            species_list.append(row)
            if "max_inat_id" not in row:
                row["max_inat_id"] = 0

    # Setup aiohttp session
    timeout = ClientTimeout(total=30)
    connector = TCPConnector(limit=10)  # limit concurrent requests
    async with ClientSession(timeout=timeout, connector=connector) as session:
        for row in species_list:
            species_name = row["name"]
            last_id = await fetch_last_id(session, species_name)
            row["max_inat_id"] = last_id
            print(f"{species_name}: last iNat ID = {last_id}")
            await asyncio.sleep(0.5)  # small delay to avoid rate limits

    # Write updated CSV
    fieldnames = list(species_list[0].keys())
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(species_list)

    print(f"\nUpdated species CSV saved to {OUTPUT_CSV}")

if __name__ == "__main__":
    asyncio.run(update_species_csv())