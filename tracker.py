"""
Multi-object tracking module using ByteTrack and FastReID
"""
import numpy as np
from typing import List, Tuple, Dict, Optional
import torch
import cv2
from collections import defaultdict
import config

# Initialize flags
BYTETracker = None
FASTREID_AVAILABLE = False

try:
    from byte_tracker import BYTETracker
except ImportError:
    try:
        # Alternative import path
        from yolox.tracker.byte_tracker import BYTETracker
    except ImportError:
        print("Warning: byte-track not installed. Using simplified tracker.")
        BYTETracker = None

try:
    from fastreid import build_model
    from fastreid.config import get_cfg
    FASTREID_AVAILABLE = True
except ImportError:
    print("Warning: fastreid not installed. Using simplified re-identification.")
    FASTREID_AVAILABLE = False


class PersonTracker:
    """Multi-object tracker combining ByteTrack and FastReID"""
    
    def __init__(self, device: str = None):
        """
        Initialize tracker
        
        Args:
            device: Device to use ('cuda' or 'cpu')
        """
        self.device = device or config.DEVICE
        
        # Initialize ByteTrack
        if BYTETracker:
            self.byte_tracker = BYTETracker(
                track_thresh=config.DETECTION_CONFIDENCE_THRESHOLD,
                track_buffer=config.TRACK_BUFFER,
                match_thresh=config.MATCH_THRESHOLD,
                frame_rate=config.FRAME_RATE
            )
        else:
            self.byte_tracker = None
            print("Using simplified tracker (install byte-track for better performance)")
        
        # Initialize FastReID for re-identification
        self.reid_model = None
        global FASTREID_AVAILABLE
        if FASTREID_AVAILABLE:
            try:
                self._init_fastreid()
            except Exception as e:
                print(f"Could not initialize FastReID: {e}")
                FASTREID_AVAILABLE = False
        
        # Track storage: track_id -> (person_id, features, last_seen_frame)
        self.tracks: Dict[int, Dict] = {}
        self.frame_count = 0
        
        # Track ID to Person ID mapping
        self.track_to_person: Dict[int, str] = {}
    
    def _init_fastreid(self):
        """Initialize FastReID model"""
        try:
            # Try to load a pre-trained FastReID model
            # Note: This requires downloading a model checkpoint
            cfg = get_cfg()
            # You would need to configure this with actual model path
            # For now, we'll use a simplified approach
            print("FastReID model initialization skipped (requires model checkpoint)")
            self.reid_model = None
        except Exception as e:
            print(f"FastReID initialization failed: {e}")
            self.reid_model = None
    
    def extract_features(self, frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> np.ndarray:
        """
        Extract appearance features from a bounding box using FastReID
        
        Args:
            frame: Input frame
            bbox: Bounding box (x1, y1, x2, y2)
        
        Returns:
            Feature vector
        """
        if self.reid_model is None:
            # Return a simple feature based on bounding box and image patch
            x1, y1, x2, y2 = bbox
            patch = frame[y1:y2, x1:x2]
            if patch.size == 0:
                return np.zeros(128, dtype=np.float32)
            
            # Simple feature: histogram + size
            patch_resized = cv2.resize(patch, (64, 128))
            hist = cv2.calcHist([patch_resized], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
            feature = hist.flatten().astype(np.float32)
            feature = feature / (np.linalg.norm(feature) + 1e-8)
            return feature[:128]  # Truncate to 128 dims
        
        # Use FastReID model if available
        # This would require proper model loading and inference
        return np.zeros(128, dtype=np.float32)
    
    def update(self, detections: List[Tuple[int, int, int, int, float]], frame: np.ndarray) -> List[Dict]:
        """
        Update tracker with new detections
        
        Args:
            detections: List of detections as (x1, y1, x2, y2, confidence)
            frame: Current frame
        
        Returns:
            List of tracked objects with track_id, bbox, and confidence
        """
        self.frame_count += 1
        
        if not detections:
            if self.byte_tracker:
                tracks = self.byte_tracker.update([], frame)
            else:
                tracks = []
            return self._format_tracks(tracks)
        
        # Format detections for ByteTrack: [x1, y1, x2, y2, score]
        detections_array = np.array([
            [det[0], det[1], det[2], det[3], det[4]]
            for det in detections
        ], dtype=np.float32)
        
        # Update ByteTrack
        if self.byte_tracker:
            try:
                # ByteTrack expects detections in format [x1, y1, x2, y2, score, class]
                # Add class column (0 for person)
                detections_with_class = np.hstack([
                    detections_array,
                    np.zeros((len(detections_array), 1))  # class column
                ])
                tracks = self.byte_tracker.update(detections_with_class, frame)
            except Exception as e:
                print(f"ByteTrack update error: {e}, using fallback")
                tracks = self._simple_tracker_update(detections, frame)
        else:
            # Simplified tracker fallback
            tracks = self._simple_tracker_update(detections, frame)
        
        # Extract features for re-identification
        for track in tracks:
            track_id = track.track_id if hasattr(track, 'track_id') else track.get('track_id', -1)
            bbox = track.tlbr if hasattr(track, 'tlbr') else track.get('bbox', [0, 0, 0, 0])
            
            if isinstance(bbox, np.ndarray):
                bbox = tuple(bbox.astype(int))
            else:
                bbox = tuple(map(int, bbox))
            
            # Extract features
            features = self.extract_features(frame, bbox)
            
            # Store track information
            if track_id not in self.tracks:
                self.tracks[track_id] = {
                    'features': [],
                    'last_seen': self.frame_count,
                    'bbox_history': []
                }
            
            self.tracks[track_id]['features'].append(features)
            self.tracks[track_id]['last_seen'] = self.frame_count
            self.tracks[track_id]['bbox_history'].append(bbox)
            
            # Keep only recent features (last 10)
            if len(self.tracks[track_id]['features']) > 10:
                self.tracks[track_id]['features'] = self.tracks[track_id]['features'][-10:]
        
        return self._format_tracks(tracks)
    
    def _simple_tracker_update(self, detections: List[Tuple], frame: np.ndarray) -> List[Dict]:
        """Simplified tracker when ByteTrack is not available - uses IoU matching"""
        if not hasattr(self, '_simple_tracks'):
            self._simple_tracks = {}  # track_id -> {'bbox': bbox, 'last_seen': frame_num}
        if not hasattr(self, '_next_track_id'):
            self._next_track_id = 1
        
        current_frame = self.frame_count
        matched_tracks = []
        unmatched_detections = list(range(len(detections)))
        
        # Try to match detections to existing tracks using IoU
        for track_id, track_info in list(self._simple_tracks.items()):
            if current_frame - track_info['last_seen'] > 30:
                # Track too old, remove it
                del self._simple_tracks[track_id]
                continue
            
            if not detections:
                continue
                
            # Find best matching detection based on IoU
            best_iou = 0.3  # Minimum IoU threshold
            best_det_idx = -1
            
            for det_idx in unmatched_detections:
                det = detections[det_idx]
                iou = self._calculate_iou(track_info['bbox'], det[:4])
                if iou > best_iou:
                    best_iou = iou
                    best_det_idx = det_idx
            
            if best_det_idx >= 0:
                # Match found
                det = detections[best_det_idx]
                matched_tracks.append({
                    'track_id': track_id,
                    'bbox': det[:4],
                    'score': det[4],
                    'tlbr': np.array(det[:4], dtype=np.float32)
                })
                self._simple_tracks[track_id]['bbox'] = det[:4]
                self._simple_tracks[track_id]['last_seen'] = current_frame
                unmatched_detections.remove(best_det_idx)
        
        # Assign new IDs to unmatched detections
        for det_idx in unmatched_detections:
            det = detections[det_idx]
            track_id = self._next_track_id
            self._next_track_id += 1
            
            matched_tracks.append({
                'track_id': track_id,
                'bbox': det[:4],
                'score': det[4],
                'tlbr': np.array(det[:4], dtype=np.float32)
            })
            self._simple_tracks[track_id] = {
                'bbox': det[:4],
                'last_seen': current_frame
            }
        
        return matched_tracks
    
    def _calculate_iou(self, bbox1, bbox2):
        """Calculate Intersection over Union between two bounding boxes"""
        x1_min, y1_min, x1_max, y1_max = bbox1[:4]
        x2_min, y2_min, x2_max, y2_max = bbox2[:4]
        
        # Calculate intersection area
        intersect_xmin = max(x1_min, x2_min)
        intersect_ymin = max(y1_min, y2_min)
        intersect_xmax = min(x1_max, x2_max)
        intersect_ymax = min(y1_max, y2_max)
        
        if intersect_xmax < intersect_xmin or intersect_ymax < intersect_ymin:
            return 0.0
        
        intersect_area = (intersect_xmax - intersect_xmin) * (intersect_ymax - intersect_ymin)
        
        # Calculate union area
        bbox1_area = (x1_max - x1_min) * (y1_max - y1_min)
        bbox2_area = (x2_max - x2_min) * (y2_max - y2_min)
        union_area = bbox1_area + bbox2_area - intersect_area
        
        if union_area == 0:
            return 0.0
        
        return intersect_area / union_area
    
    def _format_tracks(self, tracks: List) -> List[Dict]:
        """Format tracks into consistent dictionary format"""
        formatted = []
        for track in tracks:
            try:
                if hasattr(track, 'track_id'):
                    track_id = track.track_id
                    # ByteTrack uses tlbr format [x1, y1, x2, y2]
                    if hasattr(track, 'tlbr'):
                        bbox = track.tlbr
                    elif hasattr(track, 'xyxy'):
                        bbox = track.xyxy
                    elif hasattr(track, 'bbox'):
                        bbox = track.bbox
                    else:
                        continue
                    score = getattr(track, 'score', 1.0)
                elif isinstance(track, dict):
                    track_id = track.get('track_id', -1)
                    bbox = track.get('bbox', track.get('tlbr', [0, 0, 0, 0]))
                    score = track.get('score', 1.0)
                else:
                    continue
                
                if isinstance(bbox, np.ndarray):
                    bbox = bbox.astype(int).tolist()
                elif not isinstance(bbox, (list, tuple)):
                    continue
                
                if len(bbox) < 4:
                    continue
                
                formatted.append({
                    'track_id': int(track_id),
                    'bbox': tuple(map(int, bbox[:4])),
                    'confidence': float(score)
                })
            except Exception as e:
                # Skip malformed tracks
                continue
        
        return formatted
    
    def get_track_features(self, track_id: int) -> Optional[np.ndarray]:
        """Get average features for a track"""
        if track_id not in self.tracks:
            return None
        
        features = self.tracks[track_id]['features']
        if not features:
            return None
        
        # Return average feature
        return np.mean(features, axis=0)
    
    def assign_person_id(self, track_id: int, person_id: str):
        """Assign a person ID to a track"""
        self.track_to_person[track_id] = person_id
    
    def get_person_id(self, track_id: int) -> Optional[str]:
        """Get person ID for a track"""
        return self.track_to_person.get(track_id)
    
    def cleanup_old_tracks(self, max_age: int = 30):
        """Remove tracks that haven't been seen for a while"""
        current_frame = self.frame_count
        tracks_to_remove = []
        
        for track_id, track_info in self.tracks.items():
            if current_frame - track_info['last_seen'] > max_age:
                tracks_to_remove.append(track_id)
        
        for track_id in tracks_to_remove:
            del self.tracks[track_id]
            if track_id in self.track_to_person:
                del self.track_to_person[track_id]

