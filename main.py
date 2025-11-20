"""
Main application for Person Detection and Tracking System
"""
import cv2
import numpy as np
import time
from typing import Dict, Optional
import torch

import config
from detector import PersonDetector
from tracker import PersonTracker
from face_recognition import FaceRecognizer
from database import PersonDatabase
from visualizer import Visualizer


class PersonTrackingSystem:
    """Main system coordinating detection, tracking, and recognition"""
    
    def __init__(self):
        """Initialize the tracking system"""
        print("Initializing Person Tracking System...")
        
        # Initialize database
        print("Loading database...")
        self.database = PersonDatabase()
        
        # Initialize detector
        print("Loading person detector...")
        self.detector = PersonDetector()
        
        # Initialize tracker
        print("Initializing tracker...")
        self.tracker = PersonTracker()
        
        # Initialize face recognizer
        print("Initializing face recognizer...")
        self.face_recognizer = FaceRecognizer(self.database)
        
        # Initialize visualizer
        self.visualizer = Visualizer()
        
        # Track to person ID mapping
        self.track_to_person: Dict[int, str] = {}
        
        # Frame counter for face recognition interval
        self.frame_count = 0
        
        print("System initialized successfully!")
    
    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Process a single frame
        
        Args:
            frame: Input frame (BGR format)
        
        Returns:
            Visualized frame with bounding boxes and IDs
        """
        self.frame_count += 1
        
        # Detect people
        detections = self.detector.detect(frame)
        
        # Update tracker
        tracks = self.tracker.update(detections, frame)
        
        # Process face recognition (every N frames for performance)
        if self.frame_count % config.FACE_RECOGNITION_INTERVAL == 0:
            # Process all tracks for face recognition
            recognition_results = self.face_recognizer.process_frame(
                frame, tracks, self.frame_count
            )
            
            # Update track to person mapping for recognized faces
            for track_id, person_id in recognition_results.items():
                if person_id:
                    self.track_to_person[track_id] = person_id
                    self.tracker.assign_person_id(track_id, person_id)
                    self.database.update_last_seen(person_id)
            
            # For tracks without person IDs, try to assign new IDs
            for track in tracks:
                track_id = track['track_id']
                
                # If track doesn't have a person ID yet
                if track_id not in self.track_to_person:
                    # Try to recognize face (process_frame may have missed it)
                    recognition_result = self.face_recognizer.recognize_face(
                        frame, track['bbox']
                    )
                    
                    if recognition_result:
                        # Found existing person
                        person_id, confidence = recognition_result
                        self.track_to_person[track_id] = person_id
                        self.tracker.assign_person_id(track_id, person_id)
                        self.database.update_last_seen(person_id)
                    else:
                        # New person - create ID and register face
                        # Only register if we can detect a face
                        face_img = self.face_recognizer.detect_and_extract_face(frame, track['bbox'])
                        if face_img is not None:
                            person_id = self.database.get_next_person_id()
                            self.track_to_person[track_id] = person_id
                            self.tracker.assign_person_id(track_id, person_id)
                            
                            # Add person to database
                            self.database.add_person(person_id)
                            
                            # Register face
                            self.face_recognizer.register_new_face(
                                frame, track['bbox'], person_id
                            )
                            print(f"Registered new person: {person_id}")
        
        # Cleanup old tracks
        self.tracker.cleanup_old_tracks()
        
        # Visualize
        vis_frame = self.visualizer.draw_tracks(
            frame, tracks, self.track_to_person
        )
        
        return vis_frame
    
    def run(self):
        """Run the main loop"""
        print(f"Opening camera {config.CAMERA_INDEX}...")
        cap = cv2.VideoCapture(config.CAMERA_INDEX)
        
        if not cap.isOpened():
            print(f"Error: Could not open camera {config.CAMERA_INDEX}")
            return
        
        # Set camera properties
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Get actual frame dimensions
        ret, test_frame = cap.read()
        if not ret:
            print("Error: Could not read test frame from camera")
            cap.release()
            return
        
        frame_height, frame_width = test_frame.shape[:2]
        print(f"Camera resolution: {frame_width}x{frame_height}")
        
        # Create named window with proper properties
        window_name = "Person Tracking System"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, frame_width, frame_height)
        
        print("Starting video feed. Press 'q' to quit.")
        
        fps_start_time = time.time()
        fps_frame_count = 0
        fps = 0
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("Error: Could not read frame")
                    break
                
                # Ensure frame is valid
                if frame is None or frame.size == 0:
                    print("Warning: Empty frame received")
                    continue
                
                # Process frame
                vis_frame = self.process_frame(frame)
                
                # Ensure processed frame is valid
                if vis_frame is None or vis_frame.size == 0:
                    vis_frame = frame.copy()
                
                # Calculate FPS
                fps_frame_count += 1
                if fps_frame_count >= 30:
                    fps = fps_frame_count / (time.time() - fps_start_time)
                    fps_start_time = time.time()
                    fps_frame_count = 0
                
                # Draw FPS
                vis_frame = self.visualizer.draw_fps(vis_frame, fps)
                
                # Draw info panel
                info = {
                    "Tracks": len(self.track_to_person),
                    "Device": self.detector.device,
                    "Frame": self.frame_count
                }
                vis_frame = self.visualizer.draw_info_panel(vis_frame, info)
                
                # Display frame - ensure it's properly sized
                cv2.imshow(window_name, vis_frame)
                
                # Handle keyboard input - use waitKey with proper timing
                key = cv2.waitKey(30) & 0xFF  # 30ms delay for ~30 FPS
                if key == ord('q') or key == 27:  # 'q' or ESC
                    print("Quitting...")
                    break
                elif key == ord('s'):
                    # Save current frame
                    filename = f"frame_{self.frame_count}.jpg"
                    cv2.imwrite(filename, vis_frame)
                    print(f"Saved {filename}")
        
        except KeyboardInterrupt:
            print("\nInterrupted by user")
        
        finally:
            # Cleanup
            cap.release()
            cv2.destroyAllWindows()
            self.database.close()
            print("System shutdown complete")


def main():
    """Main entry point"""
    # Check device availability
    if config.USE_GPU:
        if torch.cuda.is_available():
            print(f"CUDA available. Using GPU: {torch.cuda.get_device_name(0)}")
        else:
            print("CUDA not available. Using CPU.")
    
    # Create and run system
    system = PersonTrackingSystem()
    system.run()


if __name__ == "__main__":
    main()

