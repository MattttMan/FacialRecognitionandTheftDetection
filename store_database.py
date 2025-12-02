"""
Store Database Module
Manages store information and authorized personnel with QR code access
"""
import sqlite3
import json
from pathlib import Path
from typing import Optional, List, Dict
from datetime import datetime
import threading
import secrets
import config


class StoreDatabase:
    """Manages store information and authorized personnel"""
    
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or Path(config.DATABASE_PATH).parent / "store.db"
        self.conn = None
        self.lock = threading.Lock()
        self._initialize_database()
    
    def _get_connection(self):
        """Get thread-safe database connection"""
        if self.conn is None:
            self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        return self.conn
    
    def _initialize_database(self):
        """Initialize database schema"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Create stores table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                logo_path TEXT,
                address TEXT,
                phone TEXT,
                email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create authorized_persons table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS authorized_persons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                store_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                email TEXT,
                role TEXT,
                access_key TEXT UNIQUE NOT NULL,
                qr_code_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_access TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                FOREIGN KEY (store_id) REFERENCES stores(id) ON DELETE CASCADE
            )
        """)
        
        # Create cameras table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cameras (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                store_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                camera_index INTEGER,
                camera_url TEXT,
                orientation INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                layout_x INTEGER DEFAULT 0,
                layout_y INTEGER DEFAULT 0,
                layout_width INTEGER DEFAULT 1,
                layout_height INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (store_id) REFERENCES stores(id) ON DELETE CASCADE
            )
        """)
        
        conn.commit()
    
    def create_store(self, name: str, logo_path: Optional[str] = None, 
                     address: Optional[str] = None, phone: Optional[str] = None,
                     email: Optional[str] = None) -> int:
        """Create a new store"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO stores (name, logo_path, address, phone, email)
                    VALUES (?, ?, ?, ?, ?)
                """, (name, logo_path, address, phone, email))
                conn.commit()
                return cursor.lastrowid
            except Exception as e:
                print(f"Error creating store: {e}")
                return -1
    
    def get_store(self, store_id: int) -> Optional[Dict]:
        """Get store information"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, name, logo_path, address, phone, email, created_at, updated_at
                    FROM stores
                    WHERE id = ?
                """, (store_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'name': row[1],
                        'logo_path': row[2],
                        'address': row[3],
                        'phone': row[4],
                        'email': row[5],
                        'created_at': row[6],
                        'updated_at': row[7]
                    }
                return None
            except Exception as e:
                print(f"Error getting store: {e}")
                return None
    
    def get_first_store(self) -> Optional[Dict]:
        """Get the first store (for single-store setup)"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, name, logo_path, address, phone, email, created_at, updated_at
                    FROM stores
                    ORDER BY id ASC
                    LIMIT 1
                """)
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'name': row[1],
                        'logo_path': row[2],
                        'address': row[3],
                        'phone': row[4],
                        'email': row[5],
                        'created_at': row[6],
                        'updated_at': row[7]
                    }
                return None
            except Exception as e:
                print(f"Error getting first store: {e}")
                return None
    
    def update_store(self, store_id: int, name: Optional[str] = None,
                    logo_path: Optional[str] = None, address: Optional[str] = None,
                    phone: Optional[str] = None, email: Optional[str] = None) -> bool:
        """Update store information"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                
                updates = []
                params = []
                
                if name is not None:
                    updates.append("name = ?")
                    params.append(name)
                if logo_path is not None:
                    updates.append("logo_path = ?")
                    params.append(logo_path)
                if address is not None:
                    updates.append("address = ?")
                    params.append(address)
                if phone is not None:
                    updates.append("phone = ?")
                    params.append(phone)
                if email is not None:
                    updates.append("email = ?")
                    params.append(email)
                
                if not updates:
                    return False
                
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(store_id)
                
                query = f"UPDATE stores SET {', '.join(updates)} WHERE id = ?"
                cursor.execute(query, params)
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error updating store: {e}")
                return False
    
    def add_authorized_person(self, store_id: int, name: str, email: Optional[str] = None,
                             role: Optional[str] = None) -> Optional[Dict]:
        """Add an authorized person and generate access key"""
        with self.lock:
            try:
                # Generate secure access key
                access_key = secrets.token_urlsafe(32)
                
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO authorized_persons (store_id, name, email, role, access_key)
                    VALUES (?, ?, ?, ?, ?)
                """, (store_id, name, email, role, access_key))
                conn.commit()
                
                person_id = cursor.lastrowid
                return {
                    'id': person_id,
                    'store_id': store_id,
                    'name': name,
                    'email': email,
                    'role': role,
                    'access_key': access_key
                }
            except Exception as e:
                print(f"Error adding authorized person: {e}")
                return None
    
    def get_authorized_persons(self, store_id: int) -> List[Dict]:
        """Get all authorized persons for a store"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, store_id, name, email, role, access_key, qr_code_path,
                           created_at, last_access, is_active
                    FROM authorized_persons
                    WHERE store_id = ?
                    ORDER BY created_at DESC
                """, (store_id,))
                
                persons = []
                for row in cursor.fetchall():
                    persons.append({
                        'id': row[0],
                        'store_id': row[1],
                        'name': row[2],
                        'email': row[3],
                        'role': row[4],
                        'access_key': row[5],
                        'qr_code_path': row[6],
                        'created_at': row[7],
                        'last_access': row[8],
                        'is_active': row[9]
                    })
                
                return persons
            except Exception as e:
                print(f"Error getting authorized persons: {e}")
                return []
    
    def get_person_by_access_key(self, access_key: str) -> Optional[Dict]:
        """Get authorized person by access key"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, store_id, name, email, role, access_key, qr_code_path,
                           created_at, last_access, is_active
                    FROM authorized_persons
                    WHERE access_key = ?
                """, (access_key,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'store_id': row[1],
                        'name': row[2],
                        'email': row[3],
                        'role': row[4],
                        'access_key': row[5],
                        'qr_code_path': row[6],
                        'created_at': row[7],
                        'last_access': row[8],
                        'is_active': row[9]
                    }
                return None
            except Exception as e:
                print(f"Error getting person by access key: {e}")
                return None
    
    def update_qr_code_path(self, person_id: int, qr_code_path: str) -> bool:
        """Update QR code path for a person"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE authorized_persons
                    SET qr_code_path = ?
                    WHERE id = ?
                """, (qr_code_path, person_id))
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error updating QR code path: {e}")
                return False
    
    def update_last_access(self, person_id: int) -> bool:
        """Update last access time for a person"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE authorized_persons
                    SET last_access = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (person_id,))
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error updating last access: {e}")
                return False
    
    def toggle_person_status(self, person_id: int) -> bool:
        """Toggle active status for a person"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE authorized_persons
                    SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END
                    WHERE id = ?
                """, (person_id,))
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error toggling person status: {e}")
                return False
    
    def delete_person(self, person_id: int) -> bool:
        """Delete an authorized person"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM authorized_persons WHERE id = ?
                """, (person_id,))
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error deleting person: {e}")
                return False
    
    def add_camera(self, store_id: int, name: str, camera_index: int = None, 
                   camera_url: str = None, orientation: int = 0, layout_x: int = 0, layout_y: int = 0,
                   layout_width: int = 1, layout_height: int = 1) -> Optional[int]:
        """Add a camera configuration"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO cameras (store_id, name, camera_index, camera_url, orientation, 
                                       layout_x, layout_y, layout_width, layout_height)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (store_id, name, camera_index, camera_url, orientation, layout_x, layout_y, layout_width, layout_height))
                conn.commit()
                return cursor.lastrowid
            except Exception as e:
                print(f"Error adding camera: {e}")
                return None
    
    def get_cameras(self, store_id: int) -> List[Dict]:
        """Get all cameras for a store"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, store_id, name, camera_index, camera_url, orientation, is_active, created_at,
                           layout_x, layout_y, layout_width, layout_height
                    FROM cameras
                    WHERE store_id = ?
                    ORDER BY created_at ASC
                """, (store_id,))
                
                cameras = []
                for row in cursor.fetchall():
                    cameras.append({
                        'id': row[0],
                        'store_id': row[1],
                        'name': row[2],
                        'camera_index': row[3],
                        'camera_url': row[4],
                        'orientation': row[5],
                        'is_active': row[6],
                        'created_at': row[7],
                        'layout_x': row[8] if len(row) > 8 else 0,
                        'layout_y': row[9] if len(row) > 9 else 0,
                        'layout_width': row[10] if len(row) > 10 else 1,
                        'layout_height': row[11] if len(row) > 11 else 1
                    })
                
                return cameras
            except Exception as e:
                print(f"Error getting cameras: {e}")
                return []
    
    def get_camera(self, camera_id: int) -> Optional[Dict]:
        """Get a specific camera by ID"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, store_id, name, camera_index, orientation, is_active, created_at
                    FROM cameras
                    WHERE id = ?
                """, (camera_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'store_id': row[1],
                        'name': row[2],
                        'camera_index': row[3],
                        'orientation': row[4],
                        'is_active': row[5],
                        'created_at': row[6]
                    }
                return None
            except Exception as e:
                print(f"Error getting camera: {e}")
                return None
    
    def update_camera(self, camera_id: int, name: Optional[str] = None,
                     camera_index: Optional[int] = None, orientation: Optional[int] = None,
                     layout_x: Optional[int] = None, layout_y: Optional[int] = None,
                     layout_width: Optional[int] = None, layout_height: Optional[int] = None) -> bool:
        """Update camera configuration"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                
                updates = []
                params = []
                
                if name is not None:
                    updates.append("name = ?")
                    params.append(name)
                if camera_index is not None:
                    updates.append("camera_index = ?")
                    params.append(camera_index)
                if orientation is not None:
                    updates.append("orientation = ?")
                    params.append(orientation)
                if layout_x is not None:
                    updates.append("layout_x = ?")
                    params.append(layout_x)
                if layout_y is not None:
                    updates.append("layout_y = ?")
                    params.append(layout_y)
                if layout_width is not None:
                    updates.append("layout_width = ?")
                    params.append(layout_width)
                if layout_height is not None:
                    updates.append("layout_height = ?")
                    params.append(layout_height)
                
                if not updates:
                    return False
                
                params.append(camera_id)
                
                query = f"UPDATE cameras SET {', '.join(updates)} WHERE id = ?"
                cursor.execute(query, params)
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error updating camera: {e}")
                return False
    
    def update_camera_layout(self, camera_id: int, x: int, y: int, width: int, height: int) -> bool:
        """Update camera layout position and size"""
        return self.update_camera(camera_id, layout_x=x, layout_y=y, 
                                 layout_width=width, layout_height=height)
    
    def toggle_camera_status(self, camera_id: int) -> bool:
        """Toggle camera active status"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE cameras
                    SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END
                    WHERE id = ?
                """, (camera_id,))
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error toggling camera status: {e}")
                return False
    
    def delete_camera(self, camera_id: int) -> bool:
        """Delete a camera"""
        with self.lock:
            try:
                conn = self._get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM cameras WHERE id = ?
                """, (camera_id,))
                conn.commit()
                return cursor.rowcount > 0
            except Exception as e:
                print(f"Error deleting camera: {e}")
                return False
    
    def close(self):
        """Close database connection"""
        with self.lock:
            if self.conn:
                self.conn.close()
                self.conn = None

