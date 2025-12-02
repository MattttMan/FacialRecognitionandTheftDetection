# React Native Camera Feed Integration Guide

## Overview

This guide shows you how to display live camera feeds from your surveillance system in your React Native app.

## Components Provided

### 1. `CameraFeedDirect.js` (Recommended)
- Uses React Native `Image` component
- More reliable and performant
- Better error handling
- Auto-refreshes to create video effect

### 2. `CameraFeed.js` (Alternative)
- Uses `WebView` to display MJPEG stream
- Works but less performant
- Good for complex HTML overlays

### 3. `LiveFeedScreen.js` (Complete Screen)
- Full screen implementation
- Camera selector
- Error handling
- Ready to use

## Quick Start

### Step 1: Install Dependencies

```bash
npm install @react-native-async-storage/async-storage
npm install axios
npm install react-native-webview  # Only if using CameraFeed.js
```

### Step 2: Add to Your Navigation

```javascript
import LiveFeedScreen from './mobile_app/screens/LiveFeedScreen';

// In your navigation stack
<Stack.Screen 
  name="LiveFeed" 
  component={LiveFeedScreen}
  options={{ title: 'Live Camera Feed' }}
/>
```

### Step 3: Use in Your App

```javascript
import CameraFeedDirect from './mobile_app/CameraFeedDirect';

function MyScreen() {
  return (
    <View style={{ flex: 1 }}>
      <CameraFeedDirect 
        cameraId={0}  // 0 = main feed, or specific camera ID
        refreshInterval={100}  // Refresh every 100ms (~10fps)
        onError={(err) => console.error('Camera error:', err)}
      />
    </View>
  );
}
```

## API Endpoints Used

### Main Video Feed
```
GET /video_feed?access_key=YOUR_KEY
```
Returns: MJPEG stream (multipart/x-mixed-replace)

### Individual Camera Stream
```
GET /api/camera/stream/{camera_id}?access_key=YOUR_KEY
```
Returns: MJPEG stream for specific camera

## How It Works

### MJPEG Stream Explanation

Your server sends an MJPEG stream (Motion JPEG):
- Continuous stream of JPEG images
- Each frame is a complete JPEG image
- Browser/app displays them rapidly to create video effect

### React Native Implementation

Since React Native doesn't natively support MJPEG, we:

1. **Use Image Component** (CameraFeedDirect.js)
   - Fetch image from `/video_feed` endpoint
   - Refresh every 100ms (10 frames per second)
   - Creates smooth video effect
   - Add timestamp to URL to prevent caching

2. **Use WebView** (CameraFeed.js - alternative)
   - Loads HTML page with `<img src="/video_feed">`
   - Browser handles MJPEG stream
   - Less performant but works

## Usage Examples

### Example 1: Simple Feed

```javascript
import React from 'react';
import { View, StyleSheet } from 'react-native';
import CameraFeedDirect from './mobile_app/CameraFeedDirect';

export default function SimpleFeed() {
  return (
    <View style={styles.container}>
      <CameraFeedDirect cameraId={0} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000',
  },
});
```

### Example 2: Multiple Cameras

```javascript
import React, { useState } from 'react';
import { View, StyleSheet, TouchableOpacity, Text } from 'react-native';
import CameraFeedDirect from './mobile_app/CameraFeedDirect';

export default function MultiCameraFeed() {
  const [selectedCamera, setSelectedCamera] = useState(0);
  const cameras = [0, 1, 2]; // Camera IDs

  return (
    <View style={styles.container}>
      {/* Camera Selector */}
      <View style={styles.selector}>
        {cameras.map(id => (
          <TouchableOpacity
            key={id}
            style={[
              styles.button,
              selectedCamera === id && styles.buttonActive
            ]}
            onPress={() => setSelectedCamera(id)}
          >
            <Text style={styles.buttonText}>Camera {id}</Text>
          </TouchableOpacity>
        ))}
      </View>

      {/* Feed */}
      <CameraFeedDirect 
        cameraId={selectedCamera}
        refreshInterval={100}
      />
    </View>
  );
}
```

### Example 3: With Controls

