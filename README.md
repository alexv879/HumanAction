# YouTube Action Video Collector

Automated collection and annotation of human action videos from YouTube for machine learning training datasets.

## Overview

This tool automatically searches YouTube, collects short videos (8-15 seconds) depicting specific human actions, and annotates them with action labels. It's designed to build training datasets for action recognition models with minimal manual intervention.

### Features

- ✅ **Automated YouTube Search**: Uses YouTube Data API v3 to search for action videos
- ✅ **Smart Filtering**: Filters videos by duration (8-15 seconds) and relevance
- ✅ **38 Action Labels**: Comprehensive set of atomic human actions
- ✅ **Robust Error Handling**: Automatic retry with exponential backoff
- ✅ **Duplicate Prevention**: Tracks collected videos to avoid duplicates
- ✅ **Multiple Export Formats**: CSV and JSON output
- ✅ **Detailed Logging**: Complete logs for debugging and monitoring
- ✅ **Configurable**: Easy customization via config file
- ✅ **Progress Tracking**: Real-time progress updates during collection

## Action Labels

The tool collects videos for 38 distinct human actions:

```
Postures: standing, sitting, lying down
Movements: walking, running, jumping, squatting, kneeling
Body Actions: bending, stretching, turning around
Arm Actions: raising arm, lowering arm, waving, waving both arms, clapping, crossing arms, pointing
Head Actions: nodding head, shaking head, tilting head
Leg Actions: lifting leg, kicking, stepping
Object Interactions: picking up, putting down, throwing, catching, pushing, pulling, holding, carrying
Door/Container Actions: opening, closing
Daily Activities: eating, drinking
Stair Actions: climbing stairs, descending stairs
```

## Prerequisites

- Python 3.7 or higher
- YouTube Data API v3 key
- Internet connection

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/HumanAction.git
cd HumanAction
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Or using a virtual environment (recommended):

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Obtain YouTube API Key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the **YouTube Data API v3**:
   - Navigate to "APIs & Services" > "Library"
   - Search for "YouTube Data API v3"
   - Click "Enable"
4. Create credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "API Key"
   - Copy the generated API key
5. (Optional but recommended) Restrict the API key:
   - Click on the API key to edit
   - Under "API restrictions", select "Restrict key"
   - Choose "YouTube Data API v3"
   - Save

### 4. Set Up API Key

**Option A: Environment Variable (Recommended)**

```bash
export YOUTUBE_API_KEY='your-api-key-here'
```

For permanent setup, add to your shell profile (`~/.bashrc`, `~/.zshrc`, etc.):

```bash
echo 'export YOUTUBE_API_KEY="your-api-key-here"' >> ~/.bashrc
source ~/.bashrc
```

**Option B: Create .env file**

Create a `.env` file in the project root:

```bash
YOUTUBE_API_KEY=your-api-key-here
```

Then modify the script to load from .env (add `python-dotenv` to requirements).

## Usage

### Basic Usage

Run the collector with default settings:

```bash
python src/youtube_action_collector.py
```

This will:
- Collect ~200 videos across 38 action labels
- Filter for 8-15 second videos
- Export to both CSV and JSON formats
- Save outputs to the `output/` directory
- Save logs to the `logs/` directory

### Custom Configuration

Edit `config.json` to customize behavior:

```json
{
  "target_video_count": 200,
  "min_duration_seconds": 8,
  "max_duration_seconds": 15,
  "max_results_per_query": 50,
  "videos_per_action": 6,
  "export_formats": ["csv", "json"]
}
```

**Configuration Options:**

| Parameter | Description | Default |
|-----------|-------------|---------|
| `target_video_count` | Total videos to collect | 200 |
| `min_duration_seconds` | Minimum video duration | 8 |
| `max_duration_seconds` | Maximum video duration | 15 |
| `max_results_per_query` | Results per search query | 50 |
| `max_retries` | Retry attempts for failed API calls | 3 |
| `retry_delay_seconds` | Initial retry delay (exponential backoff) | 2 |
| `api_quota_delay` | Delay between API calls | 1 |
| `videos_per_action` | Target videos per action label | 6 |
| `export_formats` | Output formats (csv, json, or both) | ["csv", "json"] |

## Output Format

### CSV Format

Each row contains:

| Column | Description |
|--------|-------------|
| `video_id` | YouTube video ID |
| `url` | Full YouTube URL |
| `title` | Video title |
| `channel_name` | Channel that uploaded the video |
| `publish_date` | Publication date (ISO format) |
| `duration_seconds` | Video duration in seconds |
| `action_label` | Assigned action label |
| `location` | Detected location (indoor/outdoor/gym/etc.) |
| `setting` | Detected setting |
| `confidence_score` | Annotation confidence (0-1) |
| `annotation_rationale` | Explanation for annotation |
| `description` | Video description (first 200 chars) |
| `view_count` | Number of views |
| `collection_timestamp` | When the video was collected |

### JSON Format

