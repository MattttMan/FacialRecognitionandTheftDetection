# Camera Management & Orientation Guide

## Overview
The system now supports multiple cameras with individual orientation settings. You can switch between cameras, rotate their views, and manage all cameras from the Store page.

## Features

### 1. **Main Dashboard Camera Controls**
Located in the top navigation bar:
- **Camera Selector**: Dropdown to switch between Camera 0, 1, 2, or 3
- **Rotation Button**: Rotate camera view (0° → 90° → 180° → 270° → 0°)
- Real-time orientation display

### 2. **Store Page Camera Management**
Complete camera configuration interface:
- Add new cameras with custom names and indices
- Set initial orientation for each camera
- Rotate camera views individually
- Activate/deactivate cameras
- Delete camera configurations
- Track when cameras were added

### 3. **Automatic Orientation Persistence**
- Orientation settings are saved to database
- When switching cameras, the saved orientation is automatically applied
- Settings persist across server restarts

## Quick Start

### Using Camera Controls on Main Dashboard

1. **Switch Camera**:
   - Click the camera dropdown in the top bar
   - Select the camera index (0-3)
   - The system will automatically switch to that camera
   - Any saved orientation for that camera is applied

2. **Rotate Camera View**:
   - Click the rotation button (↻ 0°)
   - View rotates 90° clockwise with each click
   - Cycles through: 0° → 90° → 180° → 270° → 0°
   - Useful for cameras mounted sideways or upside down

### Managing Cameras from Store Page

1. **Navigate to Store Management**:
   - Click the **🏪 Store** button in the navigation bar
   - Scroll to the **📹 Camera Configuration** section

2. **Add a New Camera**:
   - Click **+ Add Camera**
   - Fill in the form:
     - **Camera Name**: Descriptive name (e.g., "Front Entrance", "Checkout Area")
     - **Camera Index**: Hardware index (0, 1, 2, 3, etc.)
     - **Orientation**: Select initial rotation (0°, 90°, 180°, 270°)
   - Click **Add Camera**

3. **Manage Existing Cameras**:
   - **Rotate**: Click the Rotate button to change orientation
   - **Activate/Deactivate**: Toggle camera availability
   - **Delete**: Remove camera from configuration

## Camera Index Guide

### How to Find Your Camera Index

Different camera indices represent different hardware cameras:

- **macOS**:
  - Index 0: Usually Continuity Camera (iPhone)
  - Index 1: Built-in Mac camera
  - Index 2+: External USB cameras

- **Windows/Linux**:
  - Index 0: First camera detected
  - Index 1: Second camera detected
  - Index 2+: Additional cameras

### Testing Camera Indices

To find which index corresponds to which camera:

1. Go to the Store page
2. Add cameras with different indices (0, 1, 2, 3)
3. Use the main dashboard camera selector to test each one
4. Update the camera names based on what you see

## Orientation Settings

### When to Use Different Orientations

- **0° (Normal)**: Camera is mounted normally
- **90° (Clockwise)**: Camera is mounted on its right side
- **180° (Upside Down)**: Camera is mounted upside down
- **270° (Counter-clockwise)**: Camera is mounted on its left side

### Common Use Cases

1. **Ceiling-Mounted Cameras**: Often need 180° rotation
2. **Doorway Cameras**: May need 90° or 270° depending on mounting
3. **Mobile Devices**: Phone cameras might need rotation depending on orientation

## Database Structure

### Cameras Table
```sql
- id: Unique camera ID
- store_id: Associated store
- name: Descriptive name
- camera_index: Hardware index (0-10)
- orientation: Rotation in degrees (0, 90, 180, 270)
- is_active: Whether camera is enabled
- created_at: Creation timestamp
```

## API Endpoints

### Main Dashboard Camera Controls

- `POST /api/camera/rotate` - Rotate current camera
  ```json
  {
    "orientation": 90  // 0, 90, 180, or 270
  }
  ```

- `POST /api/camera/switch` - Switch to different camera
  ```json
  {
    "camera_index": 2
  }
  ```

### Store Page Camera Management

- `POST /api/store/add_camera` - Add new camera
  ```json
  {
    "name": "Front Entrance",
    "camera_index": 2,
    "orientation": 0
  }
  ```

- `POST /api/store/update_camera` - Update camera settings
  ```json
  {
    "camera_id": 1,
    "name": "Updated Name",
    "camera_index": 2,
    "orientation": 90
  }
  ```

- `POST /api/store/toggle_camera` - Toggle active status
  ```json
  {
    "camera_id": 1
  }
  ```

- `POST /api/store/delete_camera` - Delete camera
  ```json
  {
    "camera_id": 1
  }
  ```

## Implementation Details

