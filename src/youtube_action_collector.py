#!/usr/bin/env python3
"""
YouTube Action Video Collector
Automated collection and annotation of human action videos from YouTube.

This script searches YouTube for short videos depicting specific human actions,
collects metadata, annotates them, and exports to CSV/JSON format.
"""

import os
import sys
import json
import csv
import time
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
import re

try:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
except ImportError:
    print("ERROR: google-api-python-client not installed.")
    print("Please run: pip install -r requirements.txt")
    sys.exit(1)


# ============================================================================
# Configuration and Constants
# ============================================================================

ACTION_LABELS = [
    "a person is standing",
    "a person is sitting",
    "a person is lying down",
    "a person is walking",
    "a person is running",
    "a person is jumping",
    "a person is squatting",
    "a person is kneeling",
    "a person is bending",
    "a person is stretching",
    "a person is turning around",
    "a person is raising arm",
    "a person is lowering arm",
    "a person is waving",
    "a person is waving both arms",
    "a person is clapping",
    "a person is crossing arms",
    "a person is pointing",
    "a person is nodding head",
    "a person is shaking head",
    "a person is tilting head",
    "a person is lifting leg",
    "a person is kicking",
    "a person is stepping (single step, not walking)",
    "a person is picking up an object",
    "a person is putting down an object",
    "a person is throwing an object",
    "a person is catching an object",
    "a person is pushing an object",
    "a person is pulling an object",
    "a person is holding an object",
    "a person is carrying an object",
    "a person is opening a door/box/book",
    "a person is closing a door/box/book",
    "a person is eating",
    "a person is drinking",
    "a person is climbing stairs",
    "a person is descending stairs"
]

# Default configuration
DEFAULT_CONFIG = {
    "target_video_count": 200,
    "min_duration_seconds": 8,
    "max_duration_seconds": 15,
    "max_results_per_query": 50,
    "max_retries": 3,
    "retry_delay_seconds": 2,
    "api_quota_delay": 1,
    "output_dir": "output",
    "log_dir": "logs",
    "export_formats": ["csv", "json"],
    "videos_per_action": 6  # Target ~200 videos / 38 actions
}


# ============================================================================
# Data Models
# ============================================================================

@dataclass
class VideoMetadata:
    """Represents metadata for a collected video."""
    video_id: str
    url: str
    title: str
    channel_name: str
    publish_date: str
    duration_seconds: int
    action_label: str
    location: str = "unknown"
    setting: str = "unknown"
    confidence_score: float = 1.0
    annotation_rationale: str = ""
    description: str = ""
    view_count: int = 0
    collection_timestamp: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)


# ============================================================================
# Logger Setup
# ============================================================================

def setup_logger(log_dir: str) -> logging.Logger:
    """Set up logging configuration."""
    os.makedirs(log_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"collection_{timestamp}.log")

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )

    logger = logging.getLogger(__name__)
    logger.info(f"Logger initialized. Log file: {log_file}")
    return logger


# ============================================================================
# YouTube API Client
# ============================================================================