```json
{
  "metadata": {
    "total_videos": 200,
    "collection_date": "2025-11-20T12:00:00",
    "target_count": 200,
    "failed_actions": 2
  },
  "videos": [
    {
      "video_id": "abc123",
      "url": "https://www.youtube.com/watch?v=abc123",
      "title": "Person Walking Tutorial",
      "channel_name": "Example Channel",
      "publish_date": "2024-01-15T10:30:00Z",
      "duration_seconds": 10,
      "action_label": "a person is walking",
      "location": "outdoor",
      "setting": "outdoor",
      "confidence_score": 0.8,
      "annotation_rationale": "Auto-annotated based on search query",
      "description": "Tutorial showing proper walking form...",
      "view_count": 15000,
      "collection_timestamp": "2025-11-20T12:15:30"
    }
  ],
  "failed_actions": [
    {
      "action": "a person is tilting head",
      "reason": "Only collected 3/6 videos"
    }
  ]
}
```

## Error Handling & Retry Logic

The tool implements robust error handling:

### Automatic Retry
- **Exponential Backoff**: Failed API calls retry with increasing delays (2s, 4s, 8s, ...)
- **Max Retries**: Configurable retry attempts (default: 3)
- **Smart Error Detection**: Differentiates between retryable and non-retryable errors

### Error Types
- **Network Errors**: Automatically retried
- **API Quota Errors**: Logged and retried after delay
- **Invalid Videos**: Skipped with logging
- **Missing Metadata**: Handled gracefully with default values

### Logging
All operations are logged to:
- Console (real-time progress)
- Log file in `logs/collection_YYYYMMDD_HHMMSS.log`

## Troubleshooting

### Common Issues

**1. "ERROR: YouTube API key not found"**
```bash
# Set the environment variable
export YOUTUBE_API_KEY='your-api-key-here'
```

**2. "quota exceeded" error**
- YouTube API has a daily quota (10,000 units/day by default)
- One search uses ~100 units, video details use ~1 unit
- Collecting 200 videos uses approximately 1,500-2,500 units
- Solution: Wait 24 hours or request quota increase from Google

**3. "No videos found" for certain actions**
- Some actions are rare on YouTube
- The tool will log these and continue with other actions
- Check the logs for specific failure reasons

**4. "ModuleNotFoundError: No module named 'googleapiclient'"**
```bash
pip install -r requirements.txt
```

**5. Videos are too long/short**
- Adjust `min_duration_seconds` and `max_duration_seconds` in `config.json`
- Note: YouTube's "short" filter returns videos < 4 minutes

### API Quota Management

To check your quota usage:
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Navigate to "APIs & Services" > "Dashboard"
3. Click on "YouTube Data API v3"
4. View quota usage and limits

## Project Structure

```
HumanAction/
├── src/
│   └── youtube_action_collector.py  # Main collection script
├── output/                            # Generated datasets (CSV/JSON)
├── logs/                              # Collection logs
├── config.json                        # Configuration file
├── requirements.txt                   # Python dependencies
├── README.md                          # This file
└── examples/                          # Example output files
    ├── example_dataset.csv
    └── example_dataset.json
```

## Extending the Tool

### Adding New Action Labels

Edit `ACTION_LABELS` in `src/youtube_action_collector.py`:

```python
ACTION_LABELS = [
    # ... existing labels ...
    "a person is dancing",
    "a person is swimming",
]
```

### Customizing Search Queries

Modify `_generate_search_queries()` method to create better search terms:

```python
def _generate_search_queries(self, action_label: str) -> List[str]:
    action_core = action_label.replace("a person is ", "").strip()
    queries = [
        f"{action_core} tutorial",
        f"{action_core} demonstration",
        # Add your custom query patterns
    ]
    return queries
```

### Adding Custom Filters

Add custom filtering logic in `collect_videos_for_action()`:

```python
# Example: Filter by view count
if video_details['statistics'].get('viewCount', 0) < 1000:
    continue  # Skip low-view videos
```

## Batch Processing

For collecting large datasets, run in batches:

```bash
# Collect first batch
python src/youtube_action_collector.py

# Wait for quota reset (or use different API key)
# Then run again - duplicate detection prevents re-collection
python src/youtube_action_collector.py
```

## Performance Tips

1. **Optimize API Calls**: Increase `api_quota_delay` if hitting rate limits
2. **Parallel Collection**: Run multiple instances with different action subsets
3. **Resume Collection**: The tool tracks collected videos; rerunning continues from where it left off
4. **Filter Early**: Strict duration filtering reduces wasted API quota

## Citation

If you use this tool in your research, please cite:

```bibtex
@software{youtube_action_collector,
  title={YouTube Action Video Collector},
  author={Your Name},
  year={2025},
  url={https://github.com/yourusername/HumanAction}
}
```

## License

[Specify your license here, e.g., MIT, Apache 2.0, etc.]

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check the troubleshooting section above
- Review the logs in `logs/` directory

## Disclaimer

This tool is for research and educational purposes. Users must:
- Comply with YouTube's Terms of Service
- Respect copyright and fair use guidelines
- Obtain necessary permissions for commercial use
- Follow Google API usage policies

## Acknowledgments

- YouTube Data API v3 by Google
- google-api-python-client library
- Action label set inspired by common action recognition datasets (e.g., Kinetics, AVA)

---

**Last Updated**: November 2025