### Orientation Transformation

The system uses OpenCV's rotate functions:
- **0°**: No transformation
- **90°**: `cv2.ROTATE_90_CLOCKWISE`
- **180°**: `cv2.ROTATE_180`
- **270°**: `cv2.ROTATE_90_COUNTERCLOCKWISE`

Rotation is applied to every frame before detection and tracking, ensuring all processing happens on correctly oriented images.

### Camera Switching

When switching cameras:
1. Current video capture is released
2. New camera is initialized with the specified index
3. Saved orientation is loaded from database
4. Video processing resumes with new camera

### State Persistence

- Current camera index stored in `self.current_camera_index`
- Current orientation stored in `self.camera_orientation`
- Database stores camera configurations permanently
- Settings automatically restored when switching cameras

## Workflow Examples

### Example 1: Setting Up Multiple Cameras

1. **Initial Setup**:
   ```
   Store Page → Add Camera
   - Name: "Front Door"
   - Index: 0
   - Orientation: 0°
   
   Store Page → Add Camera
   - Name: "Checkout Counter"
   - Index: 1
   - Orientation: 90°
   
   Store Page → Add Camera
   - Name: "Back Room"
   - Index: 2
   - Orientation: 0°
   ```

2. **Using Cameras**:
   ```
   Main Dashboard → Select "Camera 0" → Views Front Door at 0°
   Main Dashboard → Select "Camera 1" → Views Checkout at 90°
   Main Dashboard → Select "Camera 2" → Views Back Room at 0°
   ```

### Example 2: Adjusting Camera Orientation

**Scenario**: Camera is mounted sideways

1. **From Main Dashboard**:
   - Switch to the camera
   - Click rotation button until view is correct
   - Orientation is automatically saved

2. **From Store Page**:
   - Find the camera card
   - Click "Rotate" button
   - Page reloads with new orientation
   - Use camera on main dashboard to verify

### Example 3: Managing Camera Availability

**Scenario**: Temporarily disable a camera

1. Go to Store page
2. Find the camera
3. Click "Deactivate"
4. Camera remains in configuration but is marked inactive
5. Click "Activate" when ready to use again

## Troubleshooting

### Camera Not Showing Video

1. **Check Camera Index**:
   - Try different indices (0, 1, 2, 3)
   - Ensure camera is physically connected
   - Check if another application is using the camera

2. **Test Camera Availability**:
   - Use system camera app to verify camera works
   - Check camera permissions
   - Restart the server

### Orientation Not Applying

1. **Verify in Database**:
   - Check Store page shows correct orientation
   - Try setting orientation again
   - Restart server if needed

2. **Check Current Camera**:
   - Ensure you're viewing the correct camera
   - Orientation is per-camera, not global

### Camera Switch Not Working

1. **Check Logs**:
   - Look for error messages in terminal
   - Verify camera index is valid

2. **Restart Video Input**:
   - The system automatically restarts video capture
   - May take 1-2 seconds to switch
   - Check if frame counter is updating

## Best Practices

1. **Camera Naming**: Use descriptive names that indicate location
   - ✅ "Front Entrance Camera"
   - ✅ "Checkout Lane 1"
   - ❌ "Camera 1"

2. **Orientation Testing**: Test orientation immediately after adding camera
   - Add camera with default 0°
   - View on main dashboard
   - Rotate if needed

3. **Camera Organization**: Keep active cameras at lower indices
   - More efficient scanning
   - Easier to remember common cameras

4. **Backup Configuration**: The `data/store.db` file contains all camera settings
   - Back up regularly
   - Can be transferred between systems

## Technical Notes

- Camera switching triggers video capture restart
- Orientation transformation adds minimal processing overhead
- All detection/tracking happens on rotated frames
- Frame rate should remain consistent regardless of orientation
- Maximum 10 cameras supported (indices 0-10)

## Integration with Other Features

### Store Management
- Cameras are linked to store ID
- Each store can have independent camera configurations
- Camera management respects store access controls

### Person Tracking
- Works seamlessly with rotated video
- Detection and tracking are orientation-independent
- Face recognition functions normally

### Shoplifting Detection
- VLM analysis works on rotated frames
- No configuration changes needed
- Detection accuracy unaffected by orientation

## Future Enhancements

Potential features for future versions:
- Camera health monitoring
- Automatic camera discovery
- Camera naming by location on floor plan
- Multi-camera view (picture-in-picture)
- Camera resolution settings
- Frame rate configuration per camera

## Support

For issues or questions:
1. Check terminal/console for error messages
2. Verify camera is accessible by system
3. Test camera switching and orientation independently
4. Check database integrity (`data/store.db`)
5. Ensure OpenCV is properly installed