```javascript
import React, { useState } from 'react';
import { View, StyleSheet, TouchableOpacity, Text } from 'react-native';
import CameraFeedDirect from './mobile_app/CameraFeedDirect';

export default function FeedWithControls() {
  const [paused, setPaused] = useState(false);
  const [refreshRate, setRefreshRate] = useState(100);

  return (
    <View style={styles.container}>
      <CameraFeedDirect 
        cameraId={0}
        refreshInterval={paused ? 0 : refreshRate}
      />
      
      {/* Controls */}
      <View style={styles.controls}>
        <TouchableOpacity
          style={styles.button}
          onPress={() => setPaused(!paused)}
        >
          <Text>{paused ? '▶️' : '⏸️'}</Text>
        </TouchableOpacity>
        
        <TouchableOpacity
          style={styles.button}
          onPress={() => setRefreshRate(refreshRate === 100 ? 200 : 100)}
        >
          <Text>Speed: {refreshRate === 100 ? 'Fast' : 'Slow'}</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}
```

## Performance Tips

### 1. Adjust Refresh Rate

```javascript
// Fast (smooth but uses more data)
refreshInterval={100}  // ~10fps

// Medium (balanced)
refreshInterval={200}  // ~5fps

// Slow (saves data)
refreshInterval={500}  // ~2fps
```

### 2. Handle Errors Gracefully

```javascript
<CameraFeedDirect
  cameraId={0}
  onError={(err) => {
    console.error('Camera error:', err);
    // Show user-friendly message
    Alert.alert('Camera Unavailable', 'Please check your connection');
  }}
/>
```

### 3. Optimize for Mobile Data

```javascript
// Lower refresh rate on mobile data
const isWiFi = await checkConnectionType();
const refreshRate = isWiFi ? 100 : 500;

<CameraFeedDirect refreshInterval={refreshRate} />
```

## Troubleshooting

### Issue: Black Screen / No Feed

**Causes:**
- Not authenticated (missing access key)
- Server not running
- Network connectivity issue

**Solutions:**
1. Check authentication: `await SurveillanceAPI.initialize()`
2. Verify server is running: `http://YOUR_IP:5001`
3. Check network connection

### Issue: Slow/Laggy Feed

**Causes:**
- Refresh rate too high
- Network too slow
- Server overloaded

**Solutions:**
1. Increase `refreshInterval` (e.g., 200ms instead of 100ms)
2. Check network speed
3. Reduce server load

### Issue: Images Not Loading

**Causes:**
- URL incorrect
- Access key invalid
- CORS issues

**Solutions:**
1. Verify URL format: `http://IP:5001/video_feed?access_key=...`
2. Check access key is valid
3. Ensure server allows requests from mobile app

## Server-Side Requirements

Make sure your server:
1. ✅ Has `/video_feed` endpoint (already exists)
2. ✅ Accepts `access_key` parameter
3. ✅ Returns MJPEG stream
4. ✅ Allows CORS from mobile app (if needed)

## Complete Example: Full App Integration

```javascript
// App.js
import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import LiveFeedScreen from './mobile_app/screens/LiveFeedScreen';
import Dashboard from './screens/Dashboard';

const Stack = createStackNavigator();

export default function App() {
  return (
    <NavigationContainer>
      <Stack.Navigator>
        <Stack.Screen name="Dashboard" component={Dashboard} />
        <Stack.Screen 
          name="LiveFeed" 
          component={LiveFeedScreen}
          options={{ title: 'Live Camera Feed' }}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
```

## API Methods Available

```javascript
// Get video feed URL
const url = SurveillanceAPI.getVideoStreamUrl(0);  // Main feed
const url = SurveillanceAPI.getVideoStreamUrl(1);  // Camera 1

// Get cameras list
const cameras = await SurveillanceAPI.getCameras();

// Get system stats
const stats = await SurveillanceAPI.getSystemStats();
```

## Summary

✅ **Use `CameraFeedDirect.js`** for best performance  
✅ **Set `refreshInterval={100}`** for smooth video (~10fps)  
✅ **Handle errors** with `onError` callback  
✅ **Use `LiveFeedScreen.js`** for complete ready-to-use screen  

Your camera feed will work perfectly! 📹✨
