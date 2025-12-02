# Camera Layout Manager Guide

## Overview
The Visual Camera Layout Manager allows you to arrange multiple cameras in a tile-based grid system with drag-and-drop functionality and preset layouts.

## Features

### ✨ Tile-Based System
- **4x4 Grid**: Organize up to 16 cameras on a visual grid
- **Drag & Drop**: Simply drag camera tiles to new positions
- **Snap to Grid**: Cameras automatically snap to grid positions
- **Visual Feedback**: See camera arrangements in real-time

### 🎨 Preset Layouts

#### 1. **📺 1x1 (Single)**
- One large camera view
- Takes up entire 4x4 grid
- Perfect for focusing on one main area

#### 2. **⊞ 2x2 (Quad)**
- Four equal-sized camera views
- Each takes 2x2 grid cells
- Classic quad-split layout

#### 3. **⊞ 3x3 (Nine)**
- Nine camera views in a 3x3 arrangement
- Each camera in single grid cell
- Great for monitoring multiple areas

#### 4. **⊞ 4x4 (Sixteen)**
- Sixteen cameras in a 4x4 grid
- Maximum camera count
- Each camera takes one grid cell

#### 5. **🖼️ PIP (Picture-in-Picture)**
- Main camera: Full screen background
- Second camera: Overlaid in corner
- Perfect for main view with secondary monitor

#### 6. **⬌ Horizontal Split**
- Two cameras stacked vertically
- Each takes half the screen height
- Good for entrance/exit monitoring

#### 7. **⬍ Vertical Split**
- Two cameras side-by-side
- Each takes half the screen width
- Ideal for split coverage

## How to Use

### Accessing the Layout Manager

1. Navigate to **http://localhost:5001**
2. Click **🏪 Store** in the navigation
3. Scroll to **📹 Camera Configuration**
4. Click **🎨 Visual Layout Manager** button

### Arranging Cameras

#### Using Preset Layouts:
1. Click any preset button (1x1, 2x2, 3x3, etc.)
2. Cameras automatically arrange in that pattern
3. The selected preset button highlights in cyan

#### Manual Arrangement:
1. Click and hold a camera tile
2. Drag to desired grid position
3. Release to drop in place
4. Camera snaps to grid

### Saving Your Layout

1. Arrange cameras as desired
2. Click **💾 Save Layout** button (top-right)
3. Layout is saved to database
4. Success message confirms save

## Grid System

### Grid Structure
- **Size**: 4x4 cells (16 total positions)
- **Each cell**: Equal size
- **Camera sizes**: Can span multiple cells

### Position System
- **X**: 0-3 (left to right)
- **Y**: 0-3 (top to bottom)
- **Width**: 1-4 cells wide
- **Height**: 1-4 cells tall

### Examples:
```
Position (0, 0) with size (2, 2):
┌─────┬─────┬─────┬─────┐
│ CAM │ CAM │     │     │
├─────┼─────┼─────┼─────┤
│ CAM │ CAM │     │     │
├─────┼─────┼─────┼─────┤
│     │     │     │     │
├─────┼─────┼─────┼─────┤
│     │     │     │     │
└─────┴─────┴─────┴─────┘

Full screen (0, 0) with size (4, 4):
┌─────────────────────────┐
│                         │
│         CAMERA          │
│                         │
│                         │
└─────────────────────────┘
```

## Camera Tile Information

Each camera tile displays:
- 📹 Camera icon
- Camera name
- Camera index number

### Tile States:
- **Normal**: Cyan gradient with border
- **Hover**: Brighter, raised with shadow
- **Dragging**: Semi-transparent, slightly smaller

## Features in Detail

### Drag & Drop
- **Start**: Click and hold camera tile
- **Move**: Drag across grid
- **Highlight**: Grid cells light up on hover
- **Drop**: Release to place camera
- **Auto-refresh**: Grid updates immediately

### Snap-to-Grid
- Cameras automatically align to grid positions
- No partial cell positioning
- Clean, organized layout
- Prevents overlapping

### Visual Feedback
- Grid cells highlight when dragging over
- Cyan highlight indicates valid drop zone
- Dashed borders show empty cells
- Solid borders show occupied cells

## Database Storage

### Layout Data Saved:
- `layout_x`: Horizontal position (0-3)
- `layout_y`: Vertical position (0-3)
- `layout_width`: Width in cells (1-4)
- `layout_height`: Height in cells (1-4)

### Persistence:
- Layouts saved to `data/store.db`
- Survives server restarts
- Per-camera configuration
- No limit on layout changes

## Use Cases

### Retail Store:
```
1x1: Main entrance camera full screen
2x2: Entrance, checkout, aisle, storage
3x3: All store areas visible
```