class YouTubeAPIClient:
    """Handles YouTube API interactions with retry logic."""

    def __init__(self, api_key: str, config: dict, logger: logging.Logger):
        """Initialize YouTube API client."""
        self.api_key = api_key
        self.config = config
        self.logger = logger
        self.youtube = None
        self._initialize_client()

    def _initialize_client(self):
        """Initialize the YouTube API client."""
        try:
            self.youtube = build('youtube', 'v3', developerKey=self.api_key)
            self.logger.info("YouTube API client initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize YouTube API client: {e}")
            raise

    def _parse_duration(self, duration_str: str) -> int:
        """Parse ISO 8601 duration string to seconds."""
        # Format: PT#M#S or PT#S
        match = re.match(r'PT(?:(\d+)M)?(?:(\d+)S)?', duration_str)
        if not match:
            return 0

        minutes = int(match.group(1) or 0)
        seconds = int(match.group(2) or 0)
        return minutes * 60 + seconds

    def _execute_with_retry(self, request, operation: str) -> Optional[dict]:
        """Execute API request with exponential backoff retry."""
        max_retries = self.config.get("max_retries", 3)
        retry_delay = self.config.get("retry_delay_seconds", 2)

        for attempt in range(max_retries):
            try:
                response = request.execute()
                time.sleep(self.config.get("api_quota_delay", 1))
                return response

            except HttpError as e:
                error_reason = e.resp.get('reason', 'Unknown')
                status_code = e.resp.status

                self.logger.warning(
                    f"{operation} failed (attempt {attempt + 1}/{max_retries}): "
                    f"HTTP {status_code} - {error_reason}"
                )

                # Don't retry on certain errors
                if status_code in [400, 401, 403, 404]:
                    self.logger.error(f"Non-retryable error: {status_code}")
                    return None

                if attempt < max_retries - 1:
                    sleep_time = retry_delay * (2 ** attempt)
                    self.logger.info(f"Retrying in {sleep_time} seconds...")
                    time.sleep(sleep_time)
                else:
                    self.logger.error(f"{operation} failed after {max_retries} attempts")
                    return None

            except Exception as e:
                self.logger.error(f"{operation} unexpected error: {e}")
                if attempt < max_retries - 1:
                    sleep_time = retry_delay * (2 ** attempt)
                    time.sleep(sleep_time)
                else:
                    return None

        return None

    def search_videos(self, query: str, max_results: int = 50) -> List[str]:
        """Search for videos matching the query."""
        self.logger.info(f"Searching for: '{query}' (max_results={max_results})")

        request = self.youtube.search().list(
            part='id',
            q=query,
            type='video',
            maxResults=min(max_results, 50),
            videoDuration='short',  # Videos less than 4 minutes
            relevanceLanguage='en',
            safeSearch='strict'
        )

        response = self._execute_with_retry(request, f"Search for '{query}'")

        if not response:
            return []

        video_ids = [item['id']['videoId'] for item in response.get('items', [])]
        self.logger.info(f"Found {len(video_ids)} videos for query: '{query}'")
        return video_ids

    def get_video_details(self, video_ids: List[str]) -> List[dict]:
        """Get detailed information for a list of video IDs."""
        if not video_ids:
            return []

        # YouTube API allows max 50 videos per request
        video_details = []

        for i in range(0, len(video_ids), 50):
            batch_ids = video_ids[i:i+50]

            request = self.youtube.videos().list(
                part='snippet,contentDetails,statistics',
                id=','.join(batch_ids)
            )

            response = self._execute_with_retry(
                request,
                f"Get details for {len(batch_ids)} videos"
            )

            if response:
                video_details.extend(response.get('items', []))

        self.logger.info(f"Retrieved details for {len(video_details)} videos")
        return video_details


# ============================================================================
# Video Collector
# ============================================================================

