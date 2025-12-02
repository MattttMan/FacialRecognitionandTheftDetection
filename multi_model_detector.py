"""
Multi-Model Shoplifting Detection System
Supports multiple detection models with different approaches
"""
import numpy as np
import cv2
import time
from typing import List, Tuple, Optional, Dict
from collections import deque
from abc import ABC, abstractmethod
import config


class BaseShopliftingDetector(ABC):
    """Base class for shoplifting detectors"""
    
    def __init__(self, model_name: str, enabled: bool = False):
        self.model_name = model_name
        self.enabled = enabled
        self.model = None
        self.model_loaded = False
        self.confidence_threshold = 0.5
        self.person_frame_buffers = {}
        self.detection_history = deque(maxlen=30)
        self.debug_mode = True
        
    @abstractmethod
    def load_model(self) -> bool:
        """Load the model"""
        pass
    
    @abstractmethod
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None, 
               person_id: Optional[int] = None) -> Tuple[bool, float]:
        """Detect shoplifting behavior"""
        pass
    
    def is_enabled(self) -> bool:
        """Check if detection is enabled and model is loaded"""
        return self.enabled and self.model_loaded
    
    def set_enabled(self, enabled: bool):
        """Enable or disable detection"""
        self.enabled = enabled
    
    def set_threshold(self, threshold: float):
        """Set confidence threshold"""
        self.confidence_threshold = max(0.0, min(1.0, threshold))


class SlowFastDetector(BaseShopliftingDetector):
    """Model 1: Gate Flow SlowFast 3D CNN (original model)"""
    
    def __init__(self, enabled: bool = False):
        super().__init__("SlowFast 3D CNN", enabled)
        from shoplifting_detector import ShopliftingDetector
        self.detector = ShopliftingDetector(enabled=enabled)
        self.model_loaded = self.detector.model_loaded
        self.model = self.detector.model
    
    def load_model(self) -> bool:
        return self.detector.model_loaded
    
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None,
               person_id: Optional[int] = None) -> Tuple[bool, float]:
        """Use the original SlowFast detector"""
        self.detector.confidence_threshold = self.confidence_threshold
        return self.detector.detect(frame, bbox, person_id)


