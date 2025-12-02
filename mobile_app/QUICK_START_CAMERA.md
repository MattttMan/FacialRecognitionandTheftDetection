# Quick Start: Camera Feed in React Native

## Copy These Files to Your React Native App

1. `mobile_app/CameraFeedDirect.js` → `src/components/CameraFeedDirect.js`
2. `mobile_app/api/SurveillanceAPI.js` → `src/api/SurveillanceAPI.js`
3. `mobile_app/screens/LiveFeedScreen.js` → `src/screens/LiveFeedScreen.js` (optional)

## Minimal Example

```javascript
import React from 'react';
import { View, StyleSheet } from 'react-native';
import CameraFeedDirect from './src/components/CameraFeedDirect';

export default function App() {
  return (
    <View style={styles.container}>
      <CameraFeedDirect 
        cameraId={0}  // 0 = main camera feed
        refreshInterval={100}  // Refresh every 100ms for smooth video
      />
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

## With Authentication

```javascript
import React, { useEffect, useState } from 'react';
import { View, StyleSheet, Text, ActivityIndicator } from 'react-native';
import CameraFeedDirect from './src/components/CameraFeedDirect';
import SurveillanceAPI from './src/api/SurveillanceAPI';

export default function App() {
  const [authenticated, setAuthenticated] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    try {
      await SurveillanceAPI.initialize();
      setAuthenticated(true);
    } catch (err) {
      console.error('Not authenticated:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#00f5ff" />
        <Text style={styles.text}>Loading...</Text>
      </View>
    );
  }

  if (!authenticated) {
    return (
      <View style={styles.center}>
        <Text style={styles.text}>Please scan QR code to authenticate</Text>
      </View>
    );
  }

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
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#0f0f1a',
  },
  text: {
    color: '#fff',
    marginTop: 10,
  },
});
```

## Video Feed URLs

Your server provides these endpoints:

1. **Main Feed:**
   ```
   http://YOUR_IP:5001/video_feed?access_key=YOUR_KEY
   ```

2. **Specific Camera:**
   ```
   http://YOUR_IP:5001/api/camera/stream/0?access_key=YOUR_KEY
   ```

## How It Works

The `CameraFeedDirect` component:
1. Gets video feed URL from `SurveillanceAPI`
2. Displays it using React Native `Image` component
3. Refreshes every 100ms to create video effect
4. Handles errors and retries automatically

## That's It! 🎉

Your camera feed will display in your React Native app!
