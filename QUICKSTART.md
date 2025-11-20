# Quick Start Guide

Get started with the YouTube Action Video Collector in 5 minutes!

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Get YouTube API Key

1. Visit [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable "YouTube Data API v3"
4. Create credentials → API Key
5. Copy the API key

## Step 3: Set API Key

```bash
export YOUTUBE_API_KEY='your-api-key-here'
```

## Step 4: Run the Collector

```bash
python src/youtube_action_collector.py
```

That's it! The script will:
- Search YouTube for action videos
- Collect ~200 videos (8-15 seconds each)
- Filter by duration and relevance
- Export to `output/action_videos_TIMESTAMP.csv` and `.json`

## Expected Output

```
============================================================
YouTube Action Video Collector
============================================================

✓ Loaded custom configuration from config.json

Initializing collector...

############################################################
STARTING VIDEO COLLECTION
Target total: 200 videos
Actions to collect: 38
Videos per action: ~6
############################################################

============================================================
Collecting videos for: a person is standing
Target: 6 videos
============================================================

Query 1/6: standing short video clip
Found 50 videos for query: 'standing short video clip'
  ✓ Collected [1/6]: Person Standing Posture Tutorial... (10s)
  ✓ Collected [2/6]: How to Stand Correctly... (12s)
  ...

Total collected so far: 6 videos
...
```

## Output Files

Check the `output/` directory:

```bash
ls output/
# action_videos_20251120_123045.csv
# action_videos_20251120_123045.json
```

## View Results

**CSV:**
```bash
head output/action_videos_*.csv
```

**JSON:**
```bash
cat output/action_videos_*.json | python -m json.tool | head -50
```

## Customize Collection

Edit `config.json`:

```json
{
  "target_video_count": 100,     // Collect fewer videos
  "videos_per_action": 3,        // Reduce per-action target
  "min_duration_seconds": 5,     // Accept shorter videos
  "max_duration_seconds": 20     // Accept longer videos
}
```

## Troubleshooting

**API Key Error?**
```bash
echo $YOUTUBE_API_KEY  # Should show your key
```

**Import Error?**
```bash
pip install --upgrade google-api-python-client
```

**No Videos Found?**
- Check your internet connection
- Verify API key is valid
- Check YouTube API quota in Google Cloud Console

## Next Steps

- Review the full [README.md](README.md) for detailed documentation
- Check [examples/](examples/) for sample output format
- Customize search queries in `src/youtube_action_collector.py`
- Add new action labels to extend the dataset

## API Quota Usage

Collecting 200 videos typically uses:
- ~1,500-2,500 API units (out of 10,000 daily quota)
- Runs in 10-30 minutes depending on network speed
- Safe to run multiple times per day

## Need Help?

- Check logs: `tail -f logs/collection_*.log`
- Review [README.md](README.md) troubleshooting section
- Verify API quota: [Google Cloud Console](https://console.cloud.google.com/)

---

Happy collecting! 🎥✨
