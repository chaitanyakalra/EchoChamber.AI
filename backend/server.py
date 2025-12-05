# from pydoc import doc
# from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
# from fastapi.responses import FileResponse
# from dotenv import load_dotenv
# from starlette.middleware.cors import CORSMiddleware
# from motor.motor_asyncio import AsyncIOMotorClient
# import os
# import logging
# from pathlib import Path
# from pydantic import BaseModel, Field, ConfigDict
# from typing import List, Optional, Dict, Any
# import uuid
# from datetime import datetime, timezone
# import json
# import asyncio
# import re
# from urllib.parse import urlparse, parse_qs

# # Google API imports
# from googleapiclient.discovery import build
# from googleapiclient.errors import HttpError
# import google.generativeai as genai

# ROOT_DIR = Path(__file__).parent
# load_dotenv(ROOT_DIR / '.env')

# # API Keys
# YOUTUBE_API_KEY = os.environ.get('YOUTUBE_API_KEY')
# GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

# # Configure Gemini
# genai.configure(api_key=GEMINI_API_KEY)

# # MongoDB connection
# # mongo_url = os.environ['MONGO_URL']
# # client = AsyncIOMotorClient(mongo_url)
# # db = client[os.environ['DB_NAME']]
# analyses_storage = {}

# # Create the main app without a prefix
# app = FastAPI(title="EchoChamber.AI", description="YouTube Comment Analysis API")

# # Create a router with the /api prefix
# api_router = APIRouter(prefix="/api")

# # YouTube API client
# youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)


# # Define Models
# class AnalysisRequest(BaseModel):
#     youtube_url: str

# class CommentAnalysis(BaseModel):
#     comment_id: str
#     text: str
#     sentiment: str  # positive, negative, neutral
#     stance: str     # supportive, opposing, neutral
#     emotion: str    # joy, anger, fear, sadness, surprise, neutral
#     toxicity_score: float  # 0.0 to 1.0

# class AnalysisResult(BaseModel):
#     model_config = ConfigDict(extra="ignore")
    
#     id: str = Field(default_factory=lambda: str(uuid.uuid4()))
#     youtube_url: str
#     video_id: str
#     video_title: str
#     total_comments: int
#     analyzed_comments: int
#     echo_score: float  # 0.0 to 1.0 (higher = more echo chamber)
#     dominant_stance: str
#     average_toxicity: float
#     sentiment_distribution: Dict[str, int]
#     stance_distribution: Dict[str, int]
#     emotion_distribution: Dict[str, int]
#     comments: List[CommentAnalysis]
#     created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
#     status: str = "completed"  # processing, completed, failed

# class AnalysisCreate(BaseModel):
#     youtube_url: str

# # Helper Functions
# def extract_video_id(youtube_url: str) -> str:
#     """Extract video ID from various YouTube URL formats"""
#     patterns = [
#         r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([^&\n?#]+)',
#         r'(?:https?://)?(?:www\.)?youtu\.be/([^&\n?#]+)',
#         r'(?:https?://)?(?:www\.)?youtube\.com/embed/([^&\n?#]+)',
#         r'(?:https?://)?(?:www\.)?youtube\.com/v/([^&\n?#]+)'
#     ]
    
#     for pattern in patterns:
#         match = re.search(pattern, youtube_url)
#         if match:
#             return match.group(1)
    
#     # If no pattern matches, maybe it's just the video ID
#     if len(youtube_url) == 11 and youtube_url.isalnum():
#         return youtube_url
    
#     raise ValueError("Invalid YouTube URL format")

# async def fetch_youtube_comments(video_id: str, max_comments: int = 20) -> tuple[str, List[Dict]]:
#     """Fetch comments from YouTube video (mix of top and recent)"""
#     try:
#         # Get video details
#         video_response = youtube.videos().list(
#             part='snippet',
#             id=video_id
#         ).execute()
        
#         if not video_response['items']:
#             raise ValueError("Video not found")
        
#         video_title = video_response['items'][0]['snippet']['title']
        
#         comments = []
        
#         # Fetch top comments (first half)
#         try:
#             top_comments_request = youtube.commentThreads().list(
#                 part='snippet',
#                 videoId=video_id,
#                 order='relevance',
#                 maxResults=min(100, max_comments // 2),
#                 textFormat='plainText'
#             )
            
#             while top_comments_request and len(comments) < max_comments // 2:
#                 response = top_comments_request.execute()
                
#                 for item in response['items']:
#                     if len(comments) >= max_comments // 2:
#                         break
                    
#                     comment = item['snippet']['topLevelComment']['snippet']
#                     comments.append({
#                         'id': item['id'],
#                         'text': comment['textDisplay'],
#                         'author': comment['authorDisplayName'],
#                         'published_at': comment['publishedAt'],
#                         'like_count': comment.get('likeCount', 0)
#                     })
                
#                 if 'nextPageToken' in response and len(comments) < max_comments // 2:
#                     top_comments_request = youtube.commentThreads().list(
#                         part='snippet',
#                         videoId=video_id,
#                         order='relevance',
#                         maxResults=min(100, (max_comments // 2) - len(comments)),
#                         pageToken=response['nextPageToken'],
#                         textFormat='plainText'
#                     )
#                 else:
#                     break
#         except HttpError as e:
#             if e.resp.status == 403:
#                 # Comments disabled, try to get recent comments only
#                 pass
        
#         # Fetch recent comments (second half)
#         try:
#             recent_comments_request = youtube.commentThreads().list(
#                 part='snippet',
#                 videoId=video_id,
#                 order='time',
#                 maxResults=min(100, max_comments - len(comments)),
#                 textFormat='plainText'
#             )
            
