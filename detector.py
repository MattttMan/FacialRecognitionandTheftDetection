"""
Person detection module using YOLOv8
"""
import torch
from ultralytics import YOLO
from typing import List, Tuple
import numpy as np
import config


class PersonDetector:
    """YOLOv8-based person detector"""
    
    def __init__(self, model_path: str = "yolov8n.pt", device: str = None):
        """
        Initialize YOLOv8 detector
        
        Args:
            model_path: Path to YOLOv8 model (or model name like 'yolov8n.pt')
            device: Device to use ('cuda' or 'cpu'). If None, uses config.DEVICE
        """
        self.device = device or config.DEVICE
        
        # Check if CUDA is available
        if self.device == "cuda" and not torch.cuda.is_available():
            print("CUDA not available, falling back to CPU")
            self.device = "cpu"
        
        # Load YOLOv8 model - use model name to force fresh download if corrupted
        try:
            # If local file exists but is corrupted, use model name to re-download
            import os
            if os.path.exists(model_path):
                try:
                    # Try to load existing file
                    self.model = YOLO(model_path)
                except Exception:
                    # File is corrupted, delete and re-download
                    print(f"Model file {model_path} appears corrupted, re-downloading...")
                    os.remove(model_path)
                    self.model = YOLO(model_path)  # Will download fresh
            else:
                # File doesn't exist, download it
                self.model = YOLO(model_path)
            
            self.model.to(self.device)
            print(f"Person detector initialized on {self.device}")
        except Exception as e:
            print(f"Error loading YOLOv8 model: {e}")
            raise
    
    def detect(self, frame: np.ndarray) -> List[Tuple[int, int, int, int, float]]:
        """
        Detect people in a frame
        
        Args:
            frame: Input frame (BGR format)
        
        Returns:
            List of detections as (x1, y1, x2, y2, confidence) tuples
        """
        # Run inference
        results = self.model(
            frame,
            conf=config.DETECTION_CONFIDENCE_THRESHOLD,
            iou=config.DETECTION_IOU_THRESHOLD,
            classes=[config.PERSON_CLASS_ID],  # Only detect persons
            device=self.device,
            verbose=False
        )
        
        detections = []
        if results and len(results) > 0:
            boxes = results[0].boxes
            
            for box in boxes:
                # Get bounding box coordinates
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = float(box.conf[0].cpu().numpy())
                
                detections.append((
                    int(x1), int(y1), int(x2), int(y2), confidence
                ))
        
        return detections
    
    def detect_batch(self, frames: List[np.ndarray]) -> List[List[Tuple[int, int, int, int, float]]]:
        """
        Detect people in multiple frames (batch processing)
        
        Args:
            frames: List of input frames
        
        Returns:
            List of detection lists, one per frame
        """
        results = self.model(
            frames,
            conf=config.DETECTION_CONFIDENCE_THRESHOLD,
            iou=config.DETECTION_IOU_THRESHOLD,
            classes=[config.PERSON_CLASS_ID],
            device=self.device,
            verbose=False
        )
        
        all_detections = []
        for result in results:
            detections = []
            if result.boxes:
                for box in result.boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = float(box.conf[0].cpu().numpy())
                    detections.append((
                        int(x1), int(y1), int(x2), int(y2), confidence
                    ))
            all_detections.append(detections)
        
        return all_detections