### Security:
```
PIP: Main gate + parking lot overlay
Horizontal: Ground floor / upper floor
Vertical: East wing / west wing
```

### Multi-Location:
```
4x4: All store locations at once
Custom: Mix of different sized views
```

## Tips & Best Practices

### 1. **Start with Presets**
- Choose closest preset to your needs
- Then customize individual positions
- Saves time over manual placement

### 2. **Prioritize Important Areas**
- Place critical cameras in larger tiles
- Use smaller tiles for secondary areas
- PIP layout great for primary + context

### 3. **Logical Grouping**
- Group related cameras together
- Arrange by physical location
- Match layout to store floor plan

### 4. **Save Frequently**
- Save after each major change
- Prevents loss of work
- Easy to experiment

### 5. **Test Before Committing**
- Try different layouts
- View actual camera feeds
- Adjust based on real usage

## Keyboard & Mouse

### Mouse Actions:
- **Click & Hold**: Start dragging camera
- **Move**: Drag camera to position
- **Release**: Drop camera in place

### Visual Cues:
- **Cursor: move**: Over draggable camera
- **Cyan highlight**: Valid drop zone
- **Dashed border**: Empty cell
- **Solid border**: Occupied cell

## Troubleshooting

### Camera Tile Not Moving
- **Issue**: Tile doesn't drag
- **Solution**: Click and hold, then move
- **Ensure**: JavaScript is enabled

### Layout Not Saving
- **Issue**: Changes lost on reload
- **Solution**: Click "Save Layout" button
- **Check**: Network console for errors

### Cameras Overlapping
- **Issue**: Multiple cameras in same spot
- **Solution**: Use preset layout to reset
- **Then**: Manually adjust positions

### Can't See All Cameras
- **Issue**: More than 16 cameras
- **Solution**: Only 16 fit in 4x4 grid
- **Option**: Use multiple layouts/pages

## Advanced Usage

### Custom Layouts
1. Start with closest preset
2. Adjust individual camera positions
3. Resize by dragging corners (future feature)
4. Save custom configuration

### Multi-Page Layouts
- Save different layouts for different times
- Morning layout vs evening layout
- High traffic vs low traffic arrangements

### Dynamic Switching
- Manually switch between cameras
- Future: Automatic rotation
- Future: Event-triggered switching

## API Integration

### Update Camera Layout:
```javascript
POST /api/store/update_camera_layout
{
    "camera_id": 1,
    "layout_x": 0,
    "layout_y": 0,
    "layout_width": 2,
    "layout_height": 2
}
```

### Response:
```javascript
{
    "success": true
}
```

## Future Enhancements

Planned features:
- **Resize handles**: Drag corners to resize
- **Multi-page layouts**: Switch between saved layouts
- **Auto-rotation**: Cameras cycle automatically
- **Fullscreen mode**: Expand individual camera
- **Grid size options**: 3x3, 5x5, 6x6 grids
- **Layout templates**: Save and share layouts
- **Live preview**: See actual camera feeds while arranging

## Technical Details

### Technologies:
- **Backend**: Flask routes + SQLite
- **Frontend**: Vanilla JavaScript + CSS Grid
- **Drag & Drop**: HTML5 Drag and Drop API
- **Styling**: Visenty blue theme (#00f5ff)

### Performance:
- **Grid rendering**: Instant
- **Drag operations**: Real-time
- **Save operation**: < 1 second
- **Page load**: Fast, minimal data

### Browser Support:
- ✅ Chrome/Edge (recommended)
- ✅ Firefox
- ✅ Safari
- ⚠️ IE11 (limited support)

## Getting Help

If you encounter issues:
1. Check browser console for errors
2. Verify cameras are added in Store page
3. Ensure database is writable
4. Try refreshing the page
5. Test with preset layouts first

## Quick Reference

| Preset | Cameras | Layout | Use Case |
|--------|---------|--------|----------|
| 1x1 | 1 | Full screen | Single focus |
| 2x2 | 4 | Quad split | Main areas |
| 3x3 | 9 | Nine grid | Many areas |
| 4x4 | 16 | Full grid | Maximum coverage |
| PIP | 2 | Main + overlay | Primary + context |
| Horizontal | 2 | Stacked | Floors/levels |
| Vertical | 2 | Side-by-side | Wings/sections |

## Summary

The Camera Layout Manager provides:
- ✅ Visual tile-based arrangement
- ✅ Drag-and-drop positioning
- ✅ 7 preset layouts
- ✅ Snap-to-grid functionality
- ✅ Persistent storage
- ✅ Real-time updates
- ✅ Intuitive interface
- ✅ Visenty blue styling

Perfect for managing multiple camera views in a retail security system!

