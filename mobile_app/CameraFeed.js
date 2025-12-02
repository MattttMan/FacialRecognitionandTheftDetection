import React, { useState, useEffect, useRef } from 'react';
import {
  View,
  StyleSheet,
  ActivityIndicator,
  Text,
  TouchableOpacity,
  Dimensions,
  RefreshControl,
  ScrollView,
} from 'react-native';
import { WebView } from 'react-native-webview';
import SurveillanceAPI from '../api/SurveillanceAPI';

const { width, height } = Dimensions.get('window');

const CameraFeed = ({ cameraId = 0, onError }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [streamUrl, setStreamUrl] = useState(null);
  const webViewRef = useRef(null);
  const refreshIntervalRef = useRef(null);

  useEffect(() => {
    loadStreamUrl();
    
    // Refresh stream every 30 seconds to prevent timeout
    refreshIntervalRef.current = setInterval(() => {
      refreshStream();
    }, 30000);

    return () => {
      if (refreshIntervalRef.current) {
        clearInterval(refreshIntervalRef.current);
      }
    };
  }, [cameraId]);

  const loadStreamUrl = async () => {
    try {
      await SurveillanceAPI.initialize();
      
      // Get video feed URL
      const url = SurveillanceAPI.getVideoStreamUrl(cameraId);
      setStreamUrl(url);
      setError(null);
    } catch (err) {
      console.error('Error loading stream URL:', err);
      setError('Failed to load camera feed');
      if (onError) onError(err);
    }
  };

  const refreshStream = () => {
    if (webViewRef.current && streamUrl) {
      // Reload the WebView to refresh the stream
      webViewRef.current.reload();
    }
  };

  const handleLoadStart = () => {
    setLoading(true);
    setError(null);
  };

  const handleLoadEnd = () => {
    setLoading(false);
  };

  const handleError = (syntheticEvent) => {
    const { nativeEvent } = syntheticEvent;
    console.error('WebView error:', nativeEvent);
    setError('Failed to load camera feed');
    setLoading(false);
    if (onError) onError(nativeEvent);
  };

  if (!streamUrl) {
    return (
      <View style={styles.container}>
        <ActivityIndicator size="large" color="#00f5ff" />
        <Text style={styles.loadingText}>Loading camera feed...</Text>
      </View>
    );
  }

  // HTML to display MJPEG stream
  const htmlContent = `
    <!DOCTYPE html>
    <html>
    <head>
      <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
      <style>
        * {
          margin: 0;
          padding: 0;
          box-sizing: border-box;
        }
        body {
          background: #000;
          display: flex;
          justify-content: center;
          align-items: center;
          height: 100vh;
          overflow: hidden;
        }
        img {
          max-width: 100%;
          max-height: 100%;
          object-fit: contain;
          width: 100%;
          height: 100%;
        }
        .error {
          color: #fff;
          text-align: center;
          padding: 20px;
          font-family: Arial, sans-serif;
        }
      </style>
    </head>
    <body>
      <img 
        src="${streamUrl}" 
        alt="Camera Feed"
        onerror="this.onerror=null; this.src='${streamUrl}?t=' + Date.now();"
        onload="console.log('Image loaded');"
      />
      <script>
        // Auto-refresh on error
        setInterval(function() {
          var img = document.querySelector('img');
          if (img) {
            var currentSrc = img.src.split('?')[0];
            img.src = currentSrc + '?t=' + Date.now();
          }
        }, 5000);
      </script>
    </body>
    </html>
  `;

  return (
    <View style={styles.container}>
      {loading && (
        <View style={styles.loadingOverlay}>
          <ActivityIndicator size="large" color="#00f5ff" />
          <Text style={styles.loadingText}>Loading camera...</Text>
        </View>
      )}
      
      {error && (
        <View style={styles.errorOverlay}>
          <Text style={styles.errorText}>⚠️ {error}</Text>
          <TouchableOpacity 
            style={styles.retryButton}
            onPress={refreshStream}
          >
            <Text style={styles.retryButtonText}>Retry</Text>
          </TouchableOpacity>
        </View>
      )}

      <WebView
        ref={webViewRef}
        source={{ html: htmlContent }}
        style={styles.webview}
        onLoadStart={handleLoadStart}
        onLoadEnd={handleLoadEnd}
        onError={handleError}
        javaScriptEnabled={true}
        domStorageEnabled={true}
        startInLoadingState={true}
        scalesPageToFit={true}
        allowsInlineMediaPlayback={true}
        mediaPlaybackRequiresUserAction={false}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000',
    position: 'relative',
  },
  webview: {
    flex: 1,
    backgroundColor: '#000',
  },
  loadingOverlay: {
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
  errorOverlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.9)',
    justifyContent: 'center',
    alignItems: 'center',
    zIndex: 20,
    padding: 20,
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

export default CameraFeed;
