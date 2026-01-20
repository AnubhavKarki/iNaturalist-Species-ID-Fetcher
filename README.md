# iNaturalist Species ID Fetcher

Fetches the latest observation ID for each species from iNaturalist API and updates a CSV file for subsequent image mining.

By default, iNaturalist API returns observations from oldest to newest. This tool queries each species with `order=desc` to get the highest (newest) ID, stores it in `max_inat_id`, and generates an updated CSV. Use this CSV in your image downloader to fetch only new observations starting from the latest known ID.

## Features

- **Async API calls** with `aiohttp` for high performance across large species lists
- **Rate limit handling** with automatic 429 detection and exponential backoff (up to 5 retries)
- **Concurrent connection limiting** (10 max) to respect iNaturalist API limits
- **License filtering** (`license=any` by default, customizable)
- **Robust error handling** with fallback to ID `0` for failed species
- **CSV input/output** with automatic `max_inat_id` column addition
- **Progress logging** showing last ID for each species

## Prerequisites

- Python 3.8+
- `species.csv` input file with `name` column (species names using underscores, e.g. `Accipiter_gentilis`)

## Installation

```bash
pip install aiohttp
```

## Usage

1. Place your `species.csv` in the same directory:
   ```
   name
   Accipiter_gentilis
   Buteo_jamaicensis
   ...
   ```

2. Run the script:
   ```bash
   python fetch_last_ids.py
   ```

3. Output `species_updated.csv` is generated with `max_inat_id` column:
   ```
   name,max_inat_id
   Accipiter_gentilis,12345678
   Buteo_jamaicensis,12345677
   ...
   ```

4. Use `species_updated.csv` in your image downloader with `min_id` parameter:
   ```
   https://api.inaturalist.org/v1/observations?
   taxon_name={species}&has[]=photos&license=any&
   order_by=id&order=desc&min_id={max_inat_id}&per_page=200
   ```

## Configuration

Edit these constants at the top of the script:

| Variable | Default | Description |
|----------|---------|-------------|
| `SPECIES_CSV` | `species.csv` | Input CSV path |
| `OUTPUT_CSV` | `species_updated.csv` | Output CSV path |
| `license_str` | `any` | iNaturalist license filter (`any`, `cc-by`, `cc-by-nc`, etc.) |

## API Details

**Endpoint**: `https://api.inaturalist.org/v1/observations`

**Query Parameters**:
```
taxon_name={species}&has[]=photos&license=any&
order_by=id&order=desc&per_page=1
```

- `order=desc`: Newest observations first (highest ID)
- `per_page=1`: Only fetch the latest observation
- Returns `0` if no observations exist for the species

## Rate Limiting

iNaturalist enforces strict rate limits:

- **Automatic handling**: 429 responses trigger exponential backoff (2^n seconds)
- **Inter-request delay**: 0.5s between species queries
- **Concurrent limit**: 10 connections max via `TCPConnector(limit=10)`
- **Timeout**: 30s per request

## Example Output

```
Accipiter_gentilis: last iNat ID = 154872391
Buteo_jamaicensis: last iNat ID = 154872389
Falco_peregrinus: last iNat ID = 154872387

Updated species CSV saved to species_updated.csv
```

## Error Handling

- **Network errors**: Retry with backoff, fallback to `0`
- **HTTP 429**: Exponential backoff up to 32s
- **Other HTTP errors**: 2s delay and retry
- **Missing CSV**: Clear error and exit
- **No observations**: `max_inat_id=0` (start from beginning)

## Integration Example

In your image downloader, use the generated CSV:

```python
import csv

with open('species_updated.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        species = row['name']
        max_id = int(row['max_inat_id'])
        url = f"https://api.inaturalist.org/v1/observations?taxon_name={species.replace(' ', '%20')}&has[]=photos&license=any&order_by=id&order=desc&min_id={max_id}&per_page=200"
        # Fetch and download images...
```

## Troubleshooting

**"Rate limited" messages**: Normal for large species lists. Script automatically waits.

**Species with ID 0**: No observations exist, or API failure (check logs).

**CSV encoding issues**: Script uses `utf-8`. Ensure your input CSV matches.

**Slow execution**: Increase `TCPConnector(limit)` cautiously, or run multiple instances with disjoint species lists.

## License

MIT License. See [LICENSE](LICENSE) for details.