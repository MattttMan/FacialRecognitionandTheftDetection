"""
Facial recognition module using Deepface
"""
import numpy as np
from typing import Optional, Tuple, List, Dict
import cv2
from deepface import DeepFace
import config
from database import PersonDatabase


class FaceRecognizer:
    """Face recognition using Deepface"""
    
    def __init__(self, database: PersonDatabase, device: str = None):
        """
        Initialize face recognizer
        
        Args:
            database: PersonDatabase instance
            device: Device to use ('cuda' or 'cpu')
        """
        self.database = database
        self.device = device or config.DEVICE
        
        # Deepface configuration
        self.backend = config.FACE_DETECTION_BACKEND
        self.model_name = config.FACE_MODEL
        
        print(f"Face recognizer initialized with model: {self.model_name}, backend: {self.backend}")
    
    def detect_and_extract_face(self, frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> Optional[np.ndarray]:
        """
        Detect and extract face from a bounding box region
        
        Args:
            frame: Input frame (BGR format)
            bbox: Bounding box (x1, y1, x2, y2)
        
        Returns:
            Face image region or None if no face detected
        """
        x1, y1, x2, y2 = bbox
        
        # Extract region of interest with some padding
        padding = 30  # Increased padding for better face detection
        h, w = frame.shape[:2]
        roi_x1 = max(0, x1 - padding)
        roi_y1 = max(0, y1 - padding)
        roi_x2 = min(w, x2 + padding)
        roi_y2 = min(h, y2 + padding)
        
        roi = frame[roi_y1:roi_y2, roi_x1:roi_x2]
        
        if roi.size == 0:
            return None
        
        # Ensure ROI is large enough
        if roi.shape[0] < 50 or roi.shape[1] < 50:
            return None
        
        try:
            # Use Deepface to detect face in ROI
            # Deepface expects RGB format
            roi_rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
            
            # Try to detect face with multiple backends if first fails
            backends_to_try = [self.backend, "opencv", "ssd"]
            face_img = None
            
            for backend_name in backends_to_try:
                try:
                    face_objs = DeepFace.extract_faces(
                        roi_rgb,
                        detector_backend=backend_name,
                        enforce_detection=False,
                        align=True
                    )
                    
                    if face_objs and len(face_objs) > 0:
                        face_obj = face_objs[0]
                        # Handle both dict and numpy array returns
                        if isinstance(face_obj, dict):
                            # If it's a dict, extract the 'face' key
                            face_img = face_obj.get('face', face_obj)
                        else:
                            face_img = face_obj
                        # Ensure it's a numpy array
                        if isinstance(face_img, np.ndarray):
                            break
                        else:
                            face_img = None
                except Exception:
                    continue
            
            return face_img
        except Exception as e:
            # No face detected or error
            return None
    
    def extract_embedding(self, face_img: np.ndarray) -> Optional[np.ndarray]:
        """
        Extract face embedding from face image
        
        Args:
            face_img: Face image (RGB format) - can be numpy array or dict
        
        Returns:
            Face embedding vector or None
        """
        try:
            # Handle dict input (some DeepFace versions return dicts)
            if isinstance(face_img, dict):
                # Try to extract the face image from dict
                original_dict = face_img
                face_img = face_img.get('face', face_img.get('image', None))
                if face_img is None:
                    print(f"  → Could not extract face image from dict. Keys: {list(original_dict.keys()) if hasattr(original_dict, 'keys') else 'no keys'}")
                    return None
            
            # Ensure face_img is a numpy array
            if not isinstance(face_img, np.ndarray):
                print(f"  → face_img is not a numpy array: {type(face_img)}")
                return None
            
            # If it's already an array, ensure it's RGB and uint8
            if len(face_img.shape) == 3:
                # Normalize if needed (DeepFace expects 0-255 range)
                if face_img.dtype != np.uint8:
                    if face_img.max() <= 1.0:
                        face_img = (face_img * 255).astype(np.uint8)
                    else:
                        face_img = face_img.astype(np.uint8)
            
            # Extract embedding using Deepface
            embedding_obj = DeepFace.represent(
                face_img,
                model_name=self.model_name,
                enforce_detection=False,
                detector_backend=self.backend
            )
            
            if embedding_obj and len(embedding_obj) > 0:
                embedding = embedding_obj[0]['embedding']
                embedding_array = np.array(embedding, dtype=np.float32)
                print(f"  → Extracted embedding: shape={embedding_array.shape}, dtype={embedding_array.dtype}")
                return embedding_array
            
            print(f"  → No embedding returned from DeepFace")
            return None
        except Exception as e:
            print(f"Error extracting embedding: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def recognize_face(self, frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> Optional[Tuple[str, float]]:
        """
        Recognize a face in a bounding box
        
        Args:
            frame: Input frame
            bbox: Bounding box (x1, y1, x2, y2)
        
        Returns:
            (person_id, confidence) tuple or None if not recognized
        """
        # Extract face
        face_img = self.detect_and_extract_face(frame, bbox)
        if face_img is None:
            return None
        
        # Extract embedding
        embedding = self.extract_embedding(face_img)
        if embedding is None:
            return None
        
        # Search database
        result = self.database.find_person_by_face(
            embedding,
            threshold=config.FACE_RECOGNITION_CONFIDENCE_THRESHOLD
        )
        
        return result
    
    def register_new_face(self, frame: np.ndarray, bbox: Tuple[int, int, int, int], person_id: str) -> bool:
        """
        Register a new face in the database
        
        Args:
            frame: Input frame
            bbox: Bounding box (x1, y1, x2, y2)
            person_id: Person ID to assign
        
        Returns:
            True if successful, False otherwise
        """
        try:
            print(f"  → Attempting to register face for person {person_id} in bbox {bbox}")
            
            # Extract face
            face_img = self.detect_and_extract_face(frame, bbox)
            if face_img is None:
                print(f"  → No face detected in bbox {bbox} - trying direct DeepFace detection")
                # Try direct DeepFace detection on the full ROI
                x1, y1, x2, y2 = bbox
                padding = 50
                h, w = frame.shape[:2]
                roi_x1 = max(0, x1 - padding)
                roi_y1 = max(0, y1 - padding)
                roi_x2 = min(w, x2 + padding)
                roi_y2 = min(h, y2 + padding)
                roi = frame[roi_y1:roi_y2, roi_x1:roi_x2]
                
                if roi.size > 0 and roi.shape[0] >= 50 and roi.shape[1] >= 50:
                    roi_rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
                    try:
                        # Try to extract face directly
                        face_objs = DeepFace.extract_faces(
                            roi_rgb,
                            detector_backend=self.backend,
                            enforce_detection=False,
                            align=True
                        )
                        if face_objs and len(face_objs) > 0:
                            face_obj = face_objs[0]
                            # Handle both dict and numpy array returns
                            if isinstance(face_obj, dict):
                                # If it's a dict, extract the 'face' key
                                face_img = face_obj.get('face', face_obj)
                            else:
                                face_img = face_obj
                            # Ensure it's a numpy array
                            if isinstance(face_img, np.ndarray):
                                print(f"  → Face detected using direct DeepFace method")
                            else:
                                face_img = None
                                print(f"  → Face object is not a numpy array: {type(face_img)}")
                    except Exception as e:
                        print(f"  → Direct DeepFace detection failed: {e}")
                
                if face_img is None:
                    print(f"  → Still no face detected after retry")
                    return False
            
            # Check if face_img is valid before accessing shape
            if face_img is not None and isinstance(face_img, np.ndarray):
                print(f"  → Face image extracted: shape={face_img.shape}")
            else:
                print(f"  → Face image is None or invalid type: {type(face_img)}")
                return False
            
            # Extract embedding
            embedding = self.extract_embedding(face_img)
            if embedding is None:
                print(f"  → Failed to extract embedding for person {person_id}")
                return False
            
            print(f"  → Embedding extracted successfully: shape={embedding.shape}")
            
            # Add to database
            success = self.database.add_face_embedding(person_id, embedding)
            if success:
                print(f"  → ✓ Face embedding saved for person {person_id} (dim: {len(embedding)})")
                
                # Save face image to database (convert RGB to BGR for OpenCV if needed)
                if face_img is not None:
                    # Ensure it's in BGR format for saving
                    if len(face_img.shape) == 3:
                        # If RGB, convert to BGR
                        if face_img.dtype == np.uint8:
                            face_img_bgr = cv2.cvtColor(face_img, cv2.COLOR_RGB2BGR) if face_img.shape[2] == 3 else face_img
                        else:
                            # Normalize first
                            if face_img.max() <= 1.0:
                                face_img = (face_img * 255).astype(np.uint8)
                            face_img_bgr = cv2.cvtColor(face_img, cv2.COLOR_RGB2BGR) if face_img.shape[2] == 3 else face_img
                        self.database.save_face_image(person_id, face_img_bgr)
                        print(f"  → ✓ Face image saved for person {person_id}")
            else:
                print(f"  → ✗ Failed to save embedding to database for person {person_id}")
            return success
        except Exception as e:
            print(f"Error in register_new_face: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def process_frame(self, frame: np.ndarray, tracks: List[Dict], frame_number: int) -> Dict[int, Optional[str]]:
        """
        Process a frame and recognize faces for all tracks
        
        Args:
            frame: Input frame
            tracks: List of tracked objects
            frame_number: Current frame number
        
        Returns:
            Dictionary mapping track_id to person_id (or None)
        """
        results = {}
        
        # Only process face recognition every N frames for performance
        if frame_number % config.FACE_RECOGNITION_INTERVAL != 0:
            # Return existing person IDs for tracks
            for track in tracks:
                track_id = track['track_id']
                # Check if we already have a person ID for this track
                # This would come from the tracker's track_to_person mapping
                results[track_id] = None
            return results
        
        # Process each track
        for track in tracks:
            track_id = track['track_id']
            bbox = track['bbox']
            
            # Try to recognize face
            recognition_result = self.recognize_face(frame, bbox)
            
            if recognition_result:
                person_id, confidence = recognition_result
                results[track_id] = person_id
                # Update last seen
                self.database.update_last_seen(person_id)
            else:
                results[track_id] = None
        
        return results