#             while recent_comments_request and len(comments) < max_comments:
#                 response = recent_comments_request.execute()
                
#                 for item in response['items']:
#                     if len(comments) >= max_comments:
#                         break
                    
#                     # Avoid duplicates
#                     if item['id'] not in [c['id'] for c in comments]:
#                         comment = item['snippet']['topLevelComment']['snippet']
#                         comments.append({
#                             'id': item['id'],
#                             'text': comment['textDisplay'],
#                             'author': comment['authorDisplayName'],
#                             'published_at': comment['publishedAt'],
#                             'like_count': comment.get('likeCount', 0)
#                         })
                
#                 if 'nextPageToken' in response and len(comments) < max_comments:
#                     recent_comments_request = youtube.commentThreads().list(
#                         part='snippet',
#                         videoId=video_id,
#                         order='time',
#                         maxResults=min(100, max_comments - len(comments)),
#                         pageToken=response['nextPageToken'],
#                         textFormat='plainText'
#                     )
#                 else:
#                     break
#         except HttpError as e:
#             if e.resp.status == 403 and not comments:
#                 raise ValueError("Comments are disabled for this video")
        
#         return video_title, comments
        
#     except HttpError as e:
#         if e.resp.status == 403:
#             raise ValueError("Comments are disabled for this video or API quota exceeded")
#         elif e.resp.status == 404:
#             raise ValueError("Video not found")
#         else:
#             raise ValueError(f"YouTube API error: {e.resp.status}")

# async def analyze_comment_with_gemini(comment_text: str) -> Dict[str, Any]:
#     """Analyze a single comment using Gemini API"""
#     try:
#         model = genai.GenerativeModel('gemini-2.5-flash')
        
#         prompt = f"""
#         Analyze this YouTube comment and respond with ONLY a valid JSON object, no other text:

#         Comment: "{comment_text[:500]}"

#         Return only this JSON structure:
#         {{"sentiment": "positive", "stance": "supportive", "emotion": "joy", "toxicity_score": 0.1}}

#         Rules:
#         - sentiment: "positive" OR "negative" OR "neutral"
#         - stance: "supportive" OR "opposing" OR "neutral" 
#         - emotion: "joy" OR "anger" OR "fear" OR "sadness" OR "surprise" OR "neutral"
#         - toxicity_score: number between 0.0 and 1.0

#         Respond with ONLY the JSON object, no explanations or additional text.
#         """
        
#         response = model.generate_content(prompt)
#         response_text = response.text.strip()
        
#         # Log the raw response for debugging
#         logging.info(f"Gemini raw response: {response_text}")
        
#         # Try to extract JSON from response
#         try:
#             # First try direct JSON parsing
#             result = json.loads(response_text)
#         except json.JSONDecodeError:
#             # If direct parsing fails, try to extract JSON from markdown code blocks
#             import re
            
#             # Try to extract JSON from markdown code blocks ```json ... ```
#             json_match = re.search(r'```json\s*\n?(.*?)\n?```', response_text, re.DOTALL)
#             if json_match:
#                 json_content = json_match.group(1).strip()
#                 result = json.loads(json_content)
#             else:
#                 # Try to find any JSON-like structure
#                 json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
#                 if json_match:
#                     result = json.loads(json_match.group(0))
#                 else:
#                     raise ValueError("No valid JSON found in response")
        
#         # Validate and normalize response
#         result['sentiment'] = result.get('sentiment', 'neutral').lower()
#         result['stance'] = result.get('stance', 'neutral').lower()
#         result['emotion'] = result.get('emotion', 'neutral').lower()
#         result['toxicity_score'] = max(0.0, min(1.0, float(result.get('toxicity_score', 0.0))))
        
#         return result
        
#     except Exception as e:
#         logging.error(f"Error analyzing comment with Gemini: {str(e)}")
#         logging.error(f"Comment was: {comment_text[:100]}...")
#         # Return default analysis if Gemini fails
#         return {
#             'sentiment': 'neutral',
#             'stance': 'neutral', 
#             'emotion': 'neutral',
#             'toxicity_score': 0.0
#         }

# def calculate_echo_score(analyzed_comments: List[CommentAnalysis]) -> float:
#     """Calculate echo chamber score (0.0 to 1.0)"""
#     if not analyzed_comments:
#         return 0.0
    
#     # Factors that contribute to echo chamber behavior:
    
#     # 1. Stance homogeneity (higher = more echo chamber)
#     stance_counts = {'supportive': 0, 'opposing': 0, 'neutral': 0}
#     for comment in analyzed_comments:
#         stance_counts[comment.stance] += 1
    
#     total_non_neutral = stance_counts['supportive'] + stance_counts['opposing']
#     if total_non_neutral == 0:
#         stance_homogeneity = 0.5  # All neutral = medium echo score
#     else:
#         # Calculate how skewed the distribution is
#         dominant_stance = max(stance_counts['supportive'], stance_counts['opposing'])
#         stance_homogeneity = dominant_stance / total_non_neutral
    
#     # 2. Sentiment polarization (extreme positive or negative, less neutral)
#     sentiment_counts = {'positive': 0, 'negative': 0, 'neutral': 0}
#     for comment in analyzed_comments:
#         sentiment_counts[comment.sentiment] += 1
    
#     neutral_ratio = sentiment_counts['neutral'] / len(analyzed_comments)
#     sentiment_polarization = 1.0 - neutral_ratio  # Higher when less neutral
    
