"""
Unified Shoplifting Detection Module
Supports both VLM API and local model detection
"""
import numpy as np
from typing import Tuple, Optional, List
import config


class UnifiedShopliftingDetector:
    """Unified interface for shoplifting detection with multiple backends"""
    
    def __init__(self, enabled: bool = False):
        """
        Initialize unified shoplifting detector
        
        Args:
            enabled: Whether detection is enabled
        """
        self.enabled = enabled
        self.detection_method = config.SHOPLIFTING_DETECTION_METHOD
        self.detector = None
        
        # Initialize the appropriate detector
        self._initialize_detector()
    
    def _initialize_detector(self):
        """Initialize the appropriate detector based on configuration"""
        try:
            if self.detection_method == "vlm_api":
                from vlm_shoplifting_detector import VLMShopliftingDetector
                self.detector = VLMShopliftingDetector(enabled=self.enabled)
                print("✓ Using VLM API for shoplifting detection")
            elif self.detection_method == "local_model":
                from shoplifting_detector import ShopliftingDetector
                self.detector = ShopliftingDetector(enabled=self.enabled)
                print("✓ Using local model for shoplifting detection")
            else:
                print(f"⚠ Unknown detection method: {self.detection_method}")
                print("  Falling back to VLM API")
                from vlm_shoplifting_detector import VLMShopliftingDetector
                self.detector = VLMShopliftingDetector(enabled=self.enabled)
                self.detection_method = "vlm_api"
        except Exception as e:
            print(f"⚠ Error initializing {self.detection_method} detector: {e}")
            print("  Attempting to fall back to alternative method...")
            
            # Try to fall back
            try:
                if self.detection_method == "vlm_api":
                    from shoplifting_detector import ShopliftingDetector
                    self.detector = ShopliftingDetector(enabled=self.enabled)
                    self.detection_method = "local_model"
                    print("✓ Fallback to local model successful")
                else:
                    from vlm_shoplifting_detector import VLMShopliftingDetector
                    self.detector = VLMShopliftingDetector(enabled=self.enabled)
                    self.detection_method = "vlm_api"
                    print("✓ Fallback to VLM API successful")
            except Exception as e2:
                print(f"✗ Fallback failed: {e2}")
                self.detector = None
    
    def switch_method(self, method: str) -> bool:
        """
        Switch detection method
        
        Args:
            method: "vlm_api" or "local_model"
        
        Returns:
            True if switch successful, False otherwise
        """
        if method not in ["vlm_api", "local_model"]:
            print(f"⚠ Invalid detection method: {method}")
            return False
        
        if method == self.detection_method:
            print(f"Already using {method}")
            return True
        
        print(f"Switching from {self.detection_method} to {method}...")
        
        # Store current state
        was_enabled = self.enabled
        
        # Update config
        config.SHOPLIFTING_DETECTION_METHOD = method
        self.detection_method = method
        
        # Reinitialize detector
        self._initialize_detector()
        
        # Restore enabled state
        if self.detector:
            self.detector.set_enabled(was_enabled)
            return True
        
        return False
    
    def get_method(self) -> str:
        """Get current detection method"""
        return self.detection_method
    
    def set_enabled(self, enabled: bool):
        """Enable or disable shoplifting detection"""
        self.enabled = enabled
        if self.detector:
            self.detector.set_enabled(enabled)
    
    def is_enabled(self) -> bool:
        """Check if detection is enabled"""
        if self.detector:
            return self.detector.is_enabled()
        return False
    
    def detect(self, frame: np.ndarray, bbox: Optional[Tuple[int, int, int, int]] = None,
               person_id: Optional[int] = None) -> Tuple[bool, float]:
        """
        Detect shoplifting behavior in frame
        
        Args:
            frame: Input frame
            bbox: Optional bounding box to focus on (x1, y1, x2, y2)
            person_id: Person ID for tracking
        
        Returns:
            Tuple of (is_shoplifting, confidence)
        """
        if not self.detector:
            return False, 0.0
        
        return self.detector.detect(frame, bbox, person_id)
    
    def get_recent_detections(self, n: int = 5) -> List[Tuple[bool, float]]:
        """Get recent detection results"""
        if self.detector:
            return self.detector.get_recent_detections(n)
        return []
    
    def reset(self, person_id: Optional[int] = None):
        """Reset detection state"""
        if self.detector:
            self.detector.reset(person_id)
    
    def get_status(self) -> dict:
        """Get detector status information"""
        status = {
            'enabled': self.enabled,
            'method': self.detection_method,
            'detector_loaded': self.detector is not None
        }
        
        # Add method-specific info
        if self.detection_method == "local_model" and self.detector:
            status['model_loaded'] = getattr(self.detector, 'model_loaded', False)
        elif self.detection_method == "vlm_api" and self.detector:
            status['api_configured'] = bool(getattr(self.detector, 'api_key', None))
        
        return status