class ActionVideoCollector:
    """Main class for collecting and annotating action videos."""

    def __init__(self, api_key: str, config: dict = None):
        """Initialize the collector."""
        self.config = {**DEFAULT_CONFIG, **(config or {})}
        self.logger = setup_logger(self.config['log_dir'])
        self.api_client = YouTubeAPIClient(api_key, self.config, self.logger)

        self.collected_videos: List[VideoMetadata] = []
        self.failed_actions: List[Tuple[str, str]] = []  # (action, reason)
        self.video_ids_seen = set()  # Avoid duplicates

        os.makedirs(self.config['output_dir'], exist_ok=True)

    def _generate_search_queries(self, action_label: str) -> List[str]:
        """Generate multiple search query variations for an action."""
        # Extract the action verb/phrase
        action_core = action_label.replace("a person is ", "").strip()

        queries = [
            f"{action_core} short video clip",
            f"{action_core} demonstration",
            f"person {action_core} close up",
            f"{action_core} tutorial clip",
            f"human {action_core} video",
            f"{action_core} slow motion",
        ]

        return queries

    def _filter_video_by_duration(self, video_details: dict) -> bool:
        """Check if video duration is within acceptable range."""
        duration_str = video_details['contentDetails']['duration']
        duration_seconds = self.api_client._parse_duration(duration_str)

        min_dur = self.config['min_duration_seconds']
        max_dur = self.config['max_duration_seconds']

        return min_dur <= duration_seconds <= max_dur

    def _extract_location_from_metadata(self, video_details: dict) -> Tuple[str, str]:
        """Try to extract location/setting from video metadata."""
        snippet = video_details.get('snippet', {})
        description = snippet.get('description', '').lower()
        title = snippet.get('title', '').lower()

        # Simple keyword-based location detection
        location_keywords = {
            'indoor': ['indoor', 'inside', 'room', 'home', 'gym', 'studio', 'kitchen'],
            'outdoor': ['outdoor', 'outside', 'park', 'street', 'beach', 'field'],
            'gym': ['gym', 'fitness', 'workout room'],
            'home': ['home', 'house', 'living room', 'bedroom'],
            'office': ['office', 'workplace', 'desk']
        }

        combined_text = f"{title} {description}"

        for location, keywords in location_keywords.items():
            if any(kw in combined_text for kw in keywords):
                return location, location

        return "unknown", "unknown"

    def _create_video_metadata(self, video_details: dict, action_label: str) -> VideoMetadata:
        """Create VideoMetadata object from YouTube API response."""
        snippet = video_details['snippet']
        content_details = video_details['contentDetails']
        statistics = video_details.get('statistics', {})

        video_id = video_details['id']
        url = f"https://www.youtube.com/watch?v={video_id}"
        duration = self.api_client._parse_duration(content_details['duration'])
        location, setting = self._extract_location_from_metadata(video_details)

        return VideoMetadata(
            video_id=video_id,
            url=url,
            title=snippet.get('title', 'Unknown'),
            channel_name=snippet.get('channelTitle', 'Unknown'),
            publish_date=snippet.get('publishedAt', ''),
            duration_seconds=duration,
            action_label=action_label,
            location=location,
            setting=setting,
            description=snippet.get('description', '')[:200],  # First 200 chars
            view_count=int(statistics.get('viewCount', 0)),
            collection_timestamp=datetime.now().isoformat(),
            confidence_score=0.8,  # Default confidence
            annotation_rationale=f"Auto-annotated based on search query for '{action_label}'"
        )

    def collect_videos_for_action(self, action_label: str, target_count: int) -> int:
        """Collect videos for a specific action label."""
        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"Collecting videos for: {action_label}")
        self.logger.info(f"Target: {target_count} videos")
        self.logger.info(f"{'='*60}")

        collected_count = 0
        queries = self._generate_search_queries(action_label)

        for query_idx, query in enumerate(queries):
            if collected_count >= target_count:
                break

            self.logger.info(f"Query {query_idx + 1}/{len(queries)}: {query}")

            try:
                # Search for videos
                video_ids = self.api_client.search_videos(
                    query,
                    self.config['max_results_per_query']
                )

                if not video_ids:
                    self.logger.warning(f"No videos found for query: {query}")
                    continue

                # Remove already seen videos
                new_video_ids = [vid for vid in video_ids if vid not in self.video_ids_seen]

                if not new_video_ids:
                    self.logger.info("All videos already collected, trying next query")
                    continue

                # Get video details
                video_details_list = self.api_client.get_video_details(new_video_ids)

                # Filter and collect
                for video_details in video_details_list:
                    if collected_count >= target_count:
                        break

                    video_id = video_details['id']

                    # Check duration
                    if not self._filter_video_by_duration(video_details):
                        self.logger.debug(f"Skipping {video_id}: duration out of range")
                        continue

                    # Create metadata
                    metadata = self._create_video_metadata(video_details, action_label)

                    # Add to collection
                    self.collected_videos.append(metadata)
                    self.video_ids_seen.add(video_id)
                    collected_count += 1

                    self.logger.info(
                        f"  ✓ Collected [{collected_count}/{target_count}]: "
                        f"{metadata.title[:50]}... ({metadata.duration_seconds}s)"
                    )

            except Exception as e:
                self.logger.error(f"Error processing query '{query}': {e}")
                continue

        if collected_count < target_count:
            shortage = target_count - collected_count
            self.logger.warning(
                f"Could not collect enough videos for '{action_label}'. "
                f"Shortage: {shortage} videos"
            )
            self.failed_actions.append((action_label, f"Only collected {collected_count}/{target_count}"))

        return collected_count

    def collect_all_videos(self):
        """Collect videos for all action labels."""
        self.logger.info(f"\n{'#'*60}")
        self.logger.info("STARTING VIDEO COLLECTION")
        self.logger.info(f"Target total: {self.config['target_video_count']} videos")
        self.logger.info(f"Actions to collect: {len(ACTION_LABELS)}")
        self.logger.info(f"Videos per action: ~{self.config['videos_per_action']}")
        self.logger.info(f"{'#'*60}\n")

        start_time = time.time()

        for idx, action_label in enumerate(ACTION_LABELS, 1):
            self.logger.info(f"\nProgress: {idx}/{len(ACTION_LABELS)} actions")

            try:
                self.collect_videos_for_action(
                    action_label,
                    self.config['videos_per_action']
                )
            except Exception as e:
                self.logger.error(f"Failed to collect for '{action_label}': {e}")
                self.failed_actions.append((action_label, str(e)))

            # Progress update
            self.logger.info(f"Total collected so far: {len(self.collected_videos)} videos")

        elapsed_time = time.time() - start_time

        self.logger.info(f"\n{'#'*60}")
        self.logger.info("COLLECTION COMPLETE")
        self.logger.info(f"Total videos collected: {len(self.collected_videos)}")
        self.logger.info(f"Time elapsed: {elapsed_time:.2f} seconds")
        self.logger.info(f"Failed actions: {len(self.failed_actions)}")
        self.logger.info(f"{'#'*60}\n")

        # Report failed actions
        if self.failed_actions:
            self.logger.warning("\nFailed/Incomplete Actions:")
            for action, reason in self.failed_actions:
                self.logger.warning(f"  - {action}: {reason}")

    def export_to_csv(self, filename: str = None):
        """Export collected videos to CSV format."""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(
                self.config['output_dir'],
                f"action_videos_{timestamp}.csv"
            )

        if not self.collected_videos:
            self.logger.warning("No videos to export to CSV")
            return

        try:
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = [
                    'video_id', 'url', 'title', 'channel_name', 'publish_date',
                    'duration_seconds', 'action_label', 'location', 'setting',
                    'confidence_score', 'annotation_rationale', 'description',
                    'view_count', 'collection_timestamp'
                ]

                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()

                for video in self.collected_videos:
                    writer.writerow(video.to_dict())

            self.logger.info(f"✓ Exported {len(self.collected_videos)} videos to CSV: {filename}")
            return filename

        except Exception as e:
            self.logger.error(f"Failed to export CSV: {e}")
            raise

    def export_to_json(self, filename: str = None):
        """Export collected videos to JSON format."""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(
                self.config['output_dir'],
                f"action_videos_{timestamp}.json"
            )

        if not self.collected_videos:
            self.logger.warning("No videos to export to JSON")
            return

        try:
            data = {
                'metadata': {
                    'total_videos': len(self.collected_videos),
                    'collection_date': datetime.now().isoformat(),
                    'target_count': self.config['target_video_count'],
                    'failed_actions': len(self.failed_actions)
                },
                'videos': [video.to_dict() for video in self.collected_videos],
                'failed_actions': [
                    {'action': action, 'reason': reason}
                    for action, reason in self.failed_actions
                ]
            }

            with open(filename, 'w', encoding='utf-8') as jsonfile:
                json.dump(data, jsonfile, indent=2, ensure_ascii=False)

            self.logger.info(f"✓ Exported {len(self.collected_videos)} videos to JSON: {filename}")
            return filename

        except Exception as e:
            self.logger.error(f"Failed to export JSON: {e}")
            raise

    def export_all(self):
        """Export to all configured formats."""
        exported_files = []

        for fmt in self.config.get('export_formats', ['csv', 'json']):
            try:
                if fmt == 'csv':
                    file_path = self.export_to_csv()
                    exported_files.append(file_path)
                elif fmt == 'json':
                    file_path = self.export_to_json()
                    exported_files.append(file_path)
            except Exception as e:
                self.logger.error(f"Failed to export {fmt}: {e}")

        return exported_files

    def generate_summary_report(self):
        """Generate a summary report of the collection."""
        self.logger.info("\n" + "="*60)
        self.logger.info("COLLECTION SUMMARY REPORT")
        self.logger.info("="*60)

        # Overall stats
        self.logger.info(f"\nTotal videos collected: {len(self.collected_videos)}")
        self.logger.info(f"Target: {self.config['target_video_count']}")
        completion = (len(self.collected_videos) / self.config['target_video_count']) * 100
        self.logger.info(f"Completion: {completion:.1f}%")

        # Videos per action
        action_counts = {}
        for video in self.collected_videos:
            action_counts[video.action_label] = action_counts.get(video.action_label, 0) + 1

        self.logger.info(f"\nVideos per action label:")
        for action in ACTION_LABELS:
            count = action_counts.get(action, 0)
            status = "✓" if count > 0 else "✗"
            self.logger.info(f"  {status} {action}: {count} videos")

        # Failed actions
        if self.failed_actions:
            self.logger.info(f"\nFailed/Incomplete actions: {len(self.failed_actions)}")
            for action, reason in self.failed_actions:
                self.logger.info(f"  - {action}: {reason}")

        self.logger.info("\n" + "="*60)


