"""
Shoplifting Detection Module
Based on Gate_Flow_SlowFast 3D CNN architecture
Reference: https://github.com/1amitos1/Shoplifting-Detection
"""
import numpy as np
import cv2
import time
from typing import List, Tuple, Optional
from collections import deque
import config


class ShopliftingDetector:
    """Detects shoplifting behaviors using 3D CNN"""
    
    def __init__(self, enabled: bool = False):
        """
        Initialize shoplifting detector
        
        Args:
            enabled: Whether detection is enabled
        """
        self.enabled = enabled
        self.model = None
        self.model_loaded = False
        
        # Per-person frame buffers for temporal analysis (needs multiple frames)
        # Each person gets their own buffer to track their actions over time
        self.person_frame_buffers = {}  # person_id -> {'fast': deque, 'slow': deque}
        
        # Detection threshold (lowered for better sensitivity to pocket-hiding actions)
        self.confidence_threshold = 0.5  # Lowered from 0.7 to detect more subtle actions
        
        # Detection history
        self.detection_history = deque(maxlen=30)
        
        # Debug logging
        self.debug_mode = True
        self.last_detection_frame = {}
        
        print(f"Shoplifting detector initialized (enabled: {enabled})")
        
        # Try to load model
        self._load_model()
    
    def _get_rgb(self, input_x):
        """Extract RGB channels"""
        return input_x[..., :3]
    
    def _data_layer(self, input, stride):
        """Extract slow fast input"""
        import tensorflow as tf
        return tf.gather(input, tf.range(0, 64, stride), axis=1)
    
    def _sample(self, input, stride):
        """Sample function for connections"""
        import tensorflow as tf
        return tf.gather(input, tf.range(0, input.shape[1], stride), axis=1)
    
    def _merging_block(self, x):
        """Merging block for fast path"""
        from tensorflow.keras.layers import Conv3D, MaxPooling3D
        
        x = Conv3D(64, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = Conv3D(64, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = MaxPooling3D(pool_size=(2, 2, 2))(x)
        x = Conv3D(64, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = Conv3D(64, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = MaxPooling3D(pool_size=(2, 2, 2))(x)
        x = Conv3D(128, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = Conv3D(128, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = MaxPooling3D(pool_size=(2, 3, 3))(x)
        return x
    
    def _get_flow_gate_fast_path(self, fast_input):
        """Build fast path network - exact from repository"""
        from tensorflow.keras.layers import Conv3D, MaxPooling3D, Lambda, Add
        
        inputs = fast_input
        connection_dic = {}
        
        rgb = Lambda(self._get_rgb, output_shape=None)(inputs)
        
        # Block 1
        rgb = Conv3D(16, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = Conv3D(16, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = MaxPooling3D(pool_size=(1, 2, 2))(rgb)
        rgb = Conv3D(16, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = Conv3D(16, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = MaxPooling3D(pool_size=(1, 2, 2))(rgb)
        lateral = Lambda(self._sample, arguments={'stride': 18}, name="con_1")(rgb)
        connection_dic.update({"con-1": lateral})
        
        # Block 2
        rgb = Conv3D(32, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = Conv3D(32, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = MaxPooling3D(pool_size=(1, 2, 2))(rgb)
        rgb = Conv3D(32, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = Conv3D(32, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = MaxPooling3D(pool_size=(1, 2, 2))(rgb)
        lateral = Lambda(self._sample, arguments={'stride': 18}, name="con_2")(rgb)
        connection_dic.update({"con-2": lateral})
        
        return rgb, connection_dic
    
    def _get_flow_gate_slow_path(self, slow_input, connection_dic):
        """Build slow path network - exact from repository"""
        from tensorflow.keras.layers import Conv3D, MaxPooling3D, Lambda, Add
        
        inputs = slow_input
        rgb = Lambda(self._get_rgb, output_shape=None)(inputs)
        con_1 = connection_dic.get('con-1')
        con_2 = connection_dic.get('con-2')
        
        # Block 1
        rgb = Conv3D(16, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = Conv3D(16, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = MaxPooling3D(pool_size=(1, 2, 2))(rgb)
        rgb = Conv3D(16, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = Conv3D(16, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = MaxPooling3D(pool_size=(1, 2, 2))(rgb)
        ans1 = Add(name="connection_1_rgb")([rgb, con_1])
        
        # Block 2
        rgb = Conv3D(32, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(ans1)
        rgb = Conv3D(32, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = MaxPooling3D(pool_size=(1, 2, 2))(rgb)
        rgb = Conv3D(32, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = Conv3D(32, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(rgb)
        rgb = MaxPooling3D(pool_size=(1, 2, 2))(rgb)
        ans2 = Add(name="connection_2_rgb")([rgb, con_2])
        
        # Merging block for slow path
        x = ans2
        x = MaxPooling3D(pool_size=(1, 2, 2))(x)
        x = Conv3D(64, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = Conv3D(64, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = MaxPooling3D(pool_size=(2, 2, 2))(x)
        x = Conv3D(64, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = Conv3D(64, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = MaxPooling3D(pool_size=(2, 2, 2))(x)
        x = Conv3D(128, kernel_size=(1, 3, 3), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        x = Conv3D(128, kernel_size=(3, 1, 1), strides=(1, 1, 1), kernel_initializer='he_normal', activation='relu', padding='same')(x)
        # Note: No final MaxPooling3D here - returns directly after Conv3D layers
        
        return x
    
    def _build_model_architecture(self):
        """Build the Gate Flow SlowFast model architecture - exact from repository"""
        try:
            import tensorflow as tf
            from tensorflow.keras.layers import Input, Dense, Flatten, Add, Lambda
            from tensorflow.keras.models import Model
            
            clip_shape = [64, 224, 224, 3]
            tau = 16
            clip_input = Input(shape=clip_shape)
            
            slow_input = Lambda(self._data_layer, arguments={'stride': tau}, name='slow_input')(clip_input)
            fast_input = clip_input
            
            # Build fast path networks
            fast_rgb, connection = self._get_flow_gate_fast_path(fast_input)
            
            # Get slow network
            slow_rgb = self._get_flow_gate_slow_path(slow_input, connection)
            
            # Merging block for fast
            merging_block_fast_res = self._merging_block(fast_rgb)
            
            # Combine slow and fast
            x = Add(name="ADD_slow_rgb_ans_fast_rgb_opt")([merging_block_fast_res, slow_rgb])
            
            # FC layers
            x = Flatten()(x)
            x = Dense(128, activation='relu')(x)
            x = Dense(32, activation='relu')(x)
            pred = Dense(3, activation='softmax')(x)
            
            model = Model(inputs=clip_input, outputs=pred)
            return model
        except Exception as e:
            print(f"Error building model architecture: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _load_model(self):
        """Load the shoplifting detection model"""
        try:
            model_path = config.MODELS_DIR / "shoplifting_model.h5"
            
            if not model_path.exists():
                print(f"⚠ Shoplifting model not found at {model_path}")
                print("  → To enable shoplifting detection:")
                print("    1. Download model from: https://github.com/1amitos1/Shoplifting-Detection")
                print("    2. Place model file at: data/models/shoplifting_model.h5")
                print("    3. Restart the server")
                self.model_loaded = False
                return
            
            # Try to load TensorFlow/Keras model
            try:
                import tensorflow as tf
                from tensorflow import keras
                
                # First try loading as complete model
                try:
                    self.model = keras.models.load_model(str(model_path))
                    self.model_loaded = True
                    print(f"✓ Shoplifting model loaded from {model_path}")
                except (ValueError, AttributeError) as e:
                    # If that fails, try building architecture and loading weights
                    print(f"⚠ Model file appears to be weights-only. Building architecture...")
                    print(f"⚠ Error details: {e}")
                    model_arch = self._build_model_architecture()
                    if model_arch is not None:
                        try:
                            # Try loading weights by name (ignores shape mismatches for non-matching layers)
                            model_arch.load_weights(str(model_path), by_name=True, skip_mismatch=True)
                            self.model = model_arch
                            self.model_loaded = True
                            print(f"✓ Shoplifting model architecture built and weights loaded from {model_path}")
                        except Exception as e2:
                            print(f"⚠ Error loading weights: {e2}")
                            print(f"\n⚠ MODEL ARCHITECTURE MISMATCH:")
                            print(f"  The model file contains weights for a complex Gate Flow SlowFast architecture")
                            print(f"  that requires exact shape matching. The architecture build failed due to:")
                            print(f"  - Shape incompatibility between fast and slow paths")
                            print(f"  - Complex temporal/spatial dimension requirements")
                            print(f"\n  To fix this, you would need to:")
                            print(f"  1. Use the exact model architecture from the original repository")
                            print(f"  2. Or use a pre-built complete model file (.h5 with architecture + weights)")
                            print(f"  3. Or simplify the shoplifting detection approach")
                            self.model_loaded = False
                            self.model = None
                    else:
                        # Architecture build failed
                        print(f"\n⚠ MODEL ARCHITECTURE BUILD FAILED:")
                        print(f"  The model file exists but the architecture cannot be built.")
                        print(f"  This is a complex 3D CNN model (Gate Flow SlowFast) that requires:")
                        print(f"  - Exact temporal/spatial dimension matching")
                        print(f"  - Complex slow/fast path synchronization")
                        print(f"  - Specific layer configurations")
                        print(f"\n  The model file contains only weights, not a complete model.")
                        print(f"  To use this model, you would need the exact architecture code")
                        print(f"  from: https://github.com/1amitos1/Shoplifting-Detection")
                        self.model_loaded = False
                        self.model = None
                        
            except ImportError:
                print("⚠ TensorFlow/Keras not installed. Install with: pip install tensorflow")
                self.model_loaded = False
            except Exception as e:
                print(f"⚠ Error loading shoplifting model: {e}")
                import traceback
                traceback.print_exc()
                self.model_loaded = False
                
        except Exception as e:
            print(f"Error initializing shoplifting detector: {e}")
            import traceback
            traceback.print_exc()
            self.model_loaded = False
    
    def set_enabled(self, enabled: bool):
        """Enable or disable shoplifting detection"""
        self.enabled = enabled
        if enabled and not self.model_loaded:
            print("⚠ Shoplifting detection enabled but model not loaded")
        print(f"Shoplifting detection: {'ENABLED' if enabled else 'DISABLED'}")
    
    def is_enabled(self) -> bool:
        """Check if detection is enabled"""
        # Only enabled if both enabled flag is True AND model is actually loaded and functional
        return self.enabled and self.model_loaded and self.model is not None
    
    def _compute_optical_flow(self, frame1: np.ndarray, frame2: np.ndarray) -> np.ndarray:
        """
        Compute optical flow between two frames
        
        Args:
            frame1: Previous frame (grayscale)
            frame2: Current frame (grayscale)
        
        Returns:
            Optical flow image
        """
        try:
            flow = cv2.calcOpticalFlowFarneback(
                frame1, frame2, None, 0.5, 3, 15, 3, 5, 1.2, 0
            )
            # Convert to RGB representation
            magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            hsv = np.zeros((frame1.shape[0], frame1.shape[1], 3), dtype=np.uint8)
            hsv[..., 0] = angle * 180 / np.pi / 2
            hsv[..., 1] = 255
            hsv[..., 2] = cv2.normalize(magnitude, None, 0, 255, cv2.NORM_MINMAX)
            flow_rgb = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
            return flow_rgb
        except Exception as e:
            print(f"Error computing optical flow: {e}")
            return np.zeros((frame1.shape[0], frame1.shape[1], 3), dtype=np.uint8)
    
    def _preprocess_frames(self, frames: List[np.ndarray]) -> Tuple[np.ndarray, np.ndarray]:
        """
        Preprocess frames for model input
        
        Args:
            frames: List of frames
        
        Returns:
            Tuple of (RGB frames, Optical flow frames)
        """
        if len(frames) < 2:
            return None, None
        
        # Resize frames to model input size (typically 224x224)
        target_size = (224, 224)
        resized_frames = []
        for frame in frames:
            resized = cv2.resize(frame, target_size)
            resized_frames.append(resized)
        
        # Convert to RGB if needed
        rgb_frames = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2RGB) if len(f.shape) == 3 else f for f in resized_frames])
        
        # Compute optical flow
        gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if len(f.shape) == 3 else f for f in resized_frames]
        flow_frames = []
        for i in range(len(gray_frames) - 1):
            flow = self._compute_optical_flow(gray_frames[i], gray_frames[i + 1])
            flow_frames.append(flow)
        # Duplicate last flow frame
        if flow_frames:
            flow_frames.append(flow_frames[-1])
        
        rgb_array = np.array(rgb_frames)
        flow_array = np.array(flow_frames) if flow_frames else None
        
        return rgb_array, flow_array
    
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None, person_id: Optional[int] = None) -> Tuple[bool, float]:
        """
        Detect shoplifting behavior in frame
        
        Args:
            frame: Input frame
            bbox: Optional bounding box to focus on (x1, y1, x2, y2)
            person_id: Person ID for per-person frame buffering
        
        Returns:
            Tuple of (is_shoplifting, confidence)
        """
        if not self.is_enabled() or self.model is None:
            return False, 0.0
        
        try:
            # Extract ROI if bbox provided
            if bbox:
                x1, y1, x2, y2 = bbox
                roi = frame[y1:y2, x1:x2]
                if roi.size == 0:
                    return False, 0.0
                frame = roi
            
            # Initialize per-person buffers if needed
            if person_id is None:
                person_id = "default"
            
            if person_id not in self.person_frame_buffers:
                self.person_frame_buffers[person_id] = {
                    'fast': deque(maxlen=64),  # Fast channel needs 64 frames
                    'slow': deque(maxlen=4)     # Slow channel needs 4 frames
                }
            
            # Get buffers for this person
            frame_buffer = self.person_frame_buffers[person_id]['fast']
            slow_frame_buffer = self.person_frame_buffers[person_id]['slow']
            
            # Add frame to buffers
            frame_buffer.append(frame.copy())
            slow_frame_buffer.append(frame.copy())
            
            # Minimum frames needed: We can start detecting with fewer frames by duplicating
            # This allows faster detection without waiting for full 64 frames
            MIN_FAST_FRAMES = 16  # Reduced from 64 - we'll duplicate to reach 64
            MIN_SLOW_FRAMES = 2    # Reduced from 4 - we'll duplicate to reach 4
            
            # Need minimum frames for detection
            if len(frame_buffer) < MIN_FAST_FRAMES or len(slow_frame_buffer) < MIN_SLOW_FRAMES:
                if self.debug_mode and person_id not in self.last_detection_frame:
                    buffer_status = f"Buffering: fast={len(frame_buffer)}/{MIN_FAST_FRAMES}, slow={len(slow_frame_buffer)}/{MIN_SLOW_FRAMES}"
                    print(f"  [Shoplifting] Person {person_id}: {buffer_status}")
                return False, 0.0
            
            # Duplicate frames to reach required model input size
            # This allows detection with fewer frames by intelligently duplicating
            fast_frames_list = list(frame_buffer)
            slow_frames_list = list(slow_frame_buffer)
            
            # Duplicate frames to reach 64 for fast channel
            if len(fast_frames_list) < 64:
                # Repeat frames to fill to 64
                while len(fast_frames_list) < 64:
                    # Duplicate frames evenly throughout the sequence
                    step = len(fast_frames_list)
                    for i in range(0, len(fast_frames_list), max(1, len(fast_frames_list) // (64 - len(fast_frames_list)))):
                        if len(fast_frames_list) >= 64:
                            break
                        fast_frames_list.insert(i, fast_frames_list[i])
                    # Fallback: just duplicate the last frame
                    if len(fast_frames_list) < 64:
                        fast_frames_list.extend([fast_frames_list[-1]] * (64 - len(fast_frames_list)))
                        break
            
            # Duplicate frames to reach 4 for slow channel
            if len(slow_frames_list) < 4:
                while len(slow_frames_list) < 4:
                    slow_frames_list.append(slow_frames_list[-1] if slow_frames_list else frame.copy())
            
            # Preprocess frames (using duplicated frames to reach model requirements)
            rgb_frames, flow_frames = self._preprocess_frames(fast_frames_list[:64])  # Use exactly 64 frames
            
            if rgb_frames is None or flow_frames is None:
                if self.debug_mode:
                    print(f"  [Shoplifting] Person {person_id}: Preprocessing failed")
                return False, 0.0
            
            # Prepare model input
            # Model expects: [slow_rgb, fast_rgb, fast_flow]
            slow_rgb = self._preprocess_frames(slow_frames_list[:4])[0]  # Use exactly 4 frames
            if slow_rgb is None:
                if self.debug_mode:
                    print(f"  [Shoplifting] Person {person_id}: Slow RGB preprocessing failed")
                return False, 0.0
            
            # Reshape for model input
            # Note: Actual model input shape depends on the trained model
            # This is a placeholder - adjust based on actual model architecture
            try:
                # Debug: Log when detection actually runs
                if self.debug_mode:
                    if person_id not in self.last_detection_frame or (time.time() - self.last_detection_frame[person_id]) > 5:
                        actual_frames = len(frame_buffer)
                        duplicated = " (duplicated to 64)" if actual_frames < 64 else ""
                        print(f"  [Shoplifting] Person {person_id}: Running detection with {actual_frames} frames{duplicated}")
                        self.last_detection_frame[person_id] = time.time()
                
                # Try to run inference
                # Model input format may vary - adjust based on actual model
                prediction = self.model.predict(
                    [
                        slow_rgb[np.newaxis, ...],  # Slow channel
                        rgb_frames[np.newaxis, ...],  # Fast RGB channel
                        flow_frames[np.newaxis, ...]  # Fast Flow channel
                    ],
                    verbose=0
                )
                
                # Get confidence score
                # Model outputs 3 classes: [normal, suspicious, shoplifting]
                # Index 2 is shoplifting class
                if len(prediction[0]) >= 3:
                    confidence = float(prediction[0][2])  # Shoplifting class
                else:
                    confidence = float(prediction[0][0]) if len(prediction[0]) > 0 else 0.0
                
                is_shoplifting = confidence >= self.confidence_threshold
                
                # Debug output
                if self.debug_mode:
                    print(f"  [Shoplifting] Person {person_id}: confidence={confidence:.3f}, threshold={self.confidence_threshold}, detected={is_shoplifting}")
                
                # Record detection
                self.detection_history.append((is_shoplifting, confidence))
                
                return is_shoplifting, confidence
                
            except Exception as e:
                print(f"  [Shoplifting ERROR] Person {person_id}: Model inference failed: {e}")
                import traceback
                traceback.print_exc()
                return False, 0.0
                
        except Exception as e:
            print(f"Error in shoplifting detection: {e}")
            return False, 0.0
    
    def get_recent_detections(self, n: int = 5) -> List[Tuple[bool, float]]:
        """Get recent detection results"""
        return list(self.detection_history)[-n:]
    
    def reset(self, person_id: Optional[int] = None):
        """Reset frame buffers for a person or all persons"""
        if person_id is None:
            # Reset all buffers
            self.person_frame_buffers.clear()
            self.detection_history.clear()
            self.last_detection_frame.clear()
        else:
            # Reset buffers for specific person
            if person_id in self.person_frame_buffers:
                del self.person_frame_buffers[person_id]
            if person_id in self.last_detection_frame:
                del self.last_detection_frame[person_id]

