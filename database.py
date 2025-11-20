"""
Database module for storing and retrieving person identities and face embeddings
"""
import sqlite3
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, List
import json
from datetime import datetime
import threading
import config


class PersonDatabase:
    """Manages person identities and face embeddings in SQLite database"""
    
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or config.DATABASE_PATH
        self.conn = None
        self.lock = threading.Lock()
        self._initialize_database()
    
    def _get_connection(self):
        """Get thread-safe database connection"""
        # SQLite connections are thread-local, create new one if needed
        if self.conn is None:
            self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        return self.conn
    
    def _initialize_database(self):
        """Initialize database schema"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Create persons table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS persons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id TEXT UNIQUE NOT NULL,
                name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT,
                face_image BLOB
            )
        """)
        
        # Add name column if it doesn't exist (for existing databases)
        try:
            cursor.execute("ALTER TABLE persons ADD COLUMN name TEXT")
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        # Add face_image column if it doesn't exist (for existing databases)
        try:
            cursor.execute("ALTER TABLE persons ADD COLUMN face_image BLOB")
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        # Add is_offender column if it doesn't exist (for shoplifting tracking)
        try:
            cursor.execute("ALTER TABLE persons ADD COLUMN is_offender INTEGER DEFAULT 0")
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        # Create face_embeddings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS face_embeddings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id TEXT NOT NULL,
                embedding BLOB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (person_id) REFERENCES persons(person_id)
            )
        """)
        
        conn.commit()
    
    def _embedding_to_blob(self, embedding: np.ndarray) -> bytes:
        """Convert numpy array to binary blob"""
        return embedding.tobytes()
    
    def _blob_to_embedding(self, blob: bytes) -> np.ndarray:
        """Convert binary blob to numpy array"""
        return np.frombuffer(blob, dtype=np.float32)
    
    def add_person(self, person_id: str, name: Optional[str] = None, metadata: Optional[dict] = None) -> bool:
        """Add a new person to the database"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                metadata_json = json.dumps(metadata) if metadata else None
                cursor.execute("""
                    INSERT INTO persons (person_id, name, metadata)
                    VALUES (?, ?, ?)
                """, (person_id, name, metadata_json))
                conn.commit()
                return True
            except sqlite3.IntegrityError:
                # Person already exists
                return False
    
    def update_person_name(self, person_id: str, name: str) -> bool:
        """Update a person's name"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE persons
                    SET name = ?
                    WHERE person_id = ?
                """, (name, person_id))
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error updating person name: {e}")
                return False
    
    def get_person_name(self, person_id: str) -> Optional[str]:
        """Get a person's name"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT name FROM persons WHERE person_id = ?
                """, (person_id,))
                result = cursor.fetchone()
                return result[0] if result and result[0] else None
            except Exception as e:
                print(f"Error getting person name: {e}")
                return None
    
    def mark_as_offender(self, person_id: str, is_offender: bool = True) -> bool:
        """Mark a person as an offender"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE persons
                    SET is_offender = ?
                    WHERE person_id = ?
                """, (1 if is_offender else 0, person_id))
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error marking person as offender: {e}")
                return False
    
    def is_offender(self, person_id: str) -> bool:
        """Check if a person is marked as an offender"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT is_offender
                    FROM persons
                    WHERE person_id = ?
                """, (person_id,))
                result = cursor.fetchone()
                return result is not None and result[0] == 1
            except Exception as e:
                print(f"Error checking offender status: {e}")
                return False
    
    def add_face_embedding(self, person_id: str, embedding: np.ndarray) -> bool:
        """Add a face embedding for a person"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                embedding_blob = self._embedding_to_blob(embedding)
                cursor.execute("""
                    INSERT INTO face_embeddings (person_id, embedding)
                    VALUES (?, ?)
                """, (person_id, embedding_blob))
                conn.commit()
                return True
            except Exception as e:
                print(f"Error adding face embedding: {e}")
                return False
    
    def get_person_embeddings(self, person_id: str) -> List[np.ndarray]:
        """Get all face embeddings for a person"""
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT embedding FROM face_embeddings
                WHERE person_id = ?
            """, (person_id,))
            
            embeddings = []
            for row in cursor.fetchall():
                embeddings.append(self._blob_to_embedding(row[0]))
            
            return embeddings
    
    def find_person_by_face(self, embedding: np.ndarray, threshold: float = None) -> Optional[Tuple[str, float]]:
        """
        Find a person by face embedding using cosine similarity
        Returns (person_id, similarity_score) or None if no match found
        """
        threshold = threshold or config.SIMILARITY_THRESHOLD
        
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT person_id, embedding FROM face_embeddings
            """)
            
            best_match = None
            best_similarity = 0.0
            
            for person_id, embedding_blob in cursor.fetchall():
                db_embedding = self._blob_to_embedding(embedding_blob)
                
                # Calculate cosine similarity
                similarity = self._cosine_similarity(embedding, db_embedding)
                
                if similarity > best_similarity and similarity >= threshold:
                    best_similarity = similarity
                    best_match = person_id
            
            if best_match:
                return (best_match, best_similarity)
            return None
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        # Normalize vectors
        vec1_norm = vec1 / (np.linalg.norm(vec1) + 1e-8)
        vec2_norm = vec2 / (np.linalg.norm(vec2) + 1e-8)
        
        # Calculate cosine similarity
        similarity = np.dot(vec1_norm, vec2_norm)
        return float(similarity)
    
    def update_last_seen(self, person_id: str):
        """Update the last seen timestamp for a person"""
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE persons
                SET last_seen = CURRENT_TIMESTAMP
                WHERE person_id = ?
            """, (person_id,))
            conn.commit()
    
    def get_next_person_id(self) -> str:
        """Generate next available person ID"""
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT MAX(CAST(person_id AS INTEGER)) FROM persons WHERE person_id GLOB '[0-9]*'")
            result = cursor.fetchone()[0]
            
            if result is None:
                return "1"
            return str(int(result) + 1)
    
    def get_all_persons(self) -> List[dict]:
        """Get all persons from database"""
        with self.lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT person_id, name, created_at, last_seen, metadata, face_image
                FROM persons
                ORDER BY person_id
            """)
            
            persons = []
            for row in cursor.fetchall():
                persons.append({
                    'person_id': row[0],
                    'name': row[1],
                    'created_at': row[2],
                    'last_seen': row[3],
                    'metadata': json.loads(row[4]) if row[4] else None,
                    'face_image': row[5]  # BLOB data
                })
            
            return persons
    
    def save_face_image(self, person_id: str, face_image: np.ndarray) -> bool:
        """Save a face image for a person"""
        with self.lock:
            try:
                import cv2
                # Encode image as JPEG
                _, buffer = cv2.imencode('.jpg', face_image)
                image_blob = buffer.tobytes()
                
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE persons
                    SET face_image = ?
                    WHERE person_id = ?
                """, (image_blob, person_id))
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error saving face image: {e}")
                return False
    
    def get_face_image(self, person_id: str) -> Optional[bytes]:
        """Get face image for a person"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT face_image FROM persons WHERE person_id = ?
                """, (person_id,))
                result = cursor.fetchone()
                return result[0] if result and result[0] else None
            except Exception as e:
                print(f"Error getting face image: {e}")
                return None
    
    def delete_person(self, person_id: str) -> bool:
        """Delete a person and all their data from the database"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                
                # Delete face embeddings first (foreign key constraint)
                cursor.execute("""
                    DELETE FROM face_embeddings WHERE person_id = ?
                """, (person_id,))
                
                # Delete person
                cursor.execute("""
                    DELETE FROM persons WHERE person_id = ?
                """, (person_id,))
                
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error deleting person: {e}")
                import traceback
                traceback.print_exc()
                return False
    
    def close(self):
        """Close database connection"""
        with self.lock:
            if self.conn:
                self.conn.close()
                self.conn = None