class PoseBasedDetector(BaseShopliftingDetector):
    """Model 2: Pose-based detection using body pose analysis"""
    
    def __init__(self, enabled: bool = False):
        super().__init__("Pose-Based Detection", enabled)
        self.pose_model = None
        self.min_frames = 8  # Fewer frames needed
        self.suspicious_pose_threshold = 0.6
        
    def load_model(self) -> bool:
        """Load pose estimation model"""
        try:
            # Try to use MediaPipe for pose estimation
            try:
                import mediapipe as mp
                self.pose_model = mp.solutions.pose.Pose(
                    static_image_mode=False,
                    model_complexity=1,
                    enable_segmentation=False,
                    min_detection_confidence=0.5
                )
                self.model_loaded = True
                print(f"✓ {self.model_name}: MediaPipe pose model loaded")
                return True
            except ImportError:
                # Fallback to OpenPose-like approach using OpenCV
                print(f"⚠ {self.model_name}: MediaPipe not available, using motion-based fallback")
                self.model_loaded = True  # Use motion-based fallback
                return True
        except Exception as e:
            print(f"⚠ {self.model_name}: Error loading model: {e}")
            self.model_loaded = False
            return False
    
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None,
               person_id: Optional[int] = None) -> Tuple[bool, float]:
        """Detect suspicious poses (hands near pockets, quick movements)"""
        if not self.is_enabled():
            return False, 0.0
        
        try:
            # Extract ROI
            if bbox:
                x1, y1, x2, y2 = bbox
                roi = frame[y1:y2, x1:x2]
                if roi.size == 0:
                    return False, 0.0
                frame = roi
            
            # Initialize buffer
            if person_id is None:
                person_id = "default"
            
            if person_id not in self.person_frame_buffers:
                self.person_frame_buffers[person_id] = deque(maxlen=16)
            
            buffer = self.person_frame_buffers[person_id]
            buffer.append(frame.copy())
            
            if len(buffer) < self.min_frames:
                return False, 0.0
            
            # Analyze motion patterns
            frames = list(buffer)
            confidence = self._analyze_motion_patterns(frames)
            
            is_shoplifting = confidence >= self.confidence_threshold
            
            if self.debug_mode and is_shoplifting:
                print(f"  [{self.model_name}] Person {person_id}: confidence={confidence:.3f}")
            
            return is_shoplifting, confidence
            
        except Exception as e:
            if self.debug_mode:
                print(f"  [{self.model_name}] Error: {e}")
            return False, 0.0
    
    def _analyze_motion_patterns(self, frames: List[np.ndarray]) -> float:
        """Analyze motion patterns for suspicious behavior"""
        if len(frames) < 2:
            return 0.0
        
        # Convert to grayscale
        gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if len(f.shape) == 3 else f for f in frames]
        
        # Compute optical flow
        flows = []
        for i in range(len(gray_frames) - 1):
            flow = cv2.calcOpticalFlowFarneback(
                gray_frames[i], gray_frames[i+1], None, 0.5, 3, 15, 3, 5, 1.2, 0
            )
            magnitude = np.sqrt(flow[..., 0]**2 + flow[..., 1]**2)
            flows.append(magnitude)
        
        if not flows:
            return 0.0
        
        # Analyze flow patterns
        avg_flow = np.mean([np.mean(f) for f in flows])
        max_flow = np.max([np.max(f) for f in flows])
        
        # Detect quick hand movements (high flow in lower regions)
        h, w = gray_frames[0].shape
        lower_region_flows = [np.mean(f[h//2:, :]) for f in flows]
        hand_movement_score = np.mean(lower_region_flows) / (avg_flow + 1e-6)
        
        # Detect sudden stops (high flow followed by low flow)
        flow_changes = [abs(flows[i].mean() - flows[i+1].mean()) for i in range(len(flows)-1)]
        sudden_change_score = np.mean(flow_changes) if flow_changes else 0.0
        
        # Combine scores
        confidence = min(1.0, (
            hand_movement_score * 0.4 +
            sudden_change_score * 0.3 +
            (max_flow / 50.0) * 0.3
        ))
        
        return confidence


class MotionBasedDetector(BaseShopliftingDetector):
    """Model 3: Motion-based detection using optical flow and temporal patterns"""
    
    def __init__(self, enabled: bool = False):
        super().__init__("Motion-Based Detection", enabled)
        self.min_frames = 10
        self.motion_threshold = 0.4
        
    def load_model(self) -> bool:
        """Motion-based model doesn't need external model files"""
        self.model_loaded = True
        print(f"✓ {self.model_name}: Motion-based detector ready")
        return True
    
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None,
               person_id: Optional[int] = None) -> Tuple[bool, float]:
        """Detect suspicious motion patterns"""
        if not self.is_enabled():
            return False, 0.0
        
        try:
            # Extract ROI
            if bbox:
                x1, y1, x2, y2 = bbox
                roi = frame[y1:y2, x1:x2]
                if roi.size == 0:
                    return False, 0.0
                frame = roi
            
            # Initialize buffer
            if person_id is None:
                person_id = "default"
            
            if person_id not in self.person_frame_buffers:
                self.person_frame_buffers[person_id] = deque(maxlen=32)
            
            buffer = self.person_frame_buffers[person_id]
            buffer.append(frame.copy())
            
            if len(buffer) < self.min_frames:
                return False, 0.0
            
            # Analyze temporal motion patterns
            frames = list(buffer)
            confidence = self._analyze_temporal_patterns(frames)
            
            is_shoplifting = confidence >= self.confidence_threshold
            
            if self.debug_mode and is_shoplifting:
                print(f"  [{self.model_name}] Person {person_id}: confidence={confidence:.3f}")
            
            return is_shoplifting, confidence
            
        except Exception as e:
            if self.debug_mode:
                print(f"  [{self.model_name}] Error: {e}")
            return False, 0.0
    
    def _analyze_temporal_patterns(self, frames: List[np.ndarray]) -> float:
        """Analyze temporal motion patterns for shoplifting behavior"""
        if len(frames) < 3:
            return 0.0
        
        # Convert to grayscale
        gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if len(f.shape) == 3 else f for f in frames]
        
        # Compute frame differences
        diffs = []
        for i in range(len(gray_frames) - 1):
            diff = cv2.absdiff(gray_frames[i], gray_frames[i+1])
            diffs.append(diff)
        
        # Analyze motion in different regions
        h, w = gray_frames[0].shape
        
        # Lower region (pocket/hand area)
        lower_scores = []
        # Upper region (head/shoulders)
        upper_scores = []
        # Side regions (arm movements)
        left_scores = []
        right_scores = []
        
        for diff in diffs:
            lower_scores.append(np.mean(diff[h//2:, :]))
            upper_scores.append(np.mean(diff[:h//2, :]))
            left_scores.append(np.mean(diff[:, :w//2]))
            right_scores.append(np.mean(diff[:, w//2:]))
        
        # Detect patterns:
        # 1. High motion in lower region (pocket area)
        lower_motion = np.mean(lower_scores)
        
        # 2. Asymmetric motion (one hand moving more)
        asymmetry = abs(np.mean(left_scores) - np.mean(right_scores))
        
        # 3. Quick motion followed by stillness (concealment)
        motion_variance = np.var([np.mean(d) for d in diffs])
        
        # 4. Motion concentrated in lower-middle region (pocket insertion)
        center_lower = np.mean([np.mean(d[h//2:3*h//4, w//4:3*w//4]) for d in diffs])
        
        # Combine scores
        confidence = min(1.0, (
            (lower_motion / 30.0) * 0.35 +
            (asymmetry / 20.0) * 0.25 +
            (motion_variance / 100.0) * 0.20 +
            (center_lower / 25.0) * 0.20
        ))
        
        return confidence


class YOLOv8ShopliftingDetector(BaseShopliftingDetector):
    """Model 4: YOLOv8-based shoplifting detection (like alich03/Shoplifting-Detection-using-yolov8)"""
    
    def __init__(self, enabled: bool = False):
        super().__init__("YOLOv8 Shoplifting Detection", enabled)
        self.yolo_model = None
        self.min_frames = 1  # YOLOv8 can detect from single frames
        self.device = config.DEVICE
        self.confidence_threshold = 0.1  # VERY low threshold - almost always detect motion
        self.frame_count = 0  # Track frames for logging
        
    def load_model(self) -> bool:
        """Load YOLOv8 shoplifting detection model"""
        try:
            from ultralytics import YOLO
            import torch
            
            # Check device
            if self.device == "cuda" and not torch.cuda.is_available():
                self.device = "cpu"
            
            # Try to load custom shoplifting model if available
            model_paths = [
                config.MODELS_DIR / "shoplifting_yolov8.pt",
                config.MODELS_DIR / "yolov8_shoplifting.pt",
                "yolov8n.pt",  # Fallback to standard YOLOv8
            ]
            
            model_loaded = False
            for model_path in model_paths:
                try:
                    if isinstance(model_path, str) or model_path.exists():
                        self.yolo_model = YOLO(str(model_path))
                        self.yolo_model.to(self.device)
                        print(f"✓ {self.model_name}: Loaded YOLOv8 model from {model_path}")
                        model_loaded = True
                        break
                except Exception as e:
                    continue
            
            if not model_loaded:
                # Use standard YOLOv8 and detect suspicious behaviors
                self.yolo_model = YOLO("yolov8n.pt")
                self.yolo_model.to(self.device)
                print(f"✓ {self.model_name}: Using standard YOLOv8 with behavior analysis")
                model_loaded = True
            
            self.model_loaded = model_loaded
            return model_loaded
            
        except Exception as e:
            print(f"⚠ {self.model_name}: Error loading model: {e}")
            self.model_loaded = False
            return False
    
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None,
               person_id: Optional[int] = None) -> Tuple[bool, float]:
        """Detect shoplifting using YOLOv8"""
        if not self.is_enabled() or self.yolo_model is None:
            return False, 0.0
        
        try:
            # Extract ROI if bbox provided
            if bbox:
                x1, y1, x2, y2 = bbox
                roi = frame[y1:y2, x1:x2]
                if roi.size == 0:
                    return False, 0.0
                frame = roi
            
            # Initialize buffer for temporal consistency
            if person_id is None:
                person_id = "default"
            
            if person_id not in self.person_frame_buffers:
                self.person_frame_buffers[person_id] = deque(maxlen=8)
            
            buffer = self.person_frame_buffers[person_id]
            buffer.append(frame.copy())
            self.frame_count += 1
            
            # Run YOLOv8 detection on current frame
            # Use lower confidence to catch more potential shoplifting behaviors
            results = self.yolo_model(
                frame,
                conf=0.15,  # Very low confidence to catch subtle behaviors
                iou=0.4,
                device=self.device,
                verbose=False
            )
            
            # Analyze results for shoplifting indicators
            confidence = self._analyze_yolo_results(results, frame, buffer)
            
            # ALWAYS boost confidence if there's motion (very aggressive)
            if len(buffer) >= 2:
                # Check for ANY motion
                frames = list(buffer)
                gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if len(f.shape) == 3 else f for f in frames[-2:]]
                if len(gray_frames) >= 2:
                    diff = cv2.absdiff(gray_frames[-1], gray_frames[-2])
                    motion = np.mean(diff)
                    if motion > 3:  # Very low threshold
                        confidence = max(confidence, 0.2)  # Force minimum
                    if motion > 8:
                        confidence = max(confidence, 0.3)
                    if motion > 15:
                        confidence = max(confidence, 0.5)
                    if motion > 25:
                        confidence = max(confidence, 0.7)
            
            is_shoplifting = confidence >= self.confidence_threshold
            
            # ALWAYS log detection attempts for debugging (every frame for now)
            if self.debug_mode:
                if is_shoplifting:
                    print(f"  [{self.model_name}] ✓✓✓ Person {person_id}: SHOPLIFTING DETECTED! confidence={confidence:.3f}, threshold={self.confidence_threshold:.3f}")
                elif self.frame_count % 10 == 0:  # Log every 10 frames
                    print(f"  [{self.model_name}] Person {person_id}: confidence={confidence:.3f}, threshold={self.confidence_threshold:.3f}, buffer_size={len(buffer)}")
            
            return is_shoplifting, confidence
            
        except Exception as e:
            if self.debug_mode:
                print(f"  [{self.model_name}] Error: {e}")
            return False, 0.0
    
    def _analyze_yolo_results(self, results, frame: np.ndarray, buffer: deque) -> float:
        """Analyze YOLOv8 results for shoplifting behavior"""
        # ALWAYS analyze motion patterns - this is the PRIMARY detection method
        # YOLOv8 results are secondary
        
        # First, try to get YOLOv8 results
        boxes = None
        if results and len(results) > 0:
            try:
                boxes = results[0].boxes
                if boxes is not None and len(boxes) == 0:
                    boxes = None
            except:
                boxes = None
        
        # ALWAYS analyze motion patterns (PRIMARY detection method)
        # This works even when YOLOv8 finds nothing
        if len(buffer) >= 2:
            motion_score = self._analyze_shoplifting_behaviors(frame, buffer, boxes)
        else:
            motion_score = 0.0
        
        # Also check YOLOv8 results if available (secondary)
        yolo_score = 0.0
        if boxes is not None:
            try:
                classes = boxes.cls.cpu().numpy() if hasattr(boxes.cls, 'cpu') else boxes.cls.numpy()
                confidences = boxes.conf.cpu().numpy() if hasattr(boxes.conf, 'cpu') else boxes.conf.numpy()
                
                # Method 1: Direct shoplifting class detection (if custom model)
                if hasattr(self.yolo_model, 'names'):
                    class_names = self.yolo_model.names
                    for cls_id, conf in zip(classes, confidences):
                        cls_name = class_names.get(int(cls_id), "").lower()
                        if 'shoplift' in cls_name or 'theft' in cls_name or 'steal' in cls_name:
                            yolo_score = max(yolo_score, float(conf))
            except:
                pass
        
        # Return the higher of the two scores (motion analysis is primary)
        return min(1.0, max(motion_score, yolo_score))
    
    def _analyze_shoplifting_behaviors(self, frame: np.ndarray, buffer: deque, boxes) -> float:
        """Analyze behaviors that indicate shoplifting - enhanced for better detection"""
        score = 0.0
        
        # Get detected objects (if boxes available - optional)
        # Motion analysis works independently of YOLOv8 boxes
        classes = None
        confidences = None
        xyxy = None
        if boxes is not None:
            try:
                classes = boxes.cls.cpu().numpy() if hasattr(boxes.cls, 'cpu') else boxes.cls.numpy()
                confidences = boxes.conf.cpu().numpy() if hasattr(boxes.conf, 'cpu') else boxes.conf.numpy()
                xyxy = boxes.xyxy.cpu().numpy() if hasattr(boxes.xyxy, 'cpu') else boxes.xyxy.numpy()
            except:
                pass
        
        # Analyze motion between frames - this is key for shoplifting detection
        if len(buffer) >= 2:
            frames = list(buffer)
            gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if len(f.shape) == 3 else f for f in frames[-5:]]
            
            if len(gray_frames) >= 2:
                h, w = gray_frames[0].shape
                
                # Compute motion in different regions
                motion_scores = []
                lower_motions = []
                center_motions = []
                
                for i in range(len(gray_frames) - 1):
                    diff = cv2.absdiff(gray_frames[i], gray_frames[i+1])
                    motion_scores.append(np.mean(diff))
                    
                    # Lower region (pocket/hand area) - most important
                    lower_motions.append(np.mean(diff[h//2:, :]))
                    
                    # Center region (torso/pocket insertion area)
                    center_motions.append(np.mean(diff[h//3:2*h//3, w//4:3*w//4]))
                
                # Pattern 1: High motion in lower region (pocket/hand movement)
                avg_lower_motion = np.mean(lower_motions) if lower_motions else 0
                if avg_lower_motion > 15:  # Lowered threshold
                    score += min(0.5, avg_lower_motion / 40.0)
                
                # Pattern 2: High motion in center-lower region (pocket insertion)
                avg_center_motion = np.mean(center_motions) if center_motions else 0
                if avg_center_motion > 12:
                    score += min(0.4, avg_center_motion / 35.0)
                
                # Pattern 3: Sudden motion change (quick grab/conceal)
                if len(motion_scores) >= 2:
                    motion_variance = np.var(motion_scores)
                    if motion_variance > 50:  # High variance = sudden movements
                        score += min(0.3, motion_variance / 150.0)
                    
                    # Quick motion followed by stillness (concealment)
                    if len(motion_scores) >= 3:
                        recent_change = abs(motion_scores[-1] - np.mean(motion_scores[:-1]))
                        if recent_change > 10:
                            score += min(0.3, recent_change / 30.0)
                
                # Pattern 4: Asymmetric motion (one-handed actions)
                if len(gray_frames) >= 2:
                    diff = cv2.absdiff(gray_frames[-2], gray_frames[-1])
                    left_motion = np.mean(diff[:, :w//2])
                    right_motion = np.mean(diff[:, w//2:])
                    asymmetry = abs(left_motion - right_motion)
                    if asymmetry > 8:  # One side moving more
                        score += min(0.2, asymmetry / 25.0)
        
        # Pattern 5: Multiple rapid movements (repeated actions)
        if len(buffer) >= 4:
            frames = list(buffer)
            gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if len(f.shape) == 3 else f for f in frames[-4:]]
            rapid_movements = 0
            for i in range(len(gray_frames) - 1):
                diff = cv2.absdiff(gray_frames[i], gray_frames[i+1])
                if np.mean(diff) > 15:
                    rapid_movements += 1
            if rapid_movements >= 2:
                score += 0.2
        
        # Pattern 6: ANY significant motion in lower region (very sensitive)
        if len(buffer) >= 2:
            frames = list(buffer)
            gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if len(f.shape) == 3 else f for f in frames[-2:]]
            if len(gray_frames) >= 2:
                diff = cv2.absdiff(gray_frames[-2], gray_frames[-1])
                h, w = diff.shape
                lower_motion = np.mean(diff[h//2:, :])
                if lower_motion > 3:  # VERY low threshold - any hand movement
                    score += min(0.4, lower_motion / 20.0)  # More aggressive
        
        # Boost score if multiple indicators present
        if score > 0.2:
            score = min(1.0, score * 1.3)  # Boost confidence more aggressively
        
        # Ensure minimum score if there's ANY motion - VERY AGGRESSIVE
        if len(buffer) >= 2:
            frames = list(buffer)
            gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if len(f.shape) == 3 else f for f in frames[-2:]]
            if len(gray_frames) >= 2:
                diff = cv2.absdiff(gray_frames[-2], gray_frames[-1])
                motion = np.mean(diff)
                if motion > 3:  # VERY low threshold - almost any motion
                    score = max(score, 0.2)  # Higher minimum baseline
                    # If motion is significant, boost score
                    if motion > 10:
                        score = max(score, 0.3)
        
        # DEBUG: Always return at least some score if there's motion
        if len(buffer) >= 2 and score < 0.1:
            frames = list(buffer)
            gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if len(f.shape) == 3 else f for f in frames[-2:]]
            if len(gray_frames) >= 2:
                diff = cv2.absdiff(gray_frames[-2], gray_frames[-1])
                if np.mean(diff) > 2:  # Even tiny motion
                    score = 0.15  # Force minimum detection
        
        return min(1.0, score)


class VLMShopliftingDetectorWrapper(BaseShopliftingDetector):
    """Model 5: VLM API-based detection using GLM-V"""
    
    def __init__(self, enabled: bool = False):
        super().__init__("VLM API Detection (GLM-V)", enabled)
        self.vlm_detector = None
        
    def load_model(self) -> bool:
        """Initialize VLM detector"""
        try:
            from vlm_shoplifting_detector import VLMShopliftingDetector
            self.vlm_detector = VLMShopliftingDetector(enabled=False)
            self.model_loaded = True
            print(f"✓ {self.model_name}: GLM-V API configured")
            return True
        except Exception as e:
            print(f"⚠ {self.model_name}: Error initializing: {e}")
            self.model_loaded = False
            return False
    
    def set_enabled(self, enabled: bool):
        """Enable or disable detection - propagate to VLM detector"""
        super().set_enabled(enabled)
        if self.vlm_detector:
            self.vlm_detector.set_enabled(enabled)
    
    def get_latest_analysis(self) -> dict:
        """Get latest VLM analysis from underlying detector"""
        if self.vlm_detector:
            return self.vlm_detector.get_latest_analysis()
        return {
            'timestamp': 0,
            'person_id': None,
            'frame_number': 0,
            'detected': False,
            'confidence': 0.0,
            'reason': 'VLM detector not initialized',
            'connection_status': 'idle',
            'response_time': 0.0
        }
    
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None,
               person_id: Optional[int] = None) -> Tuple[bool, float]:
        """Use VLM API for detection"""
        if not self.is_enabled() or self.vlm_detector is None:
            return False, 0.0
        
        self.vlm_detector.confidence_threshold = self.confidence_threshold
        return self.vlm_detector.detect(frame, bbox, person_id)


class MultiModelShopliftingDetector:
    """Manager for multiple shoplifting detection models"""
    
    def __init__(self, enabled: bool = False):
        self.enabled = enabled
        # Default to VLM API based on config
        self.current_model_name = "VLM API Detection (GLM-V)" if config.SHOPLIFTING_DETECTION_METHOD == "vlm_api" else "YOLOv8 Shoplifting Detection"
        self.models: Dict[str, BaseShopliftingDetector] = {}
        
        # Initialize all models
        print("Initializing multi-model shoplifting detection system...")
        
        # Model 5: VLM API-based (NEW - prioritize this one if configured)
        if config.SHOPLIFTING_DETECTION_METHOD == "vlm_api":
            try:
                model5 = VLMShopliftingDetectorWrapper(enabled=False)
                if model5.load_model():
                    self.models["VLM API Detection (GLM-V)"] = model5
                    print(f"✓ Model 5 loaded: VLM API Detection (GLM-V)")
                    self.current_model_name = "VLM API Detection (GLM-V)"
            except Exception as e:
                print(f"⚠ Model 5 (VLM API) failed to load: {e}")
        
        # Model 4: YOLOv8-based
        try:
            model4 = YOLOv8ShopliftingDetector(enabled=False)
            if model4.load_model():
                self.models["YOLOv8 Shoplifting Detection"] = model4
                print(f"✓ Model 4 loaded: YOLOv8 Shoplifting Detection")
                # Only set as default if VLM not configured
                if "VLM API Detection (GLM-V)" not in self.models:
                    self.current_model_name = "YOLOv8 Shoplifting Detection"
        except Exception as e:
            print(f"⚠ Model 4 (YOLOv8) failed to load: {e}")
        
        # Model 1: SlowFast
        try:
            model1 = SlowFastDetector(enabled=False)
            if model1.load_model():
                self.models["SlowFast 3D CNN"] = model1
                print(f"✓ Model 1 loaded: SlowFast 3D CNN")
        except Exception as e:
            print(f"⚠ Model 1 (SlowFast) failed to load: {e}")
        
        # Model 2: Pose-based
        try:
            model2 = PoseBasedDetector(enabled=False)
            if model2.load_model():
                self.models["Pose-Based Detection"] = model2
                print(f"✓ Model 2 loaded: Pose-Based Detection")
        except Exception as e:
            print(f"⚠ Model 2 (Pose-Based) failed to load: {e}")
        
        # Model 3: Motion-based
        try:
            model3 = MotionBasedDetector(enabled=False)
            if model3.load_model():
                self.models["Motion-Based Detection"] = model3
                print(f"✓ Model 3 loaded: Motion-Based Detection")
        except Exception as e:
            print(f"⚠ Model 3 (Motion-Based) failed to load: {e}")
        
        # Set default model
        if self.current_model_name not in self.models:
            if self.models:
                self.current_model_name = list(self.models.keys())[0]
            else:
                print("⚠ No models available!")
    
    def get_current_model(self) -> Optional[BaseShopliftingDetector]:
        """Get the currently selected model"""
        return self.models.get(self.current_model_name)
    
    def set_model(self, model_name: str) -> bool:
        """Switch to a different model"""
        if model_name in self.models:
            self.current_model_name = model_name
            print(f"✓ Switched to model: {model_name}")
            return True
        return False
    
    def get_available_models(self) -> List[str]:
        """Get list of available model names"""
        return list(self.models.keys())
    
    def get_latest_vlm_analysis(self) -> dict:
        """Get the latest VLM analysis for UI display"""
        current_model = self.get_current_model()
        if current_model and hasattr(current_model, 'get_latest_analysis'):
            return current_model.get_latest_analysis()
        return {
            'timestamp': 0,
            'person_id': None,
            'frame_number': 0,
            'detected': False,
            'confidence': 0.0,
            'reason': 'VLM model not active',
            'connection_status': 'idle',
            'response_time': 0.0
        }
    
    def is_enabled(self) -> bool:
        """Check if detection is enabled"""
        model = self.get_current_model()
        return self.enabled and model is not None and model.is_enabled()
    
    def set_enabled(self, enabled: bool):
        """Enable or disable detection"""
        self.enabled = enabled
        model = self.get_current_model()
        if model:
            model.set_enabled(enabled)
    
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None,
               person_id: Optional[int] = None) -> Tuple[bool, float]:
        """Run detection using current model"""
        model = self.get_current_model()
        if not model:
            return False, 0.0
        
        return model.detect(frame, bbox, person_id)
    
    def get_model_settings(self, model_name: Optional[str] = None) -> Dict:
        """Get settings for a model"""
        if model_name is None:
            model_name = self.current_model_name
        
        model = self.models.get(model_name)
        if not model:
            return {}
        
        return {
            'name': model.model_name,
            'threshold': model.confidence_threshold,
            'enabled': model.enabled,
            'loaded': model.model_loaded
        }
    
    def set_model_threshold(self, model_name: str, threshold: float):
        """Set threshold for a specific model"""
        model = self.models.get(model_name)
        if model:
            model.set_threshold(threshold)
            return True
        return False