#     # 3. Low toxicity variance (everyone agrees, even if toxic)
#     toxicity_scores = [comment.toxicity_score for comment in analyzed_comments]
#     avg_toxicity = sum(toxicity_scores) / len(toxicity_scores)
#     toxicity_variance = sum((score - avg_toxicity) ** 2 for score in toxicity_scores) / len(toxicity_scores)
#     toxicity_homogeneity = max(0.0, 1.0 - toxicity_variance)  # Lower variance = higher homogeneity
    
#     # Combine factors (weighted)
#     echo_score = (
#         stance_homogeneity * 0.5 +           # 50% weight on stance agreement
#         sentiment_polarization * 0.3 +       # 30% weight on sentiment polarization  
#         toxicity_homogeneity * 0.2           # 20% weight on toxicity homogeneity
#     )
    
#     return min(1.0, max(0.0, echo_score))

# # API Routes
# @api_router.get("/")
# async def root():
#     return {"message": "EchoChamber.AI API - YouTube Comment Analysis"}

# @api_router.post("/analyze", response_model=AnalysisResult)
# async def analyze_youtube_video(request: AnalysisRequest, background_tasks: BackgroundTasks):
#     """Start analysis of YouTube video comments"""
#     try:
#         # Extract video ID
#         video_id = extract_video_id(request.youtube_url)
        
#         # Create analysis record
#         analysis_id = str(uuid.uuid4())
        
#         # Create initial result
#         initial_result = AnalysisResult(
#             id=analysis_id,
#             youtube_url=request.youtube_url,
#             video_id=video_id,
#             video_title="Processing...",
#             total_comments=0,
#             analyzed_comments=0,
#             echo_score=0.0,
#             dominant_stance="processing",
#             average_toxicity=0.0,
#             sentiment_distribution={},
#             stance_distribution={},
#             emotion_distribution={},
#             comments=[],
#             status="processing"
#         )
        
#         # Save to storage - FIX HERE
#         doc = initial_result.model_dump()
#         doc['created_at'] = doc['created_at'].isoformat()
#         doc['comments'] = []  # Ensure empty list
#         analyses_storage[analysis_id] = doc
        
#         # Start background processing
#         background_tasks.add_task(process_video_analysis, analysis_id, request.youtube_url, video_id)
        
#         return initial_result
        
#     except ValueError as e:
#         raise HTTPException(status_code=400, detail=str(e))
#     except Exception as e:
#         logging.error(f"Error in analyze endpoint: {str(e)}")
#         raise HTTPException(status_code=500, detail="Internal server error")

# async def process_video_analysis(analysis_id: str, youtube_url: str, video_id: str):
#     """Background task to process video analysis"""
#     try:
#         # Fetch comments (demo mode: 20 comments due to Gemini API rate limits)
#         video_title, comments = await fetch_youtube_comments(video_id, max_comments=20)
        
#         # Analyze comments with Gemini
#         analyzed_comments = []
        
#         for i, comment in enumerate(comments):
#             try:
#                 logging.info(f"Analyzing comment {i+1}/{len(comments)}: {comment['text'][:50]}...")
#                 analysis = await analyze_comment_with_gemini(comment['text'])
                
#                 analyzed_comment = CommentAnalysis(
#                     comment_id=comment['id'],
#                     text=comment['text'],
#                     sentiment=analysis['sentiment'],
#                     stance=analysis['stance'],
#                     emotion=analysis['emotion'],
#                     toxicity_score=analysis['toxicity_score']
#                 )
#                 analyzed_comments.append(analyzed_comment)
                
#                 # Small delay to avoid hitting rate limits
#                 await asyncio.sleep(0.2)
                
#             except Exception as e:
#                 logging.error(f"Failed to analyze comment {i+1}: {str(e)}")
#                 # Add comment with default analysis
#                 analyzed_comment = CommentAnalysis(
#                     comment_id=comment['id'],
#                     text=comment['text'],
#                     sentiment='neutral',
#                     stance='neutral',
#                     emotion='neutral',
#                     toxicity_score=0.0
#                 )
#                 analyzed_comments.append(analyzed_comment)
        
#         # Calculate metrics
#         echo_score = calculate_echo_score(analyzed_comments)
        
#         # Calculate distributions
#         sentiment_dist = {'positive': 0, 'negative': 0, 'neutral': 0}
#         stance_dist = {'supportive': 0, 'opposing': 0, 'neutral': 0}
#         emotion_dist = {'joy': 0, 'anger': 0, 'fear': 0, 'sadness': 0, 'surprise': 0, 'neutral': 0}
        
#         for comment in analyzed_comments:
#             sentiment_dist[comment.sentiment] += 1
#             stance_dist[comment.stance] += 1
#             emotion_dist[comment.emotion] += 1
        
#         # Find dominant stance
#         dominant_stance = max(stance_dist, key=stance_dist.get)
        
#         # Calculate average toxicity
#         avg_toxicity = sum(c.toxicity_score for c in analyzed_comments) / len(analyzed_comments) if analyzed_comments else 0.0
        
#         # Update analysis result
#         final_result = AnalysisResult(
#             id=analysis_id,
#             youtube_url=youtube_url,
#             video_id=video_id,
#             video_title=video_title,
#             total_comments=len(comments),
#             analyzed_comments=len(analyzed_comments),
#             echo_score=echo_score,
#             dominant_stance=dominant_stance,
#             average_toxicity=avg_toxicity,
#             sentiment_distribution=sentiment_dist,
#             stance_distribution=stance_dist,
#             emotion_distribution=emotion_dist,
#             comments=analyzed_comments,
#             status="completed"
#         )
        
