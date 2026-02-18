

import requests
import json
from datetime import datetime
import time

def get_comprehensive_channel_data(channel_id, api_key):
    """
    Fetch comprehensive YouTube channel data including videos, playlists, and more.
    """
    all_data = {
        'channel_info': None,
        'videos': [],
        'playlists': [],
        'comments_sample': [],
        'metadata': {
            'fetched_at': datetime.now().isoformat(),
            'channel_id': channel_id
        }
    }
    
    # 1. Get detailed channel information
    print("📊 Fetching channel information...")
    channel_url = "https://www.googleapis.com/youtube/v3/channels"
    channel_params = {
        'part': 'snippet,contentDetails,statistics,brandingSettings,status,topicDetails',
        'id': channel_id,
        'key': api_key
    }
    
    try:
        response = requests.get(channel_url, params=channel_params)
        response.raise_for_status()
        channel_data = response.json()
        
        if 'items' not in channel_data or len(channel_data['items']) == 0:
            print("❌ Channel not found!")
            return None
        
        all_data['channel_info'] = channel_data['items'][0]
        uploads_playlist_id = channel_data['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        
        # Display basic info
        stats = channel_data['items'][0]['statistics']
        print(f"✓ Channel: {channel_data['items'][0]['snippet']['title']}")
        print(f"  Subscribers: {stats.get('subscriberCount', 'Hidden')}")
        print(f"  Videos: {stats['videoCount']}")
        print(f"  Views: {stats['viewCount']}")
        
    except Exception as e:
        print(f"❌ Error fetching channel info: {e}")
        return None
    
    # 2. Get all videos with detailed information
    print("\n🎥 Fetching all videos (this may take a while)...")
    videos = []
    next_page_token = None
    page_count = 0
    
    while True:
        playlist_params = {
            'part': 'snippet,contentDetails',
            'playlistId': uploads_playlist_id,
            'maxResults': 50,
            'key': api_key
        }
        
        if next_page_token:
            playlist_params['pageToken'] = next_page_token
        
        try:
            response = requests.get(
                "https://www.googleapis.com/youtube/v3/playlistItems",
                params=playlist_params
            )
            response.raise_for_status()
            data = response.json()
            
            video_ids = [item['contentDetails']['videoId'] for item in data.get('items', [])]
            
            # Get detailed video statistics
            if video_ids:
                video_details = get_video_details(video_ids, api_key)
                videos.extend(video_details)
            
            page_count += 1
            print(f"  Page {page_count}: {len(videos)} videos fetched so far...")
            
            next_page_token = data.get('nextPageToken')
            if not next_page_token:
                break
            
            time.sleep(0.5)  # Rate limiting
            
        except Exception as e:
            print(f"❌ Error fetching videos: {e}")
            break
    
    all_data['videos'] = videos
    print(f"✓ Total videos fetched: {len(videos)}")
    
    # 3. Get all playlists
    print("\n📚 Fetching playlists...")
    playlists = get_all_playlists(channel_id, api_key)
    all_data['playlists'] = playlists
    print(f"✓ Playlists fetched: {len(playlists)}")
    
    # 4. Get sample comments from recent videos
    print("\n💬 Fetching sample comments from recent videos...")
    if videos:
        recent_video_ids = [v['id'] for v in videos[:5]]  # Last 5 videos
        comments = get_sample_comments(recent_video_ids, api_key)
        all_data['comments_sample'] = comments
        print(f"✓ Comments fetched: {len(comments)}")
    
    return all_data


def get_video_details(video_ids, api_key):
    """
    Get detailed information for multiple videos.
    """
    videos_url = "https://www.googleapis.com/youtube/v3/videos"
    params = {
        'part': 'snippet,contentDetails,statistics,status,topicDetails',
        'id': ','.join(video_ids),
        'key': api_key
    }
    
    try:
        response = requests.get(videos_url, params=params)
        response.raise_for_status()
        data = response.json()
        return data.get('items', [])
    except Exception as e:
        print(f"❌ Error fetching video details: {e}")
        return []


def get_all_playlists(channel_id, api_key):
    """
    Get all playlists from the channel.
    """
    playlists = []
    next_page_token = None
    
    while True:
        params = {
            'part': 'snippet,contentDetails,status',
            'channelId': channel_id,
            'maxResults': 50,
            'key': api_key
        }
        
        if next_page_token:
            params['pageToken'] = next_page_token
        
        try:
            response = requests.get(
                "https://www.googleapis.com/youtube/v3/playlists",
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            playlists.extend(data.get('items', []))
            
            next_page_token = data.get('nextPageToken')
            if not next_page_token:
                break
            
            time.sleep(0.5)
            
        except Exception as e:
            print(f"❌ Error fetching playlists: {e}")
            break
    
    return playlists


def get_sample_comments(video_ids, api_key, max_per_video=10):
    """
    Get sample comments from videos.
    """
    all_comments = []
    
    for video_id in video_ids:
        params = {
            'part': 'snippet',
            'videoId': video_id,
            'maxResults': max_per_video,
            'order': 'relevance',
            'key': api_key
        }
        
        try:
            response = requests.get(
                "https://www.googleapis.com/youtube/v3/commentThreads",
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            comments = [{
                'video_id': video_id,
                'comment': item['snippet']['topLevelComment']['snippet']
            } for item in data.get('items', [])]
            
            all_comments.extend(comments)
            time.sleep(0.5)
            
        except Exception as e:
            # Comments might be disabled
            continue
    
    return all_comments


def save_comprehensive_data(data, output_file=None):
    """
    Save comprehensive data with organized structure.
    """
    if output_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        channel_name = data['channel_info']['snippet']['title'].replace(' ', '_')
        output_file = f"youtube_full_data_{channel_name}_{timestamp}.json"
    
    # Save main file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Complete data saved to: {output_file}")
    
    # Also save separate files for easier analysis
    base_name = output_file.replace('.json', '')
    
    # Save videos separately
    videos_file = f"{base_name}_videos_only.json"
    with open(videos_file, 'w', encoding='utf-8') as f:
        json.dump(data['videos'], f, indent=2, ensure_ascii=False)
    print(f"✅ Videos data saved to: {videos_file}")
    
    # Create a summary report
    create_summary_report(data, f"{base_name}_summary.txt")
    
    return output_file


def create_summary_report(data, filename):
    """
    Create a human-readable summary report.
    """
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("YOUTUBE CHANNEL DATA SUMMARY\n")
        f.write("=" * 60 + "\n\n")
        
        # Channel info
        channel = data['channel_info']
        stats = channel['statistics']
        f.write(f"Channel: {channel['snippet']['title']}\n")
        f.write(f"Handle: @{channel['snippet']['customUrl']}\n")
        f.write(f"Created: {channel['snippet']['publishedAt']}\n")
        f.write(f"\nStatistics:\n")
        f.write(f"  Subscribers: {stats.get('subscriberCount', 'Hidden')}\n")
        f.write(f"  Total Views: {stats['viewCount']}\n")
        f.write(f"  Total Videos: {stats['videoCount']}\n")
        
        # Video analysis
        if data['videos']:
            f.write(f"\n\nVideo Analysis ({len(data['videos'])} videos):\n")
            f.write("-" * 40 + "\n")
            
            total_views = sum(int(v['statistics'].get('viewCount', 0)) for v in data['videos'])
            total_likes = sum(int(v['statistics'].get('likeCount', 0)) for v in data['videos'])
            total_comments = sum(int(v['statistics'].get('commentCount', 0)) for v in data['videos'])
            
            f.write(f"  Total Views: {total_views:,}\n")
            f.write(f"  Total Likes: {total_likes:,}\n")
            f.write(f"  Total Comments: {total_comments:,}\n")
            f.write(f"  Avg Views per Video: {total_views // len(data['videos']):,}\n")
            
            # Top 5 videos by views
            sorted_videos = sorted(data['videos'], 
                                 key=lambda x: int(x['statistics'].get('viewCount', 0)), 
                                 reverse=True)
            
            f.write("\n  Top 5 Videos by Views:\n")
            for i, video in enumerate(sorted_videos[:5], 1):
                views = video['statistics'].get('viewCount', 0)
                f.write(f"    {i}. {video['snippet']['title'][:50]}... ({views} views)\n")
        
        # Playlists
        if data['playlists']:
            f.write(f"\n\nPlaylists ({len(data['playlists'])}):\n")
            f.write("-" * 40 + "\n")
            for playlist in data['playlists']:
                f.write(f"  - {playlist['snippet']['title']} ({playlist['contentDetails']['itemCount']} videos)\n")
        
        f.write("\n" + "=" * 60 + "\n")
    
    print(f"✅ Summary report saved to: {filename}")


# Main execution
if __name__ == "__main__":
    # Your credentials
    API_KEY = ""
    CHANNEL_ID = "UCUIBlWXG4TFCHLiY-4sKoiw"  # Your channel ID
    
    print("🚀 Starting comprehensive YouTube data fetch...\n")
    
    # Fetch all data
    comprehensive_data = get_comprehensive_channel_data(CHANNEL_ID, API_KEY)
    
    if comprehensive_data:
        # Save everything
        save_comprehensive_data(comprehensive_data)
        
        print("\n✅ All done! You now have:")
        print("   1. Complete JSON with all data")
        print("   2. Separate videos JSON file")
        print("   3. Human-readable summary report")
    else:
        print("\n❌ Failed to fetch data. Please check your API key and channel ID.")