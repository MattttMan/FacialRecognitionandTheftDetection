"""
Visualization module for drawing bounding boxes and IDs
"""
import cv2
import numpy as np
from typing import List, Dict, Tuple
import config


class Visualizer:
    """Visualization utilities for person tracking"""
    
    def __init__(self):
        """Initialize visualizer"""
        self.box_color = config.BOX_COLOR
        self.text_color = config.TEXT_COLOR
        self.text_thickness = config.TEXT_THICKNESS
        self.box_thickness = config.BOX_THICKNESS
        self.show_confidence = config.SHOW_CONFIDENCE
    
    def draw_tracks(self, frame: np.ndarray, tracks: List[Dict], track_to_person: Dict[int, str] = None, track_to_name: Dict[int, str] = None, track_to_offender: Dict[int, bool] = None) -> np.ndarray:
        """
        Draw bounding boxes and IDs on frame
        
        Args:
            frame: Input frame
            tracks: List of tracked objects with 'track_id', 'bbox', 'confidence'
            track_to_person: Dictionary mapping track_id to person_id
            track_to_name: Dictionary mapping track_id to person name
            track_to_offender: Dictionary mapping track_id to whether person is an offender
        
        Returns:
            Frame with drawn bounding boxes and labels
        """
        if track_to_person is None:
            track_to_person = {}
        if track_to_name is None:
            track_to_name = {}
        if track_to_offender is None:
            track_to_offender = {}
        
        vis_frame = frame.copy()
        
        for track in tracks:
            track_id = track['track_id']
            bbox = track['bbox']
            confidence = track.get('confidence', 1.0)
            
            x1, y1, x2, y2 = bbox
            
            # Get person ID if available
            person_id = track_to_person.get(track_id)
            
            # Determine box color based on offender status
            is_offender = track_to_offender.get(track_id, False)
            if is_offender:
                # Red color for offenders (BGR format)
                box_color = (0, 0, 255)  # Red
                text_color = (255, 255, 255)  # White text
                box_thickness = 3  # Thicker line for offenders
            else:
                # Default green color for regular persons
                box_color = self.box_color
                text_color = self.text_color
                box_thickness = self.box_thickness
            
            # Draw bounding box
            cv2.rectangle(
                vis_frame,
                (x1, y1),
                (x2, y2),
                box_color,
                box_thickness
            )
            
            # Prepare label - show name if available, then person ID, otherwise track ID
            if track_id in track_to_name and track_to_name[track_id]:
                label = track_to_name[track_id]
            elif person_id and not str(person_id).startswith("Track-"):
                label = f"ID: {person_id}"
            else:
                label = f"Track: {track_id}"
            
            # Add "OFFENDER" indicator if person is an offender
            if is_offender:
                label = "OFFENDER: " + label
            
            if self.show_confidence:
                label += f" ({confidence:.2f})"
            
            # Calculate text size
            (text_width, text_height), baseline = cv2.getTextSize(
                label,
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                self.text_thickness
            )
            
            # Draw text background (use box color for consistency)
            cv2.rectangle(
                vis_frame,
                (x1, y1 - text_height - baseline - 5),
                (x1 + text_width, y1),
                box_color,
                -1
            )
            
            # Draw text
            cv2.putText(
                vis_frame,
                label,
                (x1, y1 - baseline - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                text_color,
                self.text_thickness,
                cv2.LINE_AA
            )
        
        return vis_frame
    
    def draw_info_panel(self, frame: np.ndarray, info: Dict) -> np.ndarray:
        """
        Draw information panel on frame
        
        Args:
            frame: Input frame
            info: Dictionary with information to display (fps, num_tracks, etc.)
        
        Returns:
            Frame with info panel
        """
        if frame is None or frame.size == 0:
            return frame
        
        vis_frame = frame.copy()
        h, w = vis_frame.shape[:2]
        
        # Calculate panel size based on number of info items
        num_items = len(info)
        panel_height = 30 + (num_items * 20)
        panel_width = 250
        
        # Create semi-transparent overlay
        overlay = vis_frame.copy()
        cv2.rectangle(overlay, (10, 10), (panel_width, panel_height), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, vis_frame, 0.3, 0, vis_frame)
        
        # Draw text
        y_offset = 30
        line_height = 20
        
        for key, value in info.items():
            text = f"{key}: {value}"
            cv2.putText(
                vis_frame,
                text,
                (15, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
                cv2.LINE_AA
            )
            y_offset += line_height
        
        return vis_frame
    
    def draw_fps(self, frame: np.ndarray, fps: float) -> np.ndarray:
        """
        Draw FPS on frame
        
        Args:
            frame: Input frame
            fps: Frames per second
        
        Returns:
            Frame with FPS displayed
        """
        if frame is None or frame.size == 0:
            return frame
        
        vis_frame = frame.copy()
        fps_text = f"FPS: {fps:.1f}"
        
        # Draw FPS in top right corner to avoid overlap with info panel
        h, w = vis_frame.shape[:2]
        (text_width, text_height), baseline = cv2.getTextSize(
            fps_text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2
        )
        
        # Position in top right
        x_pos = w - text_width - 20
        y_pos = 35
        
        # Draw background for better visibility
        cv2.rectangle(
            vis_frame,
            (x_pos - 5, y_pos - text_height - 5),
            (w - 5, y_pos + 5),
            (0, 0, 0),
            -1
        )
        
        cv2.putText(
            vis_frame,
            fps_text,
            (x_pos, y_pos),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
            cv2.LINE_AA
        )
        
        return vis_frame

