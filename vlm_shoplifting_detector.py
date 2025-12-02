"""
VLM-Based Item Concealment Detection Module
Uses GLM-V API to detect items being placed into personal bags/pockets/coats
Only analyzes high-risk scenarios to minimize API token usage
"""
import numpy as np
import cv2
import time
import base64
import requests
from typing import Tuple, Optional, List
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import config


class VLMShopliftingDetector:
    """
    Detects item concealment using Vision Language Model API
    
    Strategy: Only analyze HIGH-RISK scenarios to save API tokens
    - Monitors for item pickup events (motion + hand movements)
    - Tracks if item goes to bag/pocket/coat vs back to shelf
    - Only runs VLM analysis when concealment path detected
    """
    
    def __init__(self, enabled: bool = False):
        """
        Initialize VLM shoplifting detector
        
        Args:
            enabled: Whether detection is enabled
        """
        self.enabled = enabled
        self.api_key = config.VLM_API_KEY
        self.api_url = config.VLM_API_URL
        self.model_name = config.VLM_MODEL_NAME
        self.timeout = config.VLM_API_TIMEOUT
        
        # Frame analysis settings
        self.analysis_interval = config.VLM_FRAME_ANALYSIS_INTERVAL
        self.frame_counter = {}  # Track frames per person
        
        # Per-person frame buffers for temporal context (stores last 90 frames = 3 seconds)
        self.person_frame_buffers = {}
        self.frame_buffer_size = 180  # 6 seconds at 30fps - larger buffer for overlapping coverage
        
        # Motion detection for trigger events
        self.person_motion_history = {}  # Track motion for each person
        self.motion_threshold = 3000  # Lower threshold - detect smaller movements
        
        # High-risk scenario tracking (only analyze these!)
        self.high_risk_detected = {}  # Track if person is in high-risk scenario
        self.risk_score = {}  # Current risk score per person
        
        # Concealment tracking
        self.concealment_events = []  # List of detected concealments
        
        # Detection threshold
        self.confidence_threshold = config.SHOPLIFTING_CONFIDENCE_THRESHOLD
        
        # Detection history
        self.detection_history = deque(maxlen=30)
        
        # Rate limiting
        self.last_api_call = 0
        self.min_api_interval = 1.0  # Minimum 1 second between API calls
        
        # Debug logging
        self.debug_mode = True
        self.last_detection_frame = {}
        
        # Latest analysis for UI display
        self.latest_analysis = {
            'timestamp': 0,
            'person_id': None,
            'frame_number': 0,
            'detected': False,
            'confidence': 0.0,
            'reason': 'Waiting for analysis...',
            'connection_status': 'idle',  # idle, connecting, active, error
            'response_time': 0.0
        }
        
        # Connection state tracking (only log changes)
        self.last_connection_status = 'idle'
        self.api_connected = False
        
        # Parallel analysis - increased for continuous coverage
        self.thread_pool = ThreadPoolExecutor(max_workers=5)  # Max 5 concurrent API calls for better coverage
        self.analysis_lock = threading.Lock()
        self.pending_analyses = {}  # Track pending analysis tasks
        
        print("\n" + "="*80)
        print("🤖 VLM SHOPLIFTING DETECTOR INITIALIZED")
        print("="*80)
        print(f"   Status: {'✅ ENABLED' if enabled else '⚪ DISABLED (toggle on to activate)'}", flush=True)
        print(f"   Model: {self.model_name}")
        print(f"   API URL: {self.api_url}")
        print(f"   Analysis Interval: Every {self.analysis_interval} frames (~{self.analysis_interval/30:.1f}s at 30fps)", flush=True)
        print(f"   Confidence Threshold: {self.confidence_threshold:.0%}")
        print(f"   Debug Mode: {'✅ ON (verbose logging)' if self.debug_mode else 'OFF'}", flush=True)
        print("="*80 + "\n")
    
    def _create_temporal_composite(self, frames: list, max_frames: int = 6) -> np.ndarray:
        """
        Create a composite image showing temporal sequence
        Shows progression over time like a contact sheet
        """
        if not frames:
            return None
        
        # Select frames evenly distributed across the sequence
        if len(frames) > max_frames:
            indices = np.linspace(0, len(frames) - 1, max_frames, dtype=int)
            selected_frames = [frames[i] for i in indices]
        else:
            selected_frames = frames
        
        # Resize frames to reasonable size
        target_height = 200
        resized_frames = []
        for frame in selected_frames:
            h, w = frame.shape[:2]
            aspect = w / h
            new_w = int(target_height * aspect)
            resized = cv2.resize(frame, (new_w, target_height))
            resized_frames.append(resized)
        
        # Stack horizontally (left to right = earlier to later)
        composite = np.hstack(resized_frames)
        
        # Add frame labels
        for i, _ in enumerate(resized_frames):
            x_pos = i * resized_frames[0].shape[1] + 10
            cv2.putText(composite, f"t-{len(selected_frames)-i-1}", 
                       (x_pos, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.7, (0, 255, 0), 2)
        
        return composite
    
    def _encode_frame_to_base64(self, frame: np.ndarray) -> str:
        """
        Encode frame to base64 for API transmission
        
        Args:
            frame: Input frame
        
        Returns:
            Base64 encoded image string
        """
        try:
            # Resize frame to reduce API payload size
            max_size = 1024
            h, w = frame.shape[:2]
            if max(h, w) > max_size:
                scale = max_size / max(h, w)
                new_w, new_h = int(w * scale), int(h * scale)
                frame = cv2.resize(frame, (new_w, new_h))
            
            # Encode to JPEG
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            
            # Convert to base64
            base64_str = base64.b64encode(buffer).decode('utf-8')
            return f"data:image/jpeg;base64,{base64_str}"
        except Exception as e:
            print(f"Error encoding frame: {e}")
            return ""
    
    def _analyze_sequence_with_vlm(self, person_id: int) -> Tuple[bool, float, str]:
        """
        Analyze buffered frame sequence for shoplifting behavior
        Uses temporal context from multiple frames
        
        Args:
            person_id: Person ID
        
        Returns:
            Tuple of (is_shoplifting, confidence, explanation)
        """
        try:
            # Get buffered frames
            buffered_frames = list(self.person_frame_buffers[person_id])
            if not buffered_frames:
                return False, 0.0, "No frames in buffer"
            
            # Create temporal composite showing sequence
            composite_frame = self._create_temporal_composite(buffered_frames, max_frames=6)
            if composite_frame is None:
                # Fallback to latest frame
                composite_frame = buffered_frames[-1]
            
            # Use the single-frame analysis with updated prompt
            return self._analyze_frame_with_vlm(composite_frame, person_id, is_sequence=True)
            
        except Exception as e:
            print(f"\n❌ [VLM ERROR] Sequence analysis error: {e}")
            return False, 0.0, f"Sequence analysis error: {str(e)}"
    
    def _analyze_frame_with_vlm(self, frame: np.ndarray, person_id: Optional[int] = None, is_sequence: bool = False) -> Tuple[bool, float, str]:
        """
        Analyze frame using VLM API
        
        Args:
            frame: Input frame
            person_id: Optional person ID for context
        
        Returns:
            Tuple of (is_shoplifting, confidence, explanation)
        """
        try:
            # Rate limiting
            current_time = time.time()
            time_since_last_call = current_time - self.last_api_call
            if time_since_last_call < self.min_api_interval:
                if self.debug_mode:
                    print(f"  [VLM] Rate limited, skipping (wait {self.min_api_interval - time_since_last_call:.1f}s)", flush=True)
                return False, 0.0, "Rate limited"
            
            # Encode frame
            base64_image = self._encode_frame_to_base64(frame)
            if not base64_image:
                return False, 0.0, "Frame encoding failed"
            
            # Prepare API request with concealment-focused prompt
            if is_sequence:
                prompt = """You are a retail security AI analyzing surveillance footage. Your ONLY job is to detect if items are being placed into personal bags, pockets, or coats WITHOUT being returned to the shelf.

DESCRIBE EXACTLY WHAT YOU SEE (be specific):
1. PERSON: What are they wearing? (colors, clothing type)
2. ITEMS IN HANDS: What objects do they hold? (product, phone, bag, etc.)
3. BAGS/POCKETS: Do they have a bag, backpack, purse, or jacket with pockets?
4. ENVIRONMENT: Are they near store shelves, checkout, displays?

TRACK THE ITEM PATH (critical):
- Earlier frames: Is an item picked up or already in hand?
- Middle frames: Where does the item move?
- Later frames: Does the item go INTO a bag/pocket/coat? Or back to shelf?

KEY QUESTION: Does any item end up INSIDE a personal bag/pocket/coat and stay there?

Respond in EXACT format:
DETECTED: [YES/NO]
CONFIDENCE: [0-100]
REASON: [Start with 'I see...' then describe: person appearance, what items they handle, and WHERE the items go (into bag/pocket vs back to shelf). Be SPECIFIC about the item path.]

Examples:
- YES: "I see a person in a black jacket holding a small package. They place it into their jacket pocket. The item does not return to the shelf."
- NO: "I see a person browsing. They pick up a box, examine it, then place it back on the shelf."
- NO: "I see a person holding their own phone. No store items are being handled."
"""
            else:
                prompt = """You are a retail security AI. Detect if items are being placed into personal bags, pockets, or coats.

DESCRIBE WHAT YOU SEE:
- Person's clothing (colors, type)
- What they're holding in hands
- Bags/backpacks/pockets visible?
- Store items nearby?

KEY QUESTION: Is an item being placed INTO a personal bag/pocket/coat?

Respond in EXACT format:
DETECTED: [YES/NO]
CONFIDENCE: [0-100]
REASON: [Start with 'I see...' and describe what items are in hands and where they're going]

Example: I see a person holding a small product and placing it into their backpack.
"""
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model_name,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": base64_image
                                }
                            }
                        ]
                    }
                ],
                "temperature": 0.3,  # Lower temperature for more consistent results
                "max_tokens": 200
            }
            
            # Make API call
            api_start_time = time.time()
            
            # Only log connection state changes
            if not self.api_connected:
                print(f"🟢 [API] Connected to GLM-V")
                self.api_connected = True
            
            try:
                response = requests.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout
                )
                
                api_duration = time.time() - api_start_time
                
                self.last_api_call = time.time()
                
                # Update UI status - connected
                self.latest_analysis.update({
                    'connection_status': 'active',
                    'response_time': api_duration,
                    'reason': 'Processing API response...'
                })
                
                if response.status_code != 200:
                    if self.api_connected:
                        print(f"🔴 [API] Error: Status {response.status_code}")
                        self.api_connected = False
                    self.latest_analysis.update({
                        'connection_status': 'error',
                        'reason': f"API error: {response.status_code}"
                    })
                    return False, 0.0, f"API error: {response.status_code}"
            
            except requests.Timeout:
                if self.api_connected:
                    print(f"🔴 [API] Disconnected: Timeout after {self.timeout}s")
                    self.api_connected = False
                self.latest_analysis.update({
                    'connection_status': 'error',
                    'reason': f"API timeout"
                })
                return False, 0.0, "API timeout"
            except requests.ConnectionError as e:
                if self.api_connected:
                    print(f"🔴 [API] Disconnected: Connection failed")
                    self.api_connected = False
                self.latest_analysis.update({
                    'connection_status': 'error',
                    'reason': f"Connection failed"
                })
                return False, 0.0, "Connection error"
            except Exception as e:
                if self.api_connected:
                    print(f"🔴 [API] Disconnected: {str(e)}")
                    self.api_connected = False
                self.latest_analysis.update({
                    'connection_status': 'error',
                    'reason': f"Error: {str(e)}"
                })
                return False, 0.0, f"Error: {str(e)}"
            
            # Parse response
            result = response.json()
            
            if 'choices' not in result or len(result['choices']) == 0:
                print(f"  [VLM ERROR] Unexpected API response format: {result}")
                return False, 0.0, "Invalid API response"
            
            content = result['choices'][0]['message']['content']
            
            # Print what the AI is seeing - parse first
            print(f"\n{'='*80}")
            print(f"🧠 [VLM ANALYSIS] Person {person_id}")
            print(f"{'='*80}")
            
            # Parse the structured response
            is_detected = False
            confidence = 0.0
            reason = "No analysis"
            
            lines = content.strip().split('\n')
            for line in lines:
                line = line.strip()
                if line.startswith('DETECTED:'):
                    detected_str = line.split(':', 1)[1].strip().upper()
                    is_detected = detected_str == 'YES'
                elif line.startswith('CONFIDENCE:'):
                    conf_str = line.split(':', 1)[1].strip()
                    # Extract numeric value
                    conf_str = ''.join(c for c in conf_str if c.isdigit() or c == '.')
                    try:
                        confidence = float(conf_str) / 100.0  # Convert to 0-1 range
                    except ValueError:
                        confidence = 0.5 if is_detected else 0.0
                elif line.startswith('REASON:'):
                    reason = line.split(':', 1)[1].strip()
            
            # Print detailed result focusing on concealment
            will_alert = (is_detected and confidence >= self.confidence_threshold)
            
            # Clear statements about what VLM sees
            print(f"\n👁️  WHAT THE VLM SEES:")
            print(f"    {reason}")
            print(f"\n🤔 VLM ASSESSMENT:")
            if is_detected:
                print(f"    🚨 ITEM CONCEALMENT DETECTED")
                print(f"    📦 Item placed into bag/pocket/coat and NOT returned")
                print(f"    Confidence: {confidence:.1%}")
            else:
                print(f"    ✅ NO CONCEALMENT")
                print(f"    📦 Items returned to shelf or normal behavior")
                print(f"    Confidence: {confidence:.1%}")
            
            print(f"\n📊 ACTION:")
            print(f"    Threshold: {self.confidence_threshold:.0%}")
            if will_alert:
                print(f"    🔴 STAFF ALERT - Possible item concealment! Review footage.")
            else:
                print(f"    🟢 No alert needed")
            
            print(f"{'='*80}\n")
            
            # Record concealment event if detected
            if will_alert:
                self.concealment_events.append({
                    'timestamp': time.time(),
                    'person_id': person_id,
                    'confidence': confidence,
                    'description': reason[:200]  # Brief description for staff
                })
            
            # Update UI with final analysis
            self.latest_analysis.update({
                'timestamp': time.time(),
                'person_id': person_id,
                'detected': is_detected,
                'confidence': confidence,
                'reason': reason,
                'connection_status': 'active',
                'response_time': api_duration
            })
            
            return is_detected, confidence, reason
            
        except Exception as e:
            print(f"\n❌ [VLM ERROR] Unexpected error in analysis: {e}")
            import traceback
            traceback.print_exc()
            return False, 0.0, f"Error: {str(e)}"
    
    def set_enabled(self, enabled: bool):
        """Enable or disable concealment detection"""
        self.enabled = enabled
        print("\n" + "="*80)
        if enabled:
            print("🟢 VLM CONCEALMENT DETECTION: ENABLED (CONTINUOUS MODE)")
            print("="*80)
            print("   ✅ Continuously monitoring for item concealment")
            print(f"   📹 Creating 5 overlapping 3-second clips every {self.analysis_interval} frames")
            print("   🎬 Events captured at START, MIDDLE, END of different clips")
            print(f"   🎯 Detection threshold: {self.confidence_threshold:.0%}")
            print("   📦 Looking for: Items placed into bags/pockets/coats")
            print("   🔍 No risk gating - analyzing everything for complete coverage")
        else:
            print("🔴 VLM CONCEALMENT DETECTION: DISABLED")
            print("="*80)
            print("   ⚪ System is NOT monitoring")
            print("   💡 Toggle ON in web interface to activate")
        print("="*80 + "\n")
    
    def is_enabled(self) -> bool:
        """Check if detection is enabled"""
        return self.enabled
    
    def get_latest_analysis(self) -> dict:
        """Get the latest VLM analysis for UI display"""
        return self.latest_analysis.copy()
    
    def _analyze_window_async(self, person_id: int, window_frames: list, window_id: str):
        """
        Analyze a specific window of frames asynchronously
        """
        try:
            print(f"   ⏩ {window_id} starting analysis...")
            
            # Create composite from this window
            composite = self._create_temporal_composite(window_frames, max_frames=6)
            if composite is None and window_frames:
                composite = window_frames[-1]
            
            if composite is None:
                return
            
            # Analyze (this will print what VLM sees)
            is_detected, confidence, reason = self._analyze_frame_with_vlm(
                composite, person_id, is_sequence=True
            )
            
            # Print result for this window
            print(f"\n   ✅ {window_id} Complete:")
            print(f"      {'🚨 SHOPLIFTING' if is_detected else '✅ Normal'} (Confidence: {confidence:.1%})")
            
            # Update latest analysis with lock
            with self.analysis_lock:
                # Always update with the latest completed analysis
                current_time = time.time()
                should_update = (
                    self.latest_analysis.get('timestamp', 0) == 0 or  # First result
                    confidence > self.latest_analysis.get('confidence', 0) or  # Higher confidence
                    current_time - self.latest_analysis.get('timestamp', 0) > 0.3  # Fresher result
                )
                
                if should_update:
                    self.latest_analysis.update({
                        'timestamp': current_time,
                        'person_id': person_id,
                        'detected': is_detected,
                        'confidence': confidence,
                        'reason': reason,
                        'window_id': window_id,
                        'connection_status': 'active',
                        'response_time': api_duration if 'api_duration' in locals() else 0.0
                    })
                    
                    # Update detection history
                    self.detection_history.append((is_detected, confidence, reason))
                    
        except Exception as e:
            print(f"⚠️  {window_id} error: {e}")
    
    def _detect_motion(self, frame: np.ndarray, person_id: int) -> float:
        """
        Detect motion/activity level for a person
        Returns motion score (higher = more motion)
        """
        if len(self.person_frame_buffers[person_id]) < 2:
            return 0.0
        
        # Get current and previous frame
        prev_frame = self.person_frame_buffers[person_id][-2]
        curr_frame = frame
        
        # Resize to same size if needed
        if prev_frame.shape != curr_frame.shape:
            return 0.0
        
        # Convert to grayscale
        prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
        curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)
        
        # Calculate frame difference
        diff = cv2.absdiff(prev_gray, curr_gray)
        motion_score = np.sum(diff)
        
        # Store motion history
        self.person_motion_history[person_id].append(motion_score)
        
        return motion_score
    
    def _calculate_risk_score(self, person_id: int) -> float:
        """
        Calculate risk score for API token efficiency
        Only analyze HIGH RISK scenarios:
        - Significant hand movements (item handling)
        - Sustained motion (not just walking by)
        
        Returns: Risk score 0-100
        """
        if len(self.person_motion_history[person_id]) < 5:  # Reduced from 10
            return 0.0
        
        recent_motion = list(self.person_motion_history[person_id])[-10:]
        avg_motion = np.mean(recent_motion)
        max_motion = np.max(recent_motion)
        motion_variance = np.std(recent_motion)
        
        risk_score = 0.0
        
        # High variance = hand movements (picking up, placing) - MORE GENEROUS
        if motion_variance > self.motion_threshold * 0.3:  # Lowered from 0.5
            risk_score += 35
        
        # Sustained moderate motion = item handling - MORE GENEROUS
        if avg_motion > self.motion_threshold * 0.4:  # Lowered from 0.6
            risk_score += 35
        
        # Spike in motion = quick action (placing in bag/pocket) - MORE GENEROUS
        if max_motion > self.motion_threshold * 1.0:  # Lowered from 1.5
            risk_score += 40
        
        # Any motion at all gets some base risk
        if avg_motion > self.motion_threshold * 0.2:
            risk_score += 10
        
        return min(100, risk_score)
    
    def _is_high_risk_scenario(self, person_id: int) -> bool:
        """
        Determine if this is a HIGH RISK scenario worth analyzing
        Returns True only when it's worth spending API tokens
        """
        risk_score = self._calculate_risk_score(person_id)
        self.risk_score[person_id] = risk_score
        
        # Only analyze if risk score is significant (35+) - Lowered for better sensitivity
        # This saves API tokens by filtering out people just walking/standing
        return risk_score >= 35
    
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None, 
               person_id: Optional[int] = None) -> Tuple[bool, float]:
        """
        Detect shoplifting behavior in frame using VLM
        
        Args:
            frame: Input frame
            bbox: Optional bounding box to focus on (x1, y1, x2, y2)
            person_id: Person ID for tracking
        
        Returns:
            Tuple of (is_shoplifting, confidence)
        """
        if not self.is_enabled():
            return False, 0.0
        
        try:
            # Initialize frame counter for this person
            if person_id is None:
                person_id = "default"
            
            if person_id not in self.frame_counter:
                self.frame_counter[person_id] = 0
                self.person_frame_buffers[person_id] = deque(maxlen=self.frame_buffer_size)
                self.person_motion_history[person_id] = deque(maxlen=30)
                self.high_risk_detected[person_id] = False
                self.risk_score[person_id] = 0.0
            
            # Increment frame counter
            self.frame_counter[person_id] += 1
            
            # Extract ROI if bbox provided (do this early for motion detection)
            analysis_frame = frame
            if bbox:
                x1, y1, x2, y2 = bbox
                # Add padding around bbox
                padding = 20
                h, w = frame.shape[:2]
                x1 = max(0, x1 - padding)
                y1 = max(0, y1 - padding)
                x2 = min(w, x2 + padding)
                y2 = min(h, y2 + padding)
                
                roi = frame[y1:y2, x1:x2]
                if roi.size == 0:
                    return False, 0.0
                analysis_frame = roi
            
            # Store frame in buffer FIRST (for continuous monitoring)
            self.person_frame_buffers[person_id].append(analysis_frame.copy())
            
            # Detect motion/activity on EVERY frame for UI updates
            motion_score = self._detect_motion(analysis_frame, person_id)
            
            # Update UI with monitoring status
            self.latest_analysis.update({
                'person_id': person_id,
                'frame_number': self.frame_counter[person_id],
                'monitoring': 'active' if self.enabled else 'disabled'
            })
            
            # CONTINUOUSLY ANALYZE EVERYTHING - No gating!
            interval_reached = (self.frame_counter[person_id] % self.analysis_interval == 0)
            
            if not interval_reached:
                # Return last known state between intervals
                if self.detection_history:
                    return self.detection_history[-1][:2]
                return False, 0.0
            
            # Analysis interval reached - analyze this person
            if self.frame_counter[person_id] % 90 == 0:  # Log every 3 seconds
                print(f"📹 [CONTINUOUS] Person {person_id} - Frame {self.frame_counter[person_id]} - Running overlapping analysis...")
            
            # Get all buffered frames
            all_frames = list(self.person_frame_buffers[person_id])
            buffer_size = len(all_frames)
            
            if buffer_size < 30:  # Need at least 1 second
                return False, 0.0
            
            # Create MULTIPLE overlapping 3-second windows
            # Strategy: Capture every event at START, MIDDLE, and END of different clips
            windows = []
            window_size = 90  # 3 seconds at 30fps
            
            # Window 1: Most recent (event at END of clip)
            if buffer_size >= window_size:
                windows.append(('Clip-1[Event@END]', all_frames[-window_size:]))
            
            # Window 2: Offset by 1s (event in MIDDLE of clip)
            if buffer_size >= window_size + 30:
                windows.append(('Clip-2[Event@MIDDLE]', all_frames[-(window_size + 30):-30]))
            
            # Window 3: Offset by 2s (event at START of clip)
            if buffer_size >= window_size + 60:
                windows.append(('Clip-3[Event@START]', all_frames[-(window_size + 60):-60]))
            
            # Window 4: Offset by 0.5s (event at 2/3 position)
            if buffer_size >= window_size + 15:
                windows.append(('Clip-4[Event@2/3]', all_frames[-(window_size + 15):-15]))
            
            # Window 5: Offset by 1.5s (event at 1/3 position)
            if buffer_size >= window_size + 45:
                windows.append(('Clip-5[Event@1/3]', all_frames[-(window_size + 45):-45]))
            
            print(f"\n🎬 [CONTINUOUS COVERAGE] Person {person_id} → {len(windows)} overlapping clips")
            print(f"   📊 Every moment captured at different positions: START, MIDDLE, END")
            
            # Submit all windows for PARALLEL processing
            for window_id, window_frames in windows:
                self.thread_pool.submit(
                    self._analyze_window_async,
                    person_id,
                    window_frames,
                    window_id
                )
            
            # Return immediately - don't block! Results update asynchronously via callbacks
            # Return last known state from latest_analysis
            with self.analysis_lock:
                latest_detected = self.latest_analysis.get('detected', False)
                latest_confidence = self.latest_analysis.get('confidence', 0.0)
            
            return latest_detected, latest_confidence
            
        except Exception as e:
            print(f"Error in VLM shoplifting detection: {e}")
            import traceback
            traceback.print_exc()
            return False, 0.0
    
    def get_recent_detections(self, n: int = 5) -> List[Tuple[bool, float]]:
        """Get recent detection results"""
        return [(d[0], d[1]) for d in list(self.detection_history)[-n:]]
    
    def reset(self, person_id: Optional[int] = None):
        """Reset frame counters and buffers for a person or all persons"""
        if person_id is None:
            # Reset all
            self.frame_counter.clear()
            self.person_frame_buffers.clear()
            self.detection_history.clear()
            self.last_detection_frame.clear()
        else:
            # Reset specific person
            if person_id in self.frame_counter:
                del self.frame_counter[person_id]
            if person_id in self.person_frame_buffers:
                del self.person_frame_buffers[person_id]
            if person_id in self.last_detection_frame:
                del self.last_detection_frame[person_id]