# ============================================================================
# Main Execution
# ============================================================================

def main():
    """Main entry point for the script."""
    print("="*60)
    print("YouTube Action Video Collector")
    print("="*60)

    # Get API key
    api_key = os.environ.get('YOUTUBE_API_KEY')

    if not api_key:
        print("\nERROR: YouTube API key not found!")
        print("Please set the YOUTUBE_API_KEY environment variable:")
        print("  export YOUTUBE_API_KEY='your-api-key-here'")
        print("\nSee README.md for instructions on obtaining an API key.")
        sys.exit(1)

    # Load custom config if exists
    config_file = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    custom_config = {}

    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                custom_config = json.load(f)
            print(f"✓ Loaded custom configuration from {config_file}")
        except Exception as e:
            print(f"Warning: Could not load config file: {e}")

    # Initialize collector
    print("\nInitializing collector...")
    collector = ActionVideoCollector(api_key, custom_config)

    # Collect videos
    try:
        collector.collect_all_videos()

        # Export results
        print("\nExporting results...")
        exported_files = collector.export_all()

        # Generate summary
        collector.generate_summary_report()

        # Print exported files
        print("\n" + "="*60)
        print("EXPORTED FILES:")
        for file_path in exported_files:
            print(f"  ✓ {file_path}")
        print("="*60)

        print("\n✓ Collection complete!")

        # Exit with appropriate code
        if len(collector.collected_videos) >= collector.config['target_video_count'] * 0.9:
            sys.exit(0)  # Success
        else:
            print("\nWARNING: Did not reach 90% of target video count")
            sys.exit(1)  # Partial success

    except KeyboardInterrupt:
        print("\n\nCollection interrupted by user")
        print(f"Collected {len(collector.collected_videos)} videos before interruption")

        # Save what we have
        if collector.collected_videos:
            print("Saving collected videos...")
            collector.export_all()

        sys.exit(130)

    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