#         # Update database
#         doc = final_result.model_dump()
#         doc['created_at'] = doc['created_at'].isoformat()
#         doc['comments'] = [comment.model_dump() for comment in analyzed_comments]
        
#         # await db.analyses.update_one(
#         #     {"id": analysis_id},
#         #     {"$set": doc}
#         # )
#         analyses_storage[analysis_id] = doc

#     except Exception as e:
#         logging.error(f"Error processing analysis {analysis_id}: {str(e)}")
        
#         # Update status to failed
#         # await db.analyses.update_one(
#         #     {"id": analysis_id},
#         #     {"$set": {"status": "failed", "error": str(e)}}
#         # )
#         if analysis_id in analyses_storage:
#             analyses_storage[analysis_id]["status"] = "failed"
#             analyses_storage[analysis_id]["error"] = str(e)

# @api_router.get("/analysis/{analysis_id}", response_model=AnalysisResult)
# async def get_analysis_result(analysis_id: str):
#     """Get analysis results by ID"""
#     # Find analysis in database
#     # analysis = await db.analyses.find_one({"id": analysis_id}, {"_id": 0})
#     # Find analysis in in-memory storage
#     analysis = analyses_storage.get(analysis_id)
    
#     if not analysis:
#         raise HTTPException(status_code=404, detail="Analysis not found")
    
#     # Convert datetime string back to datetime object
#     if isinstance(analysis['created_at'], str):
#         analysis['created_at'] = datetime.fromisoformat(analysis['created_at'])
    
#     # Convert comment objects
#     if 'comments' in analysis and analysis['comments']:
#         comments = [CommentAnalysis(**comment) for comment in analysis['comments']]
#         analysis['comments'] = comments
    
#     return AnalysisResult(**analysis)

# @api_router.get("/download/{analysis_id}")
# async def download_analysis_report(analysis_id: str):
#     """Download analysis report as JSON"""
#     # Find analysis in database
#     # analysis = await db.analyses.find_one({"id": analysis_id}, {"_id": 0})
#     # Find analysis in in-memory storage
#     analysis = analyses_storage.get(analysis_id)
    
#     if not analysis:
#         raise HTTPException(status_code=404, detail="Analysis not found")
    
#     if analysis['status'] != 'completed':
#         raise HTTPException(status_code=400, detail="Analysis not completed yet")
    
#     # Create JSON report
#     report = {
#         "analysis_id": analysis['id'],
#         "youtube_url": analysis['youtube_url'],
#         "video_title": analysis['video_title'],
#         "analysis_date": analysis['created_at'],
#         "summary": {
#             "total_comments": analysis['total_comments'],
#             "analyzed_comments": analysis['analyzed_comments'],
#             "echo_score": analysis['echo_score'],
#             "dominant_stance": analysis['dominant_stance'],
#             "average_toxicity": analysis['average_toxicity']
#         },
#         "distributions": {
#             "sentiment": analysis['sentiment_distribution'],
#             "stance": analysis['stance_distribution'], 
#             "emotion": analysis['emotion_distribution']
#         },
#         "detailed_comments": analysis.get('comments', [])
#     }
    
#     # Save report to file
#     report_path = f"/tmp/echochamber_report_{analysis_id}.json"
#     with open(report_path, 'w') as f:
#         json.dump(report, f, indent=2, default=str)
    
#     return FileResponse(
#         path=report_path,
#         filename=f"echochamber_analysis_{analysis_id}.json",
#         media_type="application/json"
#     )

# @api_router.get("/analyses", response_model=List[AnalysisResult])
# async def get_all_analyses():
#     """Get all analysis results"""
#     # analyses = await db.analyses.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
#     analyses = list(analyses_storage.values())
    
#     results = []
#     for analysis in analyses:
#         # Convert datetime string back to datetime object
#         if isinstance(analysis['created_at'], str):
#             analysis['created_at'] = datetime.fromisoformat(analysis['created_at'])
        
#         # Convert comment objects
#         if 'comments' in analysis and analysis['comments']:
#             comments = [CommentAnalysis(**comment) for comment in analysis['comments']]
#             analysis['comments'] = comments
        
#         results.append(AnalysisResult(**analysis))
    
#     return results

# # Include the router in the main app
# app.include_router(api_router)

# app.add_middleware(
#     CORSMiddleware,
#     allow_credentials=True,
#     allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Configure logging
# logging.basicConfig(
#     level=logging.INFO,
#     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
# )
# logger = logging.getLogger(__name__)

# # @app.on_event("shutdown")
# # async def shutdown_db_client():
# #     client.close()

from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import json
import asyncio
import re

# Google API imports
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import google.generativeai as genai

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configure logging first
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# API Keys
YOUTUBE_API_KEY = os.environ.get('YOUTUBE_API_KEY')
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

if not YOUTUBE_API_KEY:
    logger.warning("YOUTUBE_API_KEY not found in environment variables")
if not GEMINI_API_KEY:
    logger.warning("GEMINI_API_KEY not found in environment variables")

# Configure Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# MongoDB connection (currently disabled, using in-memory storage)
# mongo_url = os.environ.get('MONGO_URL')
# if mongo_url:
#     client = AsyncIOMotorClient(mongo_url)
#     db = client[os.environ['DB_NAME']]
# else:
#     client = None
#     db = None

# In-memory storage
analyses_storage = {}

