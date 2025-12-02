import React, { useState, useEffect, useRef } from 'react';
import {
  View,
  StyleSheet,
  Image,
  ActivityIndicator,
  Text,
  TouchableOpacity,
  Dimensions,
  RefreshControl,
} from 'react-native';
import SurveillanceAPI from '../api/SurveillanceAPI';

const { width, height } = Dimensions.get('window');

/**
 * Direct Image-based Camera Feed Component
 * Uses Image component with refresh for MJPEG streams
 * More reliable than WebView for React Native
 */
const CameraFeedDirect = ({ cameraId = 0, refreshInterval = 100, onError }) => {
  const [imageUrl, setImageUrl] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const refreshTimerRef = useRef(null);
  const imageKeyRef = useRef(0);

  useEffect(() => {
    initializeFeed();
    
    return () => {
      if (refreshTimerRef.current) {
        clearInterval(refreshTimerRef.current);
      }
    };
  }, [cameraId]);

  const initializeFeed = async () => {
    try {
      await SurveillanceAPI.initialize();
      
      // Get video feed URL
      const baseUrl = SurveillanceAPI.getVideoStreamUrl(cameraId);
      
      // Add timestamp to force refresh
      const url = `${baseUrl}?t=${Date.now()}`;
      setImageUrl(url);
      setError(null);
      setLoading(false);
      
      // Start refresh loop
      startRefreshLoop(baseUrl);
    } catch (err) {
      console.error('Error initializing feed:', err);
      setError('Failed to initialize camera feed');
      setLoading(false);
      if (onError) onError(err);
    }
  };

  const startRefreshLoop = (baseUrl) => {
    // Clear existing timer
    if (refreshTimerRef.current) {
      clearInterval(refreshTimerRef.current);
    }

    // Refresh image periodically to create video effect
    refreshTimerRef.current = setInterval(() => {
      imageKeyRef.current += 1;
      const newUrl = `${baseUrl}?t=${Date.now()}&key=${imageKeyRef.current}`;
      setImageUrl(newUrl);
    }, refreshInterval);
  };

  const handleImageLoad = () => {
    setLoading(false);
    setError(null);
  };

  const handleImageError = () => {
    setError('Failed to load frame');
    setLoading(false);
    
    // Retry after a delay
    setTimeout(() => {
      if (imageUrl) {
        const retryUrl = imageUrl.split('?')[0] + `?t=${Date.now()}&retry=1`;
        setImageUrl(retryUrl);
      }
    }, 2000);
  };

  const handleRetry = () => {
    setLoading(true);
    setError(null);
    initializeFeed();
  };

  return (
    <View style={styles.container}>
      {imageUrl ? (
        <Image
          source={{ 
            uri: imageUrl,
            cache: 'reload', // Don't cache, always fetch fresh
          }}
          style={styles.image}
          onLoad={handleImageLoad}
          onError={handleImageError}
          resizeMode="contain"
        />
      ) : null}

      {loading && (
        <View style={styles.overlay}>
          <ActivityIndicator size="large" color="#00f5ff" />
          <Text style={styles.loadingText}>Loading camera feed...</Text>
        </View>
      )}

      {error && (
        <View style={styles.overlay}>
          <Text style={styles.errorText}>⚠️ {error}</Text>
          <TouchableOpacity 
            style={styles.retryButton}
            onPress={handleRetry}
          >
            <Text style={styles.retryButtonText}>Retry</Text>
          </TouchableOpacity>
        </View>
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000',
    justifyContent: 'center',
    alignItems: 'center',
    position: 'relative',
  },
  image: {
    width: '100%',
    height: '100%',
    backgroundColor: '#000',
  },
  overlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.8)',
    justifyContent: 'center',
    alignItems: 'center',
    zIndex: 10,
  },
  loadingText: {
    color: '#00f5ff',
    marginTop: 10,
    fontSize: 14,
    fontWeight: '600',
  },
  errorText: {
    color: '#FF3B30',
    fontSize: 16,
    fontWeight: '600',
    textAlign: 'center',
    marginBottom: 20,
  },
  retryButton: {
    backgroundColor: '#00f5ff',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
  },
  retryButtonText: {
    color: '#000',
    fontSize: 14,
    fontWeight: '700',
  },
});

export default CameraFeedDirect;