# Create the main app without a prefix
app = FastAPI(
    title="EchoChamber.AI",
    description="YouTube Comment Analysis API",
    version="1.0.0"
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# YouTube API client
youtube = None
if YOUTUBE_API_KEY:
    youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)


# Define Models
class AnalysisRequest(BaseModel):
    youtube_url: str

class CommentAnalysis(BaseModel):
    comment_id: str
    text: str
    sentiment: str  # positive, negative, neutral
    stance: str     # supportive, opposing, neutral
    emotion: str    # joy, anger, fear, sadness, surprise, neutral
    toxicity_score: float  # 0.0 to 1.0

class AnalysisResult(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    youtube_url: str
    video_id: str
    video_title: str
    total_comments: int
    analyzed_comments: int
    echo_score: float  # 0.0 to 1.0 (higher = more echo chamber)
    dominant_stance: str
    average_toxicity: float
    sentiment_distribution: Dict[str, int]
    stance_distribution: Dict[str, int]
    emotion_distribution: Dict[str, int]
    comments: List[CommentAnalysis]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "completed"  # processing, completed, failed

class AnalysisCreate(BaseModel):
    youtube_url: str


# Helper Functions
def extract_video_id(youtube_url: str) -> str:
    """Extract video ID from various YouTube URL formats"""
    patterns = [
        r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([^&\n?#]+)',
        r'(?:https?://)?(?:www\.)?youtu\.be/([^&\n?#]+)',
        r'(?:https?://)?(?:www\.)?youtube\.com/embed/([^&\n?#]+)',
        r'(?:https?://)?(?:www\.)?youtube\.com/v/([^&\n?#]+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, youtube_url)
        if match:
            return match.group(1)
    
    # If no pattern matches, maybe it's just the video ID
    if len(youtube_url) == 11 and youtube_url.isalnum():
        return youtube_url
    
    raise ValueError("Invalid YouTube URL format")


async def fetch_youtube_comments(video_id: str, max_comments: int = 100) -> tuple[str, List[Dict]]:
    """Fetch comments from YouTube video (mix of top and recent)"""
    if not youtube:
        raise ValueError("YouTube API not configured")
    
    try:
        # Get video details
        video_response = youtube.videos().list(
            part='snippet',
            id=video_id
        ).execute()
        
        if not video_response.get('items'):
            raise ValueError("Video not found")
        
        video_title = video_response['items'][0]['snippet']['title']
        logger.info(f"Fetching comments for video: {video_title}")
        
        comments = []
        unique_ids = set()
        
        # Helper to process response items
        def process_items(items):
            added_count = 0
            for item in items:
                comment_id = item['id']
                if comment_id not in unique_ids:
                    snippet = item['snippet']['topLevelComment']['snippet']
                    comments.append({
                        'id': comment_id,
                        'text': snippet['textDisplay'],
                        'author': snippet['authorDisplayName'],
                        'published_at': snippet['publishedAt'],
                        'like_count': snippet.get('likeCount', 0)
                    })
                    unique_ids.add(comment_id)
                    added_count += 1
            return added_count

        # 1. Fetch Top Comments (aim for 50%)
        target_top = max_comments // 2
        logger.info(f"Fetching up to {target_top} top comments...")
        
        try:
            request = youtube.commentThreads().list(
                part='snippet',
                videoId=video_id,
                order='relevance',
                maxResults=min(100, target_top),
                textFormat='plainText'
            )
            
            while request and len(comments) < target_top:
                response = request.execute()
                process_items(response.get('items', []))
                
                if 'nextPageToken' in response and len(comments) < target_top:
                    request = youtube.commentThreads().list(
                        part='snippet',
                        videoId=video_id,
                        order='relevance',
                        maxResults=min(100, target_top - len(comments)),
                        pageToken=response['nextPageToken'],
                        textFormat='plainText'
                    )
                else:
                    break
                    
        except HttpError as e:
            logger.warning(f"Error fetching top comments: {e}")
            if e.resp.status == 403:
                logger.warning("Comments might be disabled or API quota exceeded")
                # If we can't fetch top comments due to 403, we probably can't fetch recent either
                if not comments:
                    raise ValueError("Comments are disabled for this video or API quota exceeded")

        logger.info(f"Fetched {len(comments)} top comments")

        # 2. Fetch Recent Comments (fill the rest)
        target_total = max_comments
        logger.info(f"Fetching recent comments to reach {target_total} total...")
        
        try:
            request = youtube.commentThreads().list(
                part='snippet',
                videoId=video_id,
                order='time',
                maxResults=min(100, target_total - len(comments)),
                textFormat='plainText'
            )
            
            # Keep fetching until we reach the target or run out of pages
            # Note: We use a separate counter for empty pages to avoid infinite loops
            empty_pages = 0
            
            while request and len(comments) < target_total:
                response = request.execute()
                added = process_items(response.get('items', []))
                
                if added == 0:
                    empty_pages += 1
                    if empty_pages > 5:  # Stop if we get 5 pages of pure duplicates
                        logger.info("Stopping fetch due to consecutive pages of duplicates")
                        break
                else:
                    empty_pages = 0
                
                if 'nextPageToken' in response and len(comments) < target_total:
                    # Always ask for up to 100 to be efficient, even if we need fewer
                    # The loop condition will handle the stop
                    request = youtube.commentThreads().list(
                        part='snippet',
                        videoId=video_id,
                        order='time',
                        maxResults=100, 
                        pageToken=response['nextPageToken'],
                        textFormat='plainText'
                    )
                else:
                    break
                    
        except HttpError as e:
            logger.warning(f"Error fetching recent comments: {e}")
        
        logger.info(f"Total comments fetched: {len(comments)}")
        
        if not comments:
            raise ValueError("No comments found for this video")
            
        return video_title, comments

    except HttpError as e:
        if e.resp.status == 403:
            raise ValueError("YouTube API quota exceeded or access denied")
        elif e.resp.status == 404:
            raise ValueError("Video not found")
        else:
            raise ValueError(f"YouTube API error: {e.resp.status}")


async def analyze_comments_batch(comments_list: List[str]) -> List[Dict[str, Any]]:
    """Analyze a batch of comments using Gemini API"""
    if not GEMINI_API_KEY:
        logger.warning("Gemini API key not configured, using default analysis")
        return [{
            'sentiment': 'neutral',
            'stance': 'neutral',
            'emotion': 'neutral',
            'toxicity_score': 0.0
        } for _ in comments_list]
    
    # Retry configuration
    max_retries = 3
    base_delay = 2

    for attempt in range(max_retries + 1):
        try:
            model = genai.GenerativeModel('gemini-2.0-flash-exp')
            
            # Prepare batch prompt
            comments_text = json.dumps(comments_list)
            
            prompt = f"""
            Analyze the following list of YouTube comments and respond with ONLY a valid JSON array of objects.
            
            Comments:
            {comments_text}

            Return a JSON array where each object corresponds to the comment at the same index.
            Each object must have this structure:
            {{"sentiment": "positive", "stance": "supportive", "emotion": "joy", "toxicity_score": 0.1}}

            Rules:
            - sentiment: "positive" OR "negative" OR "neutral"
            - stance: "supportive" OR "opposing" OR "neutral" 
            - emotion: "joy" OR "anger" OR "fear" OR "sadness" OR "surprise" OR "neutral"
            - toxicity_score: number between 0.0 and 1.0
            - The output array MUST have the same length as the input comments.

            Respond with ONLY the JSON array, no explanations or additional text.
            """
            
            response = model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Log the raw response for debugging
            logger.debug(f"Gemini raw batch response length: {len(response_text)}")
            
            # Try to extract JSON from response
            try:
                # First try direct JSON parsing
                results = json.loads(response_text)
            except json.JSONDecodeError:
                # If direct parsing fails, try to extract JSON from markdown code blocks
                json_match = re.search(r'```json\s*\n?(.*?)\n?```', response_text, re.DOTALL)
                if json_match:
                    json_content = json_match.group(1).strip()
                    results = json.loads(json_content)
                else:
                    # Try to find any JSON-like structure (array)
                    json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
                    if json_match:
                        results = json.loads(json_match.group(0))
                    else:
                        raise ValueError("No valid JSON array found in response")
            
            # Validate results is a list
            if not isinstance(results, list):
                raise ValueError("Response is not a JSON array")
                
            # Pad results if fewer than comments (shouldn't happen with good model)
            while len(results) < len(comments_list):
                results.append({})
            
            # Normalize results
            normalized_results = []
            for result in results[:len(comments_list)]:
                normalized_results.append({
                    'sentiment': result.get('sentiment', 'neutral').lower(),
                    'stance': result.get('stance', 'neutral').lower(),
                    'emotion': result.get('emotion', 'neutral').lower(),
                    'toxicity_score': max(0.0, min(1.0, float(result.get('toxicity_score', 0.0))))
                })
            
            return normalized_results
            
        except Exception as e:
            is_rate_limit = "429" in str(e) or "ResourceExhausted" in str(e) or "quota" in str(e).lower()
            
            if is_rate_limit and attempt < max_retries:
                sleep_time = base_delay * (2 ** attempt)
                logger.warning(f"Gemini rate limit hit during batch analysis. Retrying in {sleep_time}s... (Attempt {attempt+1}/{max_retries})")
                await asyncio.sleep(sleep_time)
                continue
            
            if attempt == max_retries:
                logger.error(f"Error analyzing batch with Gemini after {max_retries} retries: {str(e)}")
                # Return default analysis for all comments in batch
                return [{
                    'sentiment': 'neutral',
                    'stance': 'neutral',
                    'emotion': 'neutral',
                    'toxicity_score': 0.0
                } for _ in comments_list]


def calculate_echo_score(analyzed_comments: List[CommentAnalysis]) -> float:
    """Calculate echo chamber score (0.0 to 1.0)"""
    if not analyzed_comments:
        return 0.0
    
    # Factors that contribute to echo chamber behavior:
    
    # 1. Stance homogeneity (higher = more echo chamber)
    stance_counts = {'supportive': 0, 'opposing': 0, 'neutral': 0}
    for comment in analyzed_comments:
        stance_counts[comment.stance] += 1
    
    total_non_neutral = stance_counts['supportive'] + stance_counts['opposing']
    if total_non_neutral == 0:
        stance_homogeneity = 0.5  # All neutral = medium echo score
    else:
        # Calculate how skewed the distribution is
        dominant_stance = max(stance_counts['supportive'], stance_counts['opposing'])
        stance_homogeneity = dominant_stance / total_non_neutral
    
    # 2. Sentiment polarization (extreme positive or negative, less neutral)
    sentiment_counts = {'positive': 0, 'negative': 0, 'neutral': 0}
    for comment in analyzed_comments:
        sentiment_counts[comment.sentiment] += 1
    
    neutral_ratio = sentiment_counts['neutral'] / len(analyzed_comments)
    sentiment_polarization = 1.0 - neutral_ratio  # Higher when less neutral
    
    # 3. Low toxicity variance (everyone agrees, even if toxic)
    toxicity_scores = [comment.toxicity_score for comment in analyzed_comments]
    avg_toxicity = sum(toxicity_scores) / len(toxicity_scores)
    toxicity_variance = sum((score - avg_toxicity) ** 2 for score in toxicity_scores) / len(toxicity_scores)
    toxicity_homogeneity = max(0.0, 1.0 - toxicity_variance)  # Lower variance = higher homogeneity
    
    # Combine factors (weighted)
    echo_score = (
        stance_homogeneity * 0.5 +           # 50% weight on stance agreement
        sentiment_polarization * 0.3 +       # 30% weight on sentiment polarization  
        toxicity_homogeneity * 0.2           # 20% weight on toxicity homogeneity
    )
    
    return min(1.0, max(0.0, echo_score))


async def process_video_analysis(analysis_id: str, youtube_url: str, video_id: str):
    """Background task to process video analysis"""
    try:
        logger.info(f"Starting analysis {analysis_id} for video {video_id}")
        
        # Fetch comments (increased to 50)
        video_title, comments = await fetch_youtube_comments(video_id, max_comments=50)
        
        # Update initial info
        if analysis_id in analyses_storage:
            analyses_storage[analysis_id]['video_title'] = video_title
            analyses_storage[analysis_id]['total_comments'] = len(comments)
        
        # Analyze comments with Gemini in batches
        analyzed_comments = []
        batch_size = 10
        
        for i in range(0, len(comments), batch_size):
            batch = comments[i:i + batch_size]
            batch_texts = [c['text'] for c in batch]
            
            logger.info(f"Analyzing batch {i//batch_size + 1}/{(len(comments) + batch_size - 1)//batch_size} ({len(batch)} comments)...")
            
            try:
                batch_results = await analyze_comments_batch(batch_texts)
                
                for j, result in enumerate(batch_results):
                    if j < len(batch):
                        comment = batch[j]
                        analyzed_comment = CommentAnalysis(
                            comment_id=comment['id'],
                            text=comment['text'],
                            sentiment=result['sentiment'],
                            stance=result['stance'],
                            emotion=result['emotion'],
                            toxicity_score=result['toxicity_score']
                        )
                        analyzed_comments.append(analyzed_comment)
                
                # Delay between batches to be safe
                await asyncio.sleep(2.0)
                
            except Exception as e:
                logger.error(f"Error processing batch starting at index {i}: {str(e)}")
                # Add default analysis for failed batch
                for comment in batch:
                    analyzed_comment = CommentAnalysis(
                        comment_id=comment['id'],
                        text=comment['text'],
                        sentiment='neutral',
                        stance='neutral',
                        emotion='neutral',
                        toxicity_score=0.0
                    )
                    analyzed_comments.append(analyzed_comment)
        
        # Calculate metrics
        echo_score = calculate_echo_score(analyzed_comments)
        
        # Calculate distributions
        sentiment_dist = {'positive': 0, 'negative': 0, 'neutral': 0}
        stance_dist = {'supportive': 0, 'opposing': 0, 'neutral': 0}
        emotion_dist = {'joy': 0, 'anger': 0, 'fear': 0, 'sadness': 0, 'surprise': 0, 'neutral': 0}
        
        for comment in analyzed_comments:
            sentiment_dist[comment.sentiment] = sentiment_dist.get(comment.sentiment, 0) + 1
            stance_dist[comment.stance] = stance_dist.get(comment.stance, 0) + 1
            emotion_dist[comment.emotion] = emotion_dist.get(comment.emotion, 0) + 1
        
        # Find dominant stance
        dominant_stance = max(stance_dist, key=stance_dist.get)
        
        # Calculate average toxicity
        avg_toxicity = sum(c.toxicity_score for c in analyzed_comments) / len(analyzed_comments) if analyzed_comments else 0.0
        
        # Update analysis result
        final_result = AnalysisResult(
            id=analysis_id,
            youtube_url=youtube_url,
            video_id=video_id,
            video_title=video_title,
            total_comments=len(comments),
            analyzed_comments=len(analyzed_comments),
            echo_score=echo_score,
            dominant_stance=dominant_stance,
            average_toxicity=avg_toxicity,
            sentiment_distribution=sentiment_dist,
            stance_distribution=stance_dist,
            emotion_distribution=emotion_dist,
            comments=analyzed_comments,
            status="completed"
        )
        
        # Update storage
        doc = final_result.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        doc['comments'] = [comment.model_dump() for comment in analyzed_comments]
        
        analyses_storage[analysis_id] = doc
        
        logger.info(f"Analysis {analysis_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Error processing analysis {analysis_id}: {str(e)}")
        
        # Update status to failed
        if analysis_id in analyses_storage:
            analyses_storage[analysis_id]["status"] = "failed"
            analyses_storage[analysis_id]["error"] = str(e)


# API Routes
@api_router.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "EchoChamber.AI API - YouTube Comment Analysis",
        "version": "1.0.0",
        "endpoints": {
            "analyze": "/api/analyze",
            "get_analysis": "/api/analysis/{analysis_id}",
            "list_analyses": "/api/analyses",
            "download": "/api/download/{analysis_id}",
            "health": "/api/health"
        }
    }


@api_router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "youtube_api": "configured" if YOUTUBE_API_KEY else "missing",
        "gemini_api": "configured" if GEMINI_API_KEY else "missing",
        "active_analyses": len(analyses_storage)
    }


@api_router.post("/analyze", response_model=AnalysisResult)
async def analyze_youtube_video(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Start analysis of YouTube video comments"""
    try:
        # Validate API keys
        if not YOUTUBE_API_KEY:
            raise HTTPException(status_code=500, detail="YouTube API key not configured")
        if not GEMINI_API_KEY:
            raise HTTPException(status_code=500, detail="Gemini API key not configured")
        
        # Extract video ID
        video_id = extract_video_id(request.youtube_url)
        logger.info(f"Extracted video ID: {video_id}")
        
        # Create analysis record
        analysis_id = str(uuid.uuid4())
        
        # Create initial result
        initial_result = AnalysisResult(
            id=analysis_id,
            youtube_url=request.youtube_url,
            video_id=video_id,
            video_title="Processing...",
            total_comments=0,
            analyzed_comments=0,
            echo_score=0.0,
            dominant_stance="processing",
            average_toxicity=0.0,
            sentiment_distribution={'positive': 0, 'negative': 0, 'neutral': 0},
            stance_distribution={'supportive': 0, 'opposing': 0, 'neutral': 0},
            emotion_distribution={'joy': 0, 'anger': 0, 'fear': 0, 'sadness': 0, 'surprise': 0, 'neutral': 0},
            comments=[],
            status="processing"
        )
        
        # Save to storage
        doc = initial_result.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        doc['comments'] = []
        analyses_storage[analysis_id] = doc
        
        # Start background processing
        background_tasks.add_task(process_video_analysis, analysis_id, request.youtube_url, video_id)
        
        logger.info(f"Analysis {analysis_id} started")
        
        return initial_result
        
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error in analyze endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@api_router.get("/analysis/{analysis_id}", response_model=AnalysisResult)
async def get_analysis_result(analysis_id: str):
    """Get analysis results by ID"""
    # Find analysis in in-memory storage
    analysis = analyses_storage.get(analysis_id)
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    # Convert datetime string back to datetime object
    if isinstance(analysis.get('created_at'), str):
        analysis['created_at'] = datetime.fromisoformat(analysis['created_at'])
    
    # Convert comment objects
    if 'comments' in analysis and analysis['comments']:
        comments = [CommentAnalysis(**comment) for comment in analysis['comments']]
        analysis['comments'] = comments
    
    return AnalysisResult(**analysis)


@api_router.get("/download/{analysis_id}")
async def download_analysis_report(analysis_id: str):
    """Download analysis report as JSON"""
    # Find analysis in in-memory storage
    analysis = analyses_storage.get(analysis_id)
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    if analysis.get('status') != 'completed':
        raise HTTPException(status_code=400, detail="Analysis not completed yet")
    
    # Create JSON report
    report = {
        "analysis_id": analysis['id'],
        "youtube_url": analysis['youtube_url'],
        "video_title": analysis['video_title'],
        "video_id": analysis['video_id'],
        "analysis_date": analysis['created_at'],
        "summary": {
            "total_comments": analysis['total_comments'],
            "analyzed_comments": analysis['analyzed_comments'],
            "echo_score": analysis['echo_score'],
            "dominant_stance": analysis['dominant_stance'],
            "average_toxicity": analysis['average_toxicity']
        },
        "distributions": {
            "sentiment": analysis['sentiment_distribution'],
            "stance": analysis['stance_distribution'],
            "emotion": analysis['emotion_distribution']
        },
        "detailed_comments": analysis.get('comments', [])
    }
    
    # Save report to file
    os.makedirs("/tmp", exist_ok=True)
    report_path = f"/tmp/echochamber_report_{analysis_id}.json"
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    return FileResponse(
        path=report_path,
        filename=f"echochamber_analysis_{analysis_id}.json",
        media_type="application/json"
    )


@api_router.get("/analyses", response_model=List[AnalysisResult])
async def get_all_analyses(limit: int = 100):
    """Get all analysis results"""
    analyses = list(analyses_storage.values())
    
    # Sort by created_at (most recent first)
    analyses.sort(
        key=lambda x: datetime.fromisoformat(x['created_at']) if isinstance(x.get('created_at'), str) else x.get('created_at', datetime.min),
        reverse=True
    )
    
    # Limit results
    analyses = analyses[:limit]
    
    results = []
    for analysis in analyses:
        try:
            # Convert datetime string back to datetime object
            if isinstance(analysis.get('created_at'), str):
                analysis['created_at'] = datetime.fromisoformat(analysis['created_at'])
            
            # Convert comment objects
            if 'comments' in analysis and analysis['comments']:
                comments = [CommentAnalysis(**comment) for comment in analysis['comments']]
                analysis['comments'] = comments
            
            results.append(AnalysisResult(**analysis))
        except Exception as e:
            logger.error(f"Error converting analysis: {str(e)}")
            continue
    
    return results


# Include the router in the main app
app.include_router(api_router)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# Startup event
@app.on_event("startup")
async def startup_event():
    logger.info("=" * 50)
    logger.info("EchoChamber.AI API Starting Up")
    logger.info("=" * 50)
    logger.info(f"YouTube API Key: {'✓ Configured' if YOUTUBE_API_KEY else '✗ Missing'}")
    logger.info(f"Gemini API Key: {'✓ Configured' if GEMINI_API_KEY else '✗ Missing'}")
    logger.info(f"CORS Origins: {os.environ.get('CORS_ORIGINS', '*')}")
    logger.info("=" * 50)


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    logger.info("EchoChamber.AI API shutting down...")
    # if client:
    #     client.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)